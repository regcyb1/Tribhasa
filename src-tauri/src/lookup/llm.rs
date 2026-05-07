use reqwest::Client;
use serde::{Deserialize, Serialize};

use super::detect::Language;

#[derive(Debug, Clone, Deserialize, Serialize)]
pub struct LlmDescriptions {
    pub ne: Option<String>,
    pub en: Option<String>,
    pub sa: Option<String>,
}

#[derive(Debug, Clone, Deserialize, Serialize)]
pub struct LlmResponse {
    pub word: String,
    pub source_language: String,
    pub descriptions: LlmDescriptions,
    pub example: Option<String>,
}

const SYSTEM_PROMPT: &str = concat!(
    "You are a trilingual dictionary for Nepali, Sanskrit, and English. ",
    "Return ONLY valid JSON with no markdown fences, no extra text. ",
    r#"Schema: {"word":"...","source_language":"ne|sa|en","descriptions":{"ne":"...","en":"...","sa":"..."},"example":"..."}"#
);

fn user_prompt(word: &str, lang: &Language) -> String {
    let lang_name = match lang {
        Language::Ne => "Nepali",
        Language::Sa => "Sanskrit",
        Language::En => "English",
    };
    format!(
        "Word: \"{word}\" (language: {lang_name})\n\
         Provide a short definition (≤2 sentences) in Nepali (ne), English (en), and Sanskrit (sa). \
         One example sentence in {lang_name}."
    )
}

// ── OpenAI-compatible call (OpenAI, OpenRouter, HuggingFace all share this) ──

async fn call_openai_compat(
    client: &Client,
    api_key: &str,
    endpoint: &str,
    model: &str,
    word: &str,
    lang: &Language,
    extra_headers: &[(&str, &str)],
) -> Result<LlmResponse, String> {
    #[derive(Serialize)]
    struct Msg {
        role: String,
        content: String,
    }
    #[derive(Serialize)]
    struct Body {
        model: String,
        max_tokens: u32,
        response_format: serde_json::Value,
        messages: Vec<Msg>,
    }

    let prompt = user_prompt(word, lang);
    let body = Body {
        model: model.to_string(),
        max_tokens: 512,
        response_format: serde_json::json!({"type": "json_object"}),
        messages: vec![
            Msg { role: "system".into(), content: SYSTEM_PROMPT.into() },
            Msg { role: "user".into(), content: prompt },
        ],
    };

    let mut req = client
        .post(endpoint)
        .bearer_auth(api_key)
        .json(&body);

    for (k, v) in extra_headers {
        req = req.header(*k, *v);
    }

    let resp = req.send().await.map_err(|e| e.to_string())?;

    if !resp.status().is_success() {
        let status = resp.status();
        let text = resp.text().await.unwrap_or_default();
        return Err(format!("{status}: {text}"));
    }

    #[derive(Deserialize)]
    struct ChoiceMsg { content: String }
    #[derive(Deserialize)]
    struct Choice { message: ChoiceMsg }
    #[derive(Deserialize)]
    struct Envelope { choices: Vec<Choice> }

    let env: Envelope = resp.json().await.map_err(|e| e.to_string())?;
    let text = env
        .choices
        .into_iter()
        .next()
        .map(|c| c.message.content)
        .ok_or_else(|| "empty response".to_string())?;

    serde_json::from_str(&text).map_err(|e| format!("JSON parse: {e} | raw: {text}"))
}

// ── Provider-specific wrappers ────────────────────────────────────────────────

pub async fn call_anthropic(
    client: &Client,
    api_key: &str,
    word: &str,
    lang: &Language,
) -> Result<LlmResponse, String> {
    #[derive(Serialize)]
    struct Msg<'a> { role: &'a str, content: &'a str }
    #[derive(Serialize)]
    struct Body<'a> { model: &'a str, max_tokens: u32, system: &'a str, messages: Vec<Msg<'a>> }

    let prompt = user_prompt(word, lang);
    let body = Body {
        model: "claude-sonnet-4-6",
        max_tokens: 512,
        system: SYSTEM_PROMPT,
        messages: vec![Msg { role: "user", content: &prompt }],
    };

    let resp = client
        .post("https://api.anthropic.com/v1/messages")
        .header("x-api-key", api_key)
        .header("anthropic-version", "2023-06-01")
        .json(&body)
        .send()
        .await
        .map_err(|e| e.to_string())?;

    if !resp.status().is_success() {
        let status = resp.status();
        let text = resp.text().await.unwrap_or_default();
        return Err(format!("Anthropic {status}: {text}"));
    }

    #[derive(Deserialize)]
    struct Block { text: String }
    #[derive(Deserialize)]
    struct Envelope { content: Vec<Block> }

    let env: Envelope = resp.json().await.map_err(|e| e.to_string())?;
    let text = env.content.into_iter().next().map(|b| b.text)
        .ok_or_else(|| "empty Anthropic response".to_string())?;

    serde_json::from_str(&text).map_err(|e| format!("JSON parse: {e} | raw: {text}"))
}

pub async fn call_openai(
    client: &Client,
    api_key: &str,
    word: &str,
    lang: &Language,
) -> Result<LlmResponse, String> {
    call_openai_compat(
        client, api_key,
        "https://api.openai.com/v1/chat/completions",
        "gpt-4o-mini",
        word, lang, &[],
    ).await
}

pub async fn call_openrouter(
    client: &Client,
    api_key: &str,
    word: &str,
    lang: &Language,
) -> Result<LlmResponse, String> {
    call_openai_compat(
        client, api_key,
        "https://openrouter.ai/api/v1/chat/completions",
        "meta-llama/llama-3.1-8b-instruct:free",
        word, lang,
        &[
            ("HTTP-Referer", "https://tribhasha.app"),
            ("X-Title", "Tribhasha"),
        ],
    ).await
}

pub async fn call_huggingface(
    client: &Client,
    api_key: &str,
    word: &str,
    lang: &Language,
) -> Result<LlmResponse, String> {
    // HuggingFace serverless inference supports OpenAI-compatible chat API
    call_openai_compat(
        client, api_key,
        "https://router.huggingface.co/hf-inference/models/\
         HuggingFaceH4/zephyr-7b-beta/v1/chat/completions",
        "HuggingFaceH4/zephyr-7b-beta",
        word, lang, &[],
    ).await
}
