use rusqlite::{Connection, Result};
use std::path::Path;
use std::sync::Mutex;

pub struct DbState(pub Mutex<Connection>);

const SCHEMA: &str = "
CREATE TABLE IF NOT EXISTS entries (
    id INTEGER PRIMARY KEY,
    word TEXT NOT NULL,
    word_normalized TEXT NOT NULL,
    language TEXT NOT NULL,
    description_ne TEXT,
    description_en TEXT,
    description_sa TEXT,
    source TEXT,
    UNIQUE(word_normalized, language)
);
CREATE INDEX IF NOT EXISTS idx_word_norm ON entries(word_normalized);
CREATE INDEX IF NOT EXISTS idx_word_lang ON entries(language, word_normalized);

CREATE TABLE IF NOT EXISTS llm_cache (
    id INTEGER PRIMARY KEY,
    word TEXT NOT NULL,
    source_language TEXT NOT NULL,
    response_json TEXT NOT NULL,
    created_at INTEGER NOT NULL,
    UNIQUE(word, source_language)
);

CREATE TABLE IF NOT EXISTS history (
    id INTEGER PRIMARY KEY,
    word TEXT NOT NULL,
    source_language TEXT NOT NULL,
    looked_up_at INTEGER NOT NULL
);
";

impl DbState {
    pub fn open(data_path: impl AsRef<Path>, dict_path: Option<impl AsRef<Path>>) -> Result<Self> {
        let conn = Connection::open(data_path)?;
        conn.execute_batch("PRAGMA journal_mode=WAL; PRAGMA foreign_keys=ON;")?;
        conn.execute_batch(SCHEMA)?;

        if let Some(dict) = dict_path {
            let dict_str = dict.as_ref().to_string_lossy();
            // Attach read-only via URI
            let uri = format!("file:{}?mode=ro", dict_str);
            if let Err(e) = conn.execute_batch(&format!("ATTACH DATABASE '{uri}' AS dict")) {
                eprintln!("Warning: could not attach dictionary.db: {e}");
                eprintln!("  Run `python data-pipeline/build_dictionary.py` to build it.");
            }
        }

        Ok(DbState(Mutex::new(conn)))
    }
}
