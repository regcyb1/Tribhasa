use serde::{Deserialize, Serialize};
use std::path::PathBuf;
use std::sync::RwLock;

const KEYCHAIN_SERVICE: &str = "com.tribhasha.app";
const SETTINGS_FILE: &str = "settings.json";
const KEYS_FILE: &str = "api_keys.json";

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Settings {
    #[serde(default = "default_provider")]
    pub provider: String,
    #[serde(default = "default_hotkey")]
    pub hotkey: String,
    #[serde(default)]
    pub launch_on_startup: bool,
    #[serde(default = "default_theme")]
    pub theme: String,
    #[serde(skip, default)]
    pub has_api_key: bool,
}

fn default_provider() -> String {
    "openrouter".into()
}
fn default_hotkey() -> String {
    "CmdOrCtrl+Shift+D".into()
}
fn default_theme() -> String {
    "system".into()
}

impl Default for Settings {
    fn default() -> Self {
        Settings {
            provider: default_provider(),
            hotkey: default_hotkey(),
            launch_on_startup: false,
            theme: default_theme(),
            has_api_key: false,
        }
    }
}

pub struct SettingsState {
    pub inner: RwLock<Settings>,
    pub config_dir: PathBuf,
}

impl SettingsState {
    pub fn load(config_dir: PathBuf) -> Self {
        let path = config_dir.join(SETTINGS_FILE);
        let settings = std::fs::read_to_string(&path)
            .ok()
            .and_then(|s| serde_json::from_str::<Settings>(&s).ok())
            .unwrap_or_default();
        let state = SettingsState {
            inner: RwLock::new(settings.clone()),
            config_dir,
        };
        state.inner.write().unwrap().has_api_key =
            state.get_api_key_impl(&settings.provider).is_some();
        state
    }

    pub fn save(&self) -> Result<(), String> {
        let settings = self.inner.read().unwrap().clone();
        let json = serde_json::to_string_pretty(&settings).map_err(|e| e.to_string())?;
        let path = self.config_dir.join(SETTINGS_FILE);
        std::fs::write(path, json).map_err(|e| e.to_string())
    }

    fn keys_path(&self) -> PathBuf {
        self.config_dir.join(KEYS_FILE)
    }

    fn read_file_keys(&self) -> serde_json::Map<String, serde_json::Value> {
        std::fs::read_to_string(self.keys_path())
            .ok()
            .and_then(|s| serde_json::from_str(&s).ok())
            .unwrap_or_default()
    }

    pub fn get_api_key_impl(&self, provider: &str) -> Option<String> {
        // Keychain first
        if let Some(key) = keyring::Entry::new(KEYCHAIN_SERVICE, provider)
            .ok()
            .and_then(|e| e.get_password().ok())
            .filter(|k| !k.is_empty())
        {
            return Some(key);
        }
        // File fallback (works in dev / unsigned builds)
        self.read_file_keys()
            .get(provider)
            .and_then(|v| v.as_str())
            .filter(|k| !k.is_empty())
            .map(|s| s.to_string())
    }

    pub fn set_api_key_impl(&self, provider: &str, key: &str) -> Result<(), String> {
        let keychain_ok = keyring::Entry::new(KEYCHAIN_SERVICE, provider)
            .ok()
            .map(|e| e.set_password(key).is_ok())
            .unwrap_or(false);
        if keychain_ok {
            return Ok(());
        }
        // Keychain unavailable (unsigned/dev) — fall back to file
        eprintln!("[tribhasha] keychain unavailable; storing key in file fallback");
        let mut map = self.read_file_keys();
        map.insert(
            provider.to_string(),
            serde_json::Value::String(key.to_string()),
        );
        let json = serde_json::to_string_pretty(&serde_json::Value::Object(map))
            .map_err(|e| e.to_string())?;
        std::fs::write(self.keys_path(), json).map_err(|e| e.to_string())
    }
}

