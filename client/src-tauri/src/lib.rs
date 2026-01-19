use base64::Engine;
use enigo::{Enigo, Coordinate, Button, Mouse, Keyboard, Settings};
use futures_util::{SinkExt, StreamExt};
use scrap::{Capturer, Display};
use std::io::ErrorKind::WouldBlock;
use std::thread;
use std::time::Duration;
use tokio_tungstenite::{connect_async, tungstenite::Message};

// ==================== Tauri Commands ====================

#[tauri::command]
fn greet(name: &str) -> String {
    format!("Hello, {}! You've been greeted from Rust!", name)
}

#[tauri::command]
async fn connect_to_service() -> Result<String, String> {
    let url = "ws://127.0.0.1:8765";

    match connect_async(url).await {
        Ok((mut ws_stream, _)) => {
            let handshake = serde_json::json!({"type": "handshake"});
            ws_stream
                .send(Message::Text(handshake.to_string().into()))
                .await
                .map_err(|e| format!("Send error: {}", e))?;

            if let Some(msg) = ws_stream.next().await {
                match msg {
                    Ok(Message::Text(text)) => {
                        return Ok(format!("Service responded: {}", text));
                    }
                    _ => return Err("Unexpected message type".to_string()),
                }
            }
            Err("No response from service".to_string())
        }
        Err(e) => Err(format!("Connection failed: {}", e)),
    }
}

/// Get screen dimensions
#[tauri::command]
fn get_screen_size() -> Result<String, String> {
    let display = Display::primary().map_err(|e| e.to_string())?;
    let width = display.width();
    let height = display.height();
    Ok(serde_json::json!({"width": width, "height": height}).to_string())
}

/// Capture the screen and return base64-encoded raw BGRA data
#[tauri::command]
fn capture_screenshot() -> Result<String, String> {
    let display = Display::primary().map_err(|e| e.to_string())?;
    let width = display.width();
    let height = display.height();

    let mut capturer = Capturer::new(display).map_err(|e| e.to_string())?;

    // Try to capture a frame
    for _ in 0..10 {
        match capturer.frame() {
            Ok(frame) => {
                let b64 = base64::engine::general_purpose::STANDARD.encode(&*frame);
                return Ok(serde_json::json!({
                    "width": width,
                    "height": height,
                    "format": "bgra",
                    "data": b64
                })
                .to_string());
            }
            Err(ref e) if e.kind() == WouldBlock => {
                thread::sleep(Duration::from_millis(20));
                continue;
            }
            Err(e) => return Err(e.to_string()),
        }
    }
    Err("Timeout capturing screen".to_string())
}

/// Move mouse to absolute position
#[tauri::command]
fn mouse_move(x: i32, y: i32) -> Result<(), String> {
    let mut enigo = Enigo::new(&Settings::default()).map_err(|e| e.to_string())?;
    enigo.move_mouse(x, y, Coordinate::Abs).map_err(|e| e.to_string())?;
    Ok(())
}

/// Perform a mouse click at current position
#[tauri::command]
fn mouse_click() -> Result<(), String> {
    let mut enigo = Enigo::new(&Settings::default()).map_err(|e| e.to_string())?;
    enigo.button(Button::Left, enigo::Direction::Click).map_err(|e| e.to_string())?;
    Ok(())
}

/// Type text
#[tauri::command]
fn type_text(text: String) -> Result<(), String> {
    let mut enigo = Enigo::new(&Settings::default()).map_err(|e| e.to_string())?;
    enigo.text(&text).map_err(|e| e.to_string())?;
    Ok(())
}

// ==================== App Entry ====================

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    tauri::Builder::default()
        .plugin(tauri_plugin_opener::init())
        .invoke_handler(tauri::generate_handler![
            greet,
            connect_to_service,
            capture_screenshot,
            get_screen_size,
            mouse_move,
            mouse_click,
            type_text
        ])
        .run(tauri::generate_context!())
        .expect("error while running tauri application");
}
