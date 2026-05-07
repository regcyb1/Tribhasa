use tauri::{AppHandle, Manager, WebviewWindow};
use tauri_plugin_positioner::{Position, WindowExt};

pub const POPUP_LABEL: &str = "popup";
pub const MAIN_LABEL: &str = "main";

pub fn get_popup(app: &AppHandle) -> Option<WebviewWindow> {
    app.get_webview_window(POPUP_LABEL)
}

pub fn get_main(app: &AppHandle) -> Option<WebviewWindow> {
    app.get_webview_window(MAIN_LABEL)
}

pub fn show_main(app: &AppHandle) -> tauri::Result<()> {
    if let Some(w) = get_main(app) {
        w.show()?;
        w.unminimize().ok();
        w.set_focus()?;
    }
    Ok(())
}

pub fn hide_popup(app: &AppHandle) -> tauri::Result<()> {
    if let Some(w) = get_popup(app) {
        w.hide()?;
    }
    Ok(())
}

pub fn toggle_popup_at_tray(app: &AppHandle) -> tauri::Result<()> {
    let Some(w) = get_popup(app) else {
        return Ok(());
    };
    if w.is_visible().unwrap_or(false) {
        w.hide()?;
        return Ok(());
    }
    let _ = w.move_window(Position::TrayCenter);
    w.show()?;
    w.set_focus()?;
    Ok(())
}

#[allow(dead_code)]
pub fn toggle_popup_centered(app: &AppHandle) -> tauri::Result<()> {
    let Some(w) = get_popup(app) else {
        return Ok(());
    };
    if w.is_visible().unwrap_or(false) {
        w.hide()?;
        return Ok(());
    }
    let _ = w.move_window(Position::Center);
    w.show()?;
    w.set_focus()?;
    Ok(())
}
