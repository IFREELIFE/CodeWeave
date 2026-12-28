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
        // Consume the shortcut before the multiline editor sees it as a line break.
        let submit = ctx.input_mut(|i| i.consume_key(egui::Modifiers::CTRL, Key::Enter));
        egui::CentralPanel::default().show(ctx, |ui| {
            ui.spacing_mut().item_spacing.y = 12.0;
            ui.add_space(8.0);
            ui.horizontal(|ui| {
                let dark = ui.visuals().dark_mode;
                let accent = if dark {
                    Color32::from_rgb(120, 207, 201)
                } else {
                    Color32::from_rgb(12, 95, 91)
                };
                ui.label(
                    RichText::new("LOCAL  /  INVENTORY")
                        .monospace()
                        .color(accent),
                );
                ui.with_layout(egui::Layout::right_to_left(egui::Align::Center), |ui| {
                    if ui
                        .button(if dark { "Light theme" } else { "Dark theme" })
                        .clicked()
                    {
                        ctx.set_visuals(if dark {
                            egui::Visuals::light()
                        } else {
                            egui::Visuals::dark()
                        });
                    }
                });
            });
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
                if run.clicked() || submit {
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
                    ui.colored_label(ui.visuals().error_fg_color, *message);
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

    fn render(
        desk: &mut Desk,
        ctx: &Context,
        width: f32,
        scale: f32,
        events: Vec<egui::Event>,
    ) -> Vec<(String, egui::Rect)> {
        let rect = egui::Rect::from_min_size(egui::Pos2::ZERO, egui::vec2(width, 360.0));
        let mut input = egui::RawInput {
            screen_rect: Some(rect),
            events,
            ..Default::default()
        };
        input
            .viewports
            .get_mut(&egui::ViewportId::ROOT)
            .unwrap()
            .native_pixels_per_point = Some(scale);
        let frame = ctx.run(input, |c| desk.draw(c));
        assert_eq!(frame.pixels_per_point, scale);
        frame
            .shapes
            .into_iter()
            .filter_map(|paint| {
                let egui::Shape::Text(label) = paint.shape else {
                    return None;
                };
                let area = egui::Rect::from_min_size(label.pos, label.galley.size());
                let name = label.galley.text().to_owned();
                assert!(
                    paint.clip_rect.expand(1.0).contains_rect(area),
                    "clipped {name} at {area:?}"
                );
                assert!(
                    rect.expand(1.0).contains_rect(area),
                    "off screen {name} at {area:?}"
                );
                Some((name, area))
            })
            .collect()
    }

    fn click(desk: &mut Desk, ctx: &Context, text: &str) {
        let pos = render(desk, ctx, 480., 1., vec![])
            .into_iter()
            .find(|(label, _)| label == text)
            .unwrap()
            .1
            .center();
        for pressed in [true, false] {
            render(
                desk,
                ctx,
                480.,
                1.,
                vec![
                    egui::Event::PointerMoved(pos),
                    egui::Event::PointerButton {
                        pos,
                        button: egui::PointerButton::Primary,
                        pressed,
                        modifiers: egui::Modifiers::NONE,
                    },
                ],
            );
        }
    }

    #[test]
    fn theme_and_result_fit_minimum_and_regular_viewports() {
        for visuals in [egui::Visuals::dark(), egui::Visuals::light()] {
            for width in [320., 480.] {
                for scale in [1., 1.5, 2.] {
                    let ctx = Context::default();
                    ctx.set_visuals(visuals.clone());
                    let mut desk = Desk::new(false, Arc::default());
                    desk.report = Some(compute(&desk.input, &AtomicBool::new(false)));
                    let labels = render(&mut desk, &ctx, width, scale, vec![]);
                    for name in [
                        "Calculate   Ctrl+Enter",
                        "Cancel",
                        "96 units",
                        "7 entries    /    Largest batch 31",
                    ] {
                        assert!(labels.iter().any(|(s, _)| s == name), "missing {name}");
                    }
                }
            }
        }
    }

    #[test]
    fn pointer_changes_theme_and_retries_bad_batch() {
        let ctx = Context::default();
        ctx.set_visuals(egui::Visuals::dark());
        let mut desk = Desk::new(false, Arc::default());
        click(&mut desk, &ctx, "Light theme");
        assert!(!ctx.style().visuals.dark_mode);
        for (input, expected) in [("2 -1", "Use nonnegative quantities"), ("1 2", "3 units")] {
            desk.input = input.into();
            click(&mut desk, &ctx, "Calculate   Ctrl+Enter");
            assert!(desk.job.is_some());
            let deadline = std::time::Instant::now() + std::time::Duration::from_secs(5);
            while desk.job.is_some() {
                desk.poll(&ctx);
                assert!(std::time::Instant::now() < deadline);
                thread::yield_now();
            }
            assert!(render(&mut desk, &ctx, 480., 1., vec![])
                .iter()
                .any(|(s, _)| s == expected));
        }
    }
}
