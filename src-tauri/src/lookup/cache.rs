use rusqlite::{params, Connection};
use serde::{Deserialize, Serialize};

use super::llm::LlmResponse;

pub fn get_llm_cache(conn: &Connection, word: &str, lang: &str) -> Option<LlmResponse> {
    conn.query_row(
        "SELECT response_json FROM llm_cache WHERE word = ?1 AND source_language = ?2",
        params![word, lang],
        |row| row.get::<_, String>(0),
    )
    .ok()
    .and_then(|json| serde_json::from_str(&json).ok())
}

pub fn set_llm_cache(conn: &Connection, word: &str, lang: &str, resp: &LlmResponse) {
    let json = serde_json::to_string(resp).unwrap_or_default();
    let _ = conn.execute(
        "INSERT OR REPLACE INTO llm_cache \
         (word, source_language, response_json, created_at) \
         VALUES (?1, ?2, ?3, unixepoch())",
        params![word, lang, json],
    );
}

pub fn add_history(conn: &Connection, word: &str, lang: &str) {
    let _ = conn.execute(
        "INSERT INTO history (word, source_language, looked_up_at) \
         VALUES (?1, ?2, unixepoch())",
        params![word, lang],
    );
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct HistoryEntry {
    pub id: i64,
    pub word: String,
    pub source_language: String,
    pub looked_up_at: i64,
}

pub fn get_history(conn: &Connection, limit: u32) -> Vec<HistoryEntry> {
    let mut stmt = match conn.prepare(
        "SELECT id, word, source_language, looked_up_at \
         FROM history ORDER BY looked_up_at DESC LIMIT ?1",
    ) {
        Ok(s) => s,
        Err(_) => return vec![],
    };
    let rows = stmt.query_map(params![limit], |row| {
        Ok(HistoryEntry {
            id: row.get(0)?,
            word: row.get(1)?,
            source_language: row.get(2)?,
            looked_up_at: row.get(3)?,
        })
    });
    match rows {
        Ok(mapped) => mapped.filter_map(|r| r.ok()).collect(),
        Err(_) => vec![],
    }
}

pub fn clear_history(conn: &Connection) {
    let _ = conn.execute("DELETE FROM history", []);
}
