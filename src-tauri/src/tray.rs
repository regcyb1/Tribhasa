use tauri::{
    image::Image,
    menu::{Menu, MenuItem, PredefinedMenuItem},
    tray::{MouseButton, MouseButtonState, TrayIconBuilder, TrayIconEvent},
    AppHandle, Emitter,
};

use crate::windows;

const ICON_BYTES: &[u8] = include_bytes!("../icons/32x32.png");

pub fn setup(app: &AppHandle) -> tauri::Result<()> {
    let open_lookup = MenuItem::with_id(app, "open_lookup", "Open Lookup", true, None::<&str>)?;
    let open_main = MenuItem::with_id(app, "open_main", "Open Main Window", true, None::<&str>)?;
    let settings = MenuItem::with_id(app, "settings", "Settings", true, None::<&str>)?;
    let sep = PredefinedMenuItem::separator(app)?;
    let quit = MenuItem::with_id(app, "quit", "Quit Tribhasha", true, None::<&str>)?;

    let menu = Menu::with_items(app, &[&open_lookup, &open_main, &settings, &sep, &quit])?;

    let icon = Image::from_bytes(ICON_BYTES)?;

    #[allow(unused_mut)]
    let mut builder = TrayIconBuilder::with_id("tribhasha-tray")
        .icon(icon)
        .tooltip("Tribhasha")
        .menu(&menu)
        .show_menu_on_left_click(false)
        .on_menu_event(|app, event| match event.id.as_ref() {
            "open_lookup" => {
                let _ = windows::toggle_popup_at_tray(app);
            }
            "open_main" => {
                let _ = windows::show_main(app);
            }
            "settings" => {
                let _ = windows::show_main(app);
                if let Some(main) = windows::get_main(app) {
                    let _ = main.emit("navigate", "/main/settings");
                }
            }
            "quit" => app.exit(0),
            _ => {}
        })
        .on_tray_icon_event(|tray, event| {
            tauri_plugin_positioner::on_tray_event(tray.app_handle(), &event);
            if let TrayIconEvent::Click {
                button: MouseButton::Left,
                button_state: MouseButtonState::Up,
                ..
            } = event
            {
                let _ = windows::toggle_popup_at_tray(tray.app_handle());
            }
        });

    #[cfg(target_os = "macos")]
    {
        builder = builder.icon_as_template(true);
    }

    builder.build(app)?;
    Ok(())
}
