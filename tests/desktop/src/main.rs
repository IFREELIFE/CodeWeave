//! Offline desktop example. The main thread alone owns display state.
use eframe::egui::{self, Color32, Context, Key, RichText, ViewportCommand};
use std::sync::{
    atomic::{AtomicBool, Ordering},
    mpsc::{sync_channel, Receiver, TryRecvError},
    Arc,
};
use std::thread::{self, JoinHandle};

#[derive(Debug, PartialEq)]
struct Stats {
    count: usize,
    total: i64,
    peak: i64,
}

type Report = Result<Stats, &'static str>;

const MAX_CHARS: usize = 32768;

fn compute(input: &str, cancelled: &AtomicBool) -> Report {
    if input.chars().count() > MAX_CHARS {
        return Err("Input too long. Split into smaller batches.");
    }
    let mut stats = Stats {
        count: 0,
        total: 0,
        peak: 0,
    };
    for token in input.split_whitespace() {
        if cancelled.load(Ordering::Relaxed) {
            return Err("Cancelled");
        }
        let n: i64 = token.parse().map_err(|_| "Expected whole numbers")?;
        if n < 0 {
            return Err("Use nonnegative quantities");
        }
        stats.total = stats.total.checked_add(n).ok_or("Total exceeds i64")?;
        stats.peak = stats.peak.max(n);
        stats.count += 1;
    }
    if stats.count == 0 {
        return Err("Enter at least one quantity");
    }
    Ok(stats)
}

struct Job {
    stop: Arc<AtomicBool>,
    inbox: Receiver<Report>,
    handle: JoinHandle<()>,
}

struct Desk {
    input: String,
    job: Option<Job>,
    report: Option<Report>,
    smoke: bool,
    passed: Arc<AtomicBool>,
}

impl Desk {
    fn new(smoke: bool, passed: Arc<AtomicBool>) -> Self {
        Self {
            input: "18 24 6 12 0 31 5".into(),
            job: None,
            report: None,
            smoke,
            passed,
        }
    }

    fn start(&mut self, ctx: &Context) {
        if self.job.is_some() {
            return;
        }
        let input = self.input.clone();
        let (out, inbox) = sync_channel(1);
        let stop = Arc::new(AtomicBool::new(false));
        let flag = stop.clone();
        let wake = ctx.clone();
        let spawn = thread::Builder::new().spawn(move || {
            let _ = out.send(compute(&input, &flag));
            wake.request_repaint();
        });
        match spawn {
            Ok(handle) => {
                self.report = None;
                self.job = Some(Job {
                    stop,
                    inbox,
                    handle,
                });
                ctx.request_repaint();
            }
            Err(_) => self.report = Some(Err("Could not start worker")),
        }
    }

    fn cancel(&self) {
        if let Some(j) = &self.job {
            j.stop.store(true, Ordering::Relaxed);
        }
    }

    fn poll(&mut self, ctx: &Context) {
        let Some(j) = &self.job else { return };
        // Never wait on a running thread in an event callback.
        if !j.handle.is_finished() {
            ctx.request_repaint_after(std::time::Duration::from_millis(32));
            return;
        }
        let j = self.job.take().unwrap();
        let joined = j.handle.join();
        self.report = Some(if j.stop.load(Ordering::Relaxed) {
            Err("Cancelled")
        } else if joined.is_err() {
            Err("Worker failed")
        } else {
            match j.inbox.try_recv() {
                Ok(report) => report,
                Err(TryRecvError::Empty | TryRecvError::Disconnected) => Err("Missing result"),
            }
        });
    }

    fn draw(&mut self, ctx: &Context) {
        let busy = self.job.is_some();
        egui::CentralPanel::default().show(ctx, |ui| {
            ui.spacing_mut().item_spacing.y = 12.0;
            ui.add_space(8.0);
            ui.label(
                RichText::new("LOCAL  /  INVENTORY")
                    .monospace()
                    .color(Color32::from_rgb(120, 207, 201)),
            );
            ui.heading("Batch inspector");
            ui.label("Enter whole quantities separated by spaces or new lines.");
            ui.add_enabled_ui(!busy, |ui| {
                egui::ScrollArea::vertical()
                    .max_height(110.0)
                    .show(ui, |ui| {
                        // One extra character prevents silently accepting a truncated batch.
                        let edit = egui::TextEdit::multiline(&mut self.input)
                            .desired_rows(4)
                            .desired_width(f32::INFINITY)
                            .char_limit(MAX_CHARS + 1);
                        if ui.add(edit).changed() {
                            self.report = None;
                        }
                    });
            });
            ui.horizontal_wrapped(|ui| {
                let run = ui.add_enabled(!busy, egui::Button::new("Calculate   Ctrl+Enter"));
                if run.clicked() || ctx.input(|i| i.modifiers.ctrl && i.key_pressed(Key::Enter)) {
                    self.start(ctx);
                }
                if ui.add_enabled(busy, egui::Button::new("Cancel")).clicked() {
                    self.cancel();
                }
                if busy {
                    ui.spinner();
                }
            });
            ui.separator();
            match &self.report {
                Some(Ok(s)) => {
                    ui.heading(format!("{} units", s.total));
                    ui.label(format!(
                        "{} entries    /    Largest batch {}",
                        s.count, s.peak
                    ));
                }
                Some(Err(message)) => {
                    ui.colored_label(Color32::LIGHT_RED, *message);
                }
                None if !busy => {
                    ui.label("Ready to calculate");
                }
                _ => {}
            }
        });
    }
}

