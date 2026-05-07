use std::thread;
use std::time::Duration;

use enigo::{Direction, Enigo, Key, Keyboard, Settings};
use tauri::{AppHandle, Emitter};
use tauri_plugin_clipboard_manager::ClipboardExt;
use tauri_plugin_global_shortcut::{GlobalShortcutExt, ShortcutState};

use crate::windows;

pub const DEFAULT_SHORTCUT: &str = "CmdOrCtrl+Shift+D";
pub const PREFILL_EVENT: &str = "popup:prefill";

pub fn setup(app: &AppHandle) -> tauri::Result<()> {
    let handle = app.clone();
    app.global_shortcut()
        .on_shortcut(DEFAULT_SHORTCUT, move |_app, _shortcut, event| {
            if event.state == ShortcutState::Pressed {
                trigger_lookup(handle.clone());
            }
        })
        .map_err(|e| tauri::Error::Anyhow(anyhow::anyhow!("{}", e)))
}

#[allow(dead_code)]
pub fn register_shortcut(app: &AppHandle, shortcut: &str) -> Result<(), String> {
    let handle = app.clone();
    app.global_shortcut()
        .on_shortcut(shortcut, move |_app, _shortcut, event| {
            if event.state == ShortcutState::Pressed {
                trigger_lookup(handle.clone());
            }
        })
        .map_err(|e| e.to_string())
}

#[allow(dead_code)]
pub fn unregister_shortcut(app: &AppHandle, shortcut: &str) -> Result<(), String> {
    app.global_shortcut()
        .unregister(shortcut)
        .map_err(|e| e.to_string())
}

fn trigger_lookup(app: AppHandle) {
    thread::spawn(move || {
        let selected = capture_selection(&app);
        let _ = app.emit(PREFILL_EVENT, selected.unwrap_or_default());
        let _ = windows::toggle_popup_at_tray(&app)
            .or_else(|_| windows::toggle_popup_centered(&app));
    });
}

fn capture_selection(app: &AppHandle) -> Option<String> {
    let clipboard = app.clipboard();

    let old: Option<String> = clipboard.read_text().ok();

    if simulate_copy().is_err() {
        return None;
    }
    thread::sleep(Duration::from_millis(150));

    let new: Option<String> = clipboard.read_text().ok();

    if let Some(ref t) = old {
        let _ = clipboard.write_text(t.clone());
    } else {
        let _ = clipboard.write_text(String::new());
    }

    match (old, new) {
        (None, Some(t)) if !t.is_empty() => Some(t),
        (Some(old_t), Some(new_t)) if new_t != old_t && !new_t.is_empty() => Some(new_t),
        _ => None,
    }
}

fn simulate_copy() -> Result<(), String> {
    // small delay — hotkey modifier keys may still be held by the user
    thread::sleep(Duration::from_millis(50));

    let mut enigo = Enigo::new(&Settings::default()).map_err(|e| e.to_string())?;

    #[cfg(target_os = "macos")]
    let modifier = Key::Meta;
    #[cfg(not(target_os = "macos"))]
    let modifier = Key::Control;

    enigo
        .key(modifier, Direction::Press)
        .map_err(|e| e.to_string())?;
    enigo
        .key(Key::Unicode('c'), Direction::Click)
        .map_err(|e| e.to_string())?;
    enigo
        .key(modifier, Direction::Release)
        .map_err(|e| e.to_string())?;

    Ok(())
}
