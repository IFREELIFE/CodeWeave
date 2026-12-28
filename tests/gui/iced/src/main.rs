use batch_model::{inspect, EXPECTED, READY, SAMPLE};
use iced::widget::{button, column, text, text_input};
use iced::{Element, Size};

struct Inspector {
    input: String,
    result: String,
}

impl Default for Inspector {
    fn default() -> Self {
        Self {
            input: SAMPLE.into(),
            result: READY.into(),
        }
    }
}

#[derive(Clone, Debug)]
enum Message {
    Edit(String),
    Submit,
}

impl Inspector {
    fn update(&mut self, message: Message) {
        match message {
            Message::Edit(value) => {
                self.input = value;
                self.result = READY.into();
            }
            Message::Submit => self.result = inspect(&self.input).unwrap_or_else(str::to_owned),
        }
    }

    fn view(&self) -> Element<'_, Message> {
        column![
            text("Batch inspector").size(26),
            text("Enter whole quantities separated by spaces."),
            text_input("Quantities", &self.input)
                .on_input(Message::Edit)
                .on_submit(Message::Submit)
                .padding(10),
            button("Calculate").on_press(Message::Submit),
            text(&self.result).size(18)
        ]
        .padding(24)
        .spacing(14)
        .into()
    }
}

fn smoke() {
    let mut app = Inspector::default();
    app.update(Message::Edit("-1".into()));
    app.update(Message::Submit);
    assert_eq!(app.result, "Use nonnegative quantities");
    app.update(Message::Edit(SAMPLE.into()));
    assert_eq!(app.result, READY);
    app.update(Message::Submit);
    let _tree = app.view();
    assert_eq!(app.result, EXPECTED);
}

fn main() -> iced::Result {
    if std::env::args().nth(1).as_deref() == Some("--smoke") {
        smoke();
        println!("PASS iced messages, view and retry");
        return Ok(());
    }
    iced::application("Batch inspector", Inspector::update, Inspector::view)
        .window_size(Size::new(500.0, 276.0))
        .run()
}

#[test]
fn invalid_then_retry() {
    smoke();
}