impl Drop for Desk {
    fn drop(&mut self) {
        self.cancel();
        if let Some(j) = self.job.take() {
            let _ = j.handle.join();
        }
    }
}

impl eframe::App for Desk {
    fn update(&mut self, ctx: &Context, _: &mut eframe::Frame) {
        if ctx.input(|i| i.key_pressed(Key::Escape)) {
            self.cancel();
        }
        self.poll(ctx);
        if self.smoke && self.job.is_none() && self.report.is_none() {
            self.start(ctx);
        }
        self.draw(ctx);
        if self.smoke {
            if let Some(r) = &self.report {
                self.passed.store(
                    *r == Ok(Stats {
                        count: 7,
                        total: 96,
                        peak: 31,
                    }),
                    Ordering::Relaxed,
                );
                ctx.send_viewport_cmd(ViewportCommand::Close);
            }
        }
    }
}

fn main() -> eframe::Result {
    let smoke = std::env::args().nth(1).as_deref() == Some("--smoke");
    let passed = Arc::new(AtomicBool::new(false));
    let result = passed.clone();
    let opts = eframe::NativeOptions {
        viewport: egui::ViewportBuilder::default()
            .with_inner_size([480., 380.])
            .with_min_inner_size([320., 360.])
            .with_active(!smoke)
            .with_visible(!smoke),
        ..Default::default()
    };
    eframe::run_native(
        "Batch inspector",
        opts,
        Box::new(move |cc| {
            cc.egui_ctx.set_visuals(egui::Visuals::dark());
            Ok(Box::new(Desk::new(smoke, passed)))
        }),
    )?;
    if smoke {
        assert!(result.load(Ordering::Relaxed));
        println!("PASS native eframe update, worker, report, close");
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn boundaries() {
        let flag = AtomicBool::new(false);
        for value in ["", "-1", "3.14", "9223372036854775807 1"] {
            assert!(compute(value, &flag).is_err());
        }
        assert_eq!(compute("0\n9  1", &flag).unwrap().total, 10);
        flag.store(true, Ordering::Relaxed);
        assert_eq!(compute("1", &flag), Err("Cancelled"));
    }

    #[test]
    fn truncated_batch_cannot_pass() {
        let flag = AtomicBool::new(false);
        let mut value = "0 ".repeat(MAX_CHARS / 2);
        assert_eq!(compute(&value, &flag).unwrap().count, MAX_CHARS / 2);
        value.push('8');
        assert!(compute(&value, &flag).is_err());
    }

    #[test]
    fn cancelled_result_never_publishes() {
        let mut desk = Desk::new(false, Arc::default());
        let ctx = Context::default();
        for cancel in [true, false] {
            desk.start(&ctx);
            let id = desk.job.as_ref().unwrap().handle.thread().id();
            desk.start(&ctx);
            assert_eq!(desk.job.as_ref().unwrap().handle.thread().id(), id);
            let end = std::time::Instant::now() + std::time::Duration::from_secs(3);
            while !desk.job.as_ref().unwrap().handle.is_finished() {
                assert!(std::time::Instant::now() < end);
                thread::yield_now();
            }
            if cancel {
                desk.cancel();
            }
            desk.poll(&ctx);
            assert_eq!(desk.report.as_ref().unwrap().is_err(), cancel);
        }
    }

    #[test]
    fn keyboard_runs_real_frame() {
        let ctx = Context::default();
        let mut desk = Desk::new(false, Arc::default());
        let mut input = egui::RawInput::default();
        input.modifiers.ctrl = true;
        input.events.push(egui::Event::Key {
            key: Key::Enter,
            physical_key: None,
            pressed: true,
            repeat: false,
            modifiers: input.modifiers,
        });
        let out = ctx.run(input, |c| desk.draw(c));
        assert!(!out.shapes.is_empty() && desk.job.is_some());
    }
}
