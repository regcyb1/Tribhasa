pub mod cache;
pub mod detect;
pub mod llm;
pub mod sqlite;

pub use detect::detect as detect_language_fn;
#[allow(unused_imports)]
pub use detect::Language;

use serde::Serialize;

use crate::db::DbState;
use crate::settings::SettingsState;

#[derive(Debug, Clone, Serialize)]
pub struct LocalEntry {
    pub ne: Option<String>,
    pub en: Option<String>,
    pub sa: Option<String>,
}

#[derive(Debug, Clone, Serialize)]
pub struct LlmEntry {
    pub ne: Option<String>,
    pub en: Option<String>,
    pub sa: Option<String>,
    pub example: Option<String>,
}

#[derive(Debug, Clone, Serialize)]
pub struct LookupResult {
    pub word: String,
    pub source_language: String,
    pub local: Option<LocalEntry>,
    pub llm: Option<LlmEntry>,
    pub llm_status: String,
}

pub struct HttpClient(pub reqwest::Client);

pub async fn do_lookup(
    word: String,
    want_llm: bool,
    db: &DbState,
    settings_state: &SettingsState,
    client: &reqwest::Client,
) -> Result<LookupResult, String> {
    let word = word.trim().to_string();
    if word.is_empty() {
        return Err("empty word".into());
    }

    let lang = detect_language_fn(&word);
    let lang_str = lang.to_string();

    // History
    {
        let conn = db.0.lock().unwrap();
        cache::add_history(&conn, &word, &lang_str);
    }

    // Local dictionary
    let local: Option<LocalEntry> = {
        let conn = db.0.lock().unwrap();
        sqlite::lookup_local(&conn, &word, &lang_str).map(|e| LocalEntry {
            ne: e.ne,
            en: e.en,
            sa: e.sa,
        })
    };

    // LLM cache — always check (instant result if previously looked up)
    {
        let conn = db.0.lock().unwrap();
        if let Some(cached) = cache::get_llm_cache(&conn, &word, &lang_str) {
            return Ok(LookupResult {
                word,
                source_language: lang_str,
                local,
                llm: Some(LlmEntry {
                    ne: cached.descriptions.ne,
                    en: cached.descriptions.en,
                    sa: cached.descriptions.sa,
                    example: cached.example,
                }),
                llm_status: "cached".into(),
            });
        }
    }

    let settings = settings_state.inner.read().unwrap().clone();
    let api_key = settings_state.get_api_key_impl(&settings.provider);

    // If caller only wants dictionary result, stop here
    if !want_llm {
        let status = if api_key.is_some() { "local_only" } else { "no_api_key" };
        return Ok(LookupResult {
            word,
            source_language: lang_str,
            local,
            llm: None,
            llm_status: status.into(),
        });
    }

    let Some(key) = api_key else {
        let status = if local.is_some() { "local_only" } else { "no_api_key" };
        return Ok(LookupResult {
            word,
            source_language: lang_str,
            local,
            llm: None,
            llm_status: status.into(),
        });
    };

    let result = match settings.provider.as_str() {
        "openai"       => llm::call_openai(client, &key, &word, &lang).await,
        "openrouter"   => llm::call_openrouter(client, &key, &word, &lang).await,
        "huggingface"  => llm::call_huggingface(client, &key, &word, &lang).await,
        _              => llm::call_anthropic(client, &key, &word, &lang).await,
    };

    match result {
        Ok(resp) => {
            {
                let conn = db.0.lock().unwrap();
                cache::set_llm_cache(&conn, &word, &lang_str, &resp);
            }
            Ok(LookupResult {
                word,
                source_language: lang_str,
                local,
                llm: Some(LlmEntry {
                    ne: resp.descriptions.ne,
                    en: resp.descriptions.en,
                    sa: resp.descriptions.sa,
                    example: resp.example,
                }),
                llm_status: "fetched".into(),
            })
        }
        Err(e) => {
            eprintln!("LLM error: {e}");
            Ok(LookupResult {
                word,
                source_language: lang_str,
                local,
                llm: None,
                llm_status: "unavailable".into(),
            })
        }
    }
}
