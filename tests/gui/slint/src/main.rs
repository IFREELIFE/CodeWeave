use batch_model::{inspect, EXPECTED, SAMPLE};

slint::slint! {
    import { Button, LineEdit, VerticalBox } from "std-widgets.slint";

    export component Inspector inherits Window {
        title: "Batch inspector";
        preferred-width: 500px;
        preferred-height: 260px;
        in-out property <string> input;
        in-out property <string> result: "Ready to calculate";
        callback calculate();
        VerticalBox {
            padding: 24px;
            spacing: 12px;
            Text { text: "Batch inspector"; font-size: 24px; }
            Text { text: "Enter whole quantities separated by spaces."; }
            LineEdit {
                text <=> root.input;
                edited(_) => { root.result = "Ready to calculate"; }
                accepted(_) => { root.calculate(); }
            }
            Button { text: "Calculate"; clicked => { root.calculate(); } }
            Text { text: root.result; wrap: word-wrap; font-size: 17px; }
        }
    }
}

fn main() -> Result<(), slint::PlatformError> {
    let window = Inspector::new()?;
    window.set_input(SAMPLE.into());
    let weak = window.as_weak();
    window.on_calculate(move || {
        if let Some(current) = weak.upgrade() {
            let value = inspect(current.get_input().as_str()).unwrap_or_else(str::to_owned);
            current.set_result(value.into());
        }
    });
    if std::env::args().nth(1).as_deref() == Some("--smoke") {
        window.set_input("-1".into());
        window.invoke_calculate();
        assert_eq!(window.get_result().as_str(), "Use nonnegative quantities");
        window.set_input(SAMPLE.into());
        window.invoke_calculate();
        assert_eq!(window.get_result().as_str(), EXPECTED);
        println!("PASS Slint callback, result and retry");
        return Ok(());
    }
    window.run()
}
