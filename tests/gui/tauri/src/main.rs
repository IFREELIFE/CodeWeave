use tauri::Manager;

#[tauri::command]
fn inspect(input: String) -> Result<String, &'static str> {
    batch_model::inspect(&input)
}

#[tauri::command]
fn smoke_mode() -> bool {
    std::env::args().nth(1).as_deref() == Some("--smoke")
}

#[tauri::command]
fn finished(app: tauri::AppHandle, passed: bool) {
    if smoke_mode() {
        if passed {
            println!("PASS Tauri WebView, Vue submit, Rust IPC and retry");
        }
        app.exit(if passed { 0 } else { 1 });
    }
}

fn main() {
    tauri::Builder::default()
        .invoke_handler(tauri::generate_handler![inspect, smoke_mode, finished])
        .setup(|app| {
            if !smoke_mode() {
                app.get_webview_window("main")
                    .ok_or("missing window")?
                    .show()?;
            }
            Ok(())
        })
        .run(tauri::generate_context!())
        .expect("desktop startup failed");
}

#[test]
fn checks_untrusted_input_at_the_command_boundary() {
    assert!(inspect("1 ".repeat(4096)).is_err());
    assert!(inspect("-1".into()).is_err());
    assert_eq!(
        inspect(batch_model::SAMPLE.into()).unwrap(),
        batch_model::EXPECTED
    );
}
