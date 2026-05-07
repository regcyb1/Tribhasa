//! macOS Services menu integration.
//!
//! Registers a service provider so that right-clicking selected text in any
//! app shows "Look up in Tribhasha". When invoked, reads the selection from
//! the pasteboard, emits `popup:prefill`, and opens the lookup popup.
//!
//! `NSServices` is declared in `Info.plist` (merged at bundle time).
//! On first install macOS caches service registrations — run
//! `/System/Library/CoreServices/pbs -update` or log out/in if the menu
//! entry doesn't appear immediately.

use std::sync::OnceLock;

use objc::{
    declare::ClassDecl,
    runtime::{Class, Object, Sel},
    sel, sel_impl,
};
use tauri::{AppHandle, Emitter};

use crate::windows;

static APP_HANDLE: OnceLock<AppHandle> = OnceLock::new();

pub fn setup(app: &AppHandle) {
    APP_HANDLE.set(app.clone()).ok();
    unsafe { register() };
}

unsafe fn register() {
    let superclass = match Class::get("NSObject") {
        Some(c) => c,
        None => return,
    };
    let mut decl = match ClassDecl::new("TribhashaServiceProvider", superclass) {
        Some(d) => d,
        None => return, // already registered (hot-reload)
    };

    // Service method: - (void)lookupInTribhasha:(NSPasteboard*)pb
    //                              userData:(NSString*)ud
    //                                 error:(NSString**)err
    // `error` is NSString** — not Encode in objc 0.2. We receive it as usize
    // and never dereference it (we never set an error).
    extern "C" fn service_handler(
        _self: &Object,
        _cmd: Sel,
        pasteboard: *mut Object,
        _user_data: *mut Object,
        _error: usize,
    ) {
        unsafe {
            if let Some(text) = read_pasteboard_string(pasteboard) {
                if let Some(app) = APP_HANDLE.get() {
                    let _ = app.emit("popup:prefill", text);
                    let _ = windows::toggle_popup_at_tray(app)
                        .or_else(|_| windows::toggle_popup_centered(app));
                }
            }
        }
    }

    decl.add_method(
        sel!(lookupInTribhasha:userData:error:),
        service_handler as extern "C" fn(&Object, Sel, *mut Object, *mut Object, usize),
    );

    let cls = decl.register();
    let provider: *mut Object = objc::msg_send![cls, new];

    if let Some(ns_app_cls) = Class::get("NSApplication") {
        let ns_app: *mut Object = objc::msg_send![ns_app_cls, sharedApplication];
        let _: () = objc::msg_send![ns_app, setServicesProvider: provider];
    }
}

unsafe fn read_pasteboard_string(pb: *mut Object) -> Option<String> {
    if pb.is_null() {
        return None;
    }
    let ns_str_cls = Class::get("NSString")?;
    for type_utf8 in &["NSStringPboardType\0", "public.utf8-plain-text\0"] {
        let ns_type: *mut Object =
            objc::msg_send![ns_str_cls, stringWithUTF8String: type_utf8.as_ptr()];
        if ns_type.is_null() {
            continue;
        }
        let text: *mut Object = objc::msg_send![pb, stringForType: ns_type];
        if text.is_null() {
            continue;
        }
        let ptr: *const u8 = objc::msg_send![text, UTF8String];
        if ptr.is_null() {
            continue;
        }
        let len: usize = objc::msg_send![text, lengthOfBytesUsingEncoding: 4u64];
        let slice = std::slice::from_raw_parts(ptr, len);
        if let Ok(s) = std::str::from_utf8(slice) {
            if !s.is_empty() {
                return Some(s.to_owned());
            }
        }
    }
    None
}
