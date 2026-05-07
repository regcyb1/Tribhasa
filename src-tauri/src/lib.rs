mod db;
mod hotkey;
mod lookup;
mod settings;
mod tray;
mod windows;
#[cfg(target_os = "macos")]
mod macos_service;

use std::time::Duration;
use tauri::{Manager, State, WindowEvent};
use tauri_plugin_autostart::ManagerExt;

// ── Commands ─────────────────────────────────────────────────────────────────

#[tauri::command]
async fn lookup(
    word: String,
    want_llm: bool,
    db: State<'_, db::DbState>,
    settings_state: State<'_, settings::SettingsState>,
    http: State<'_, lookup::HttpClient>,
) -> Result<lookup::LookupResult, String> {
    lookup::do_lookup(word, want_llm, &db, &settings_state, &http.0).await
}

#[tauri::command]
fn detect_language(text: String) -> Result<String, String> {
    Ok(lookup::detect_language_fn(&text).to_string())
}

#[tauri::command]
async fn get_history(
    limit: u32,
    db: State<'_, db::DbState>,
) -> Result<Vec<lookup::cache::HistoryEntry>, String> {
    let conn = db.0.lock().unwrap();
    Ok(lookup::cache::get_history(&conn, limit))
}

#[tauri::command]
async fn clear_history(db: State<'_, db::DbState>) -> Result<(), String> {
    let conn = db.0.lock().unwrap();
    lookup::cache::clear_history(&conn);
    Ok(())
}

#[tauri::command]
async fn get_settings(
    settings_state: State<'_, settings::SettingsState>,
) -> Result<settings::Settings, String> {
    Ok(settings_state.inner.read().unwrap().clone())
}

#[tauri::command]
async fn update_settings(
    new_settings: settings::Settings,
    settings_state: State<'_, settings::SettingsState>,
    app: tauri::AppHandle,
) -> Result<(), String> {
    let (old_hotkey, old_autostart) = {
        let s = settings_state.inner.read().unwrap();
        (s.hotkey.clone(), s.launch_on_startup)
    };
    let has_key = settings_state.get_api_key_impl(&new_settings.provider).is_some();
    {
        let mut s = settings_state.inner.write().unwrap();
        *s = new_settings.clone();
        s.has_api_key = has_key;
    }
    settings_state.save()?;

    if old_hotkey != new_settings.hotkey {
        let _ = hotkey::unregister_shortcut(&app, &old_hotkey);
        let _ = hotkey::register_shortcut(&app, &new_settings.hotkey);
    }
    if old_autostart != new_settings.launch_on_startup {
        let mgr = app.autolaunch();
        if new_settings.launch_on_startup {
            let _ = mgr.enable();
        } else {
            let _ = mgr.disable();
        }
    }
    Ok(())
}

#[tauri::command]
async fn set_api_key(
    provider: String,
    key: String,
    settings_state: State<'_, settings::SettingsState>,
) -> Result<(), String> {
    settings_state.set_api_key_impl(&provider, &key)?;
    settings_state.inner.write().unwrap().has_api_key = true;
    Ok(())
}

#[tauri::command]
async fn show_main_window(app: tauri::AppHandle) -> Result<(), String> {
    windows::show_main(&app).map_err(|e| e.to_string())
}

#[tauri::command]
async fn hide_popup(app: tauri::AppHandle) -> Result<(), String> {
    windows::hide_popup(&app).map_err(|e| e.to_string())
}

// ── Entry point ───────────────────────────────────────────────────────────────

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    #[allow(unused_mut)]
    let mut app = tauri::Builder::default()
        .plugin(tauri_plugin_positioner::init())
        .plugin(tauri_plugin_global_shortcut::Builder::new().build())
        .plugin(tauri_plugin_clipboard_manager::init())
        .plugin(tauri_plugin_autostart::init(
            tauri_plugin_autostart::MacosLauncher::LaunchAgent,
            None,
        ))
        .invoke_handler(tauri::generate_handler![
            lookup,
            detect_language,
            get_history,
            clear_history,
            get_settings,
            update_settings,
            set_api_key,
            show_main_window,
            hide_popup,
        ])
        .on_window_event(|window, event| {
            if window.label() == windows::POPUP_LABEL {
                if let WindowEvent::Focused(false) = event {
                    let _ = window.hide();
                }
            }
        })
        .setup(|app| {
            let config_dir = app.path().app_config_dir()?;
            std::fs::create_dir_all(&config_dir)?;
            let data_dir = app.path().app_data_dir()?;
            std::fs::create_dir_all(&data_dir)?;

            let dict_path = app
                .path()
                .resource_dir()
                .ok()
                .map(|r| r.join("dictionary.db"))
                .filter(|p| p.exists());
            let db = db::DbState::open(data_dir.join("data.db"), dict_path)
                .map_err(|e| format!("DB open failed: {e}"))?;
            app.manage(db);

            app.manage(settings::SettingsState::load(config_dir));

            let http = reqwest::Client::builder()
                .timeout(Duration::from_secs(30))
                .build()
                .map_err(|e| format!("HTTP client: {e}"))?;
            app.manage(lookup::HttpClient(http));

            tray::setup(app.handle())?;
            hotkey::setup(app.handle())?;
            #[cfg(target_os = "macos")]
            macos_service::setup(app.handle());
            Ok(())
        })
        .build(tauri::generate_context!())
        .expect("error while building tauri application");

    #[cfg(target_os = "macos")]
    app.set_activation_policy(tauri::ActivationPolicy::Accessory);

    app.run(|_, _| {});
}
