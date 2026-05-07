import { invoke } from "@tauri-apps/api/core";

export type Language = "ne" | "sa" | "en";

export type LocalEntry = { ne?: string; en?: string; sa?: string };
export type LlmEntry = { ne?: string; en?: string; sa?: string; example?: string };
export type LlmStatus = "cached" | "fetched" | "unavailable" | "no_api_key" | "local_only";

export type LookupResult = {
  word: string;
  source_language: Language;
  local: LocalEntry | null;
  llm: LlmEntry | null;
  llm_status: LlmStatus;
};

export type HistoryEntry = {
  id: number;
  word: string;
  source_language: Language;
  looked_up_at: number;
};

export type Settings = {
  provider: "anthropic" | "openai" | "openrouter" | "huggingface";
  hotkey: string;
  launch_on_startup: boolean;
  theme: "system" | "light" | "dark";
  has_api_key: boolean;
};

export const lookupWord = (word: string, wantLlm = false) =>
  invoke<LookupResult>("lookup", { word, wantLlm });

export const detectLanguage = (text: string) =>
  invoke<Language>("detect_language", { text });

export const getHistory = (limit = 50) =>
  invoke<HistoryEntry[]>("get_history", { limit });

export const clearHistory = () => invoke<void>("clear_history");

export const getSettings = () => invoke<Settings>("get_settings");

export const updateSettings = (settings: Settings) =>
  invoke<void>("update_settings", { newSettings: settings });

export const setApiKey = (provider: string, key: string) =>
  invoke<void>("set_api_key", { provider, key });

export const showMainWindow = () => invoke<void>("show_main_window");

export const hidePopup = () => invoke<void>("hide_popup");
