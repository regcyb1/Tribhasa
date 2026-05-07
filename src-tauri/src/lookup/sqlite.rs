use rusqlite::{params, Connection};

pub struct DictionaryEntry {
    pub ne: Option<String>,
    pub en: Option<String>,
    pub sa: Option<String>,
}

/// Look up a word in the bundled dictionary, merging all language rows for the same word.
pub fn lookup_local(conn: &Connection, word: &str, _lang: &str) -> Option<DictionaryEntry> {
    let word_norm = word.to_lowercase();
    let mut ne: Option<String> = None;
    let mut en: Option<String> = None;
    let mut sa: Option<String> = None;

    for table in &["dict.entries", "entries"] {
        let sql = format!(
            "SELECT description_ne, description_en, description_sa \
             FROM {table} WHERE word_normalized = ?1"
        );
        let Ok(mut stmt) = conn.prepare(&sql) else { continue };
        let Ok(rows) = stmt.query_map(params![&word_norm], |row| {
            Ok((
                row.get::<_, Option<String>>(0)?,
                row.get::<_, Option<String>>(1)?,
                row.get::<_, Option<String>>(2)?,
            ))
        }) else { continue };

        for row in rows.flatten() {
            if ne.is_none() { ne = row.0; }
            if en.is_none() { en = row.1; }
            if sa.is_none() { sa = row.2; }
        }
        if ne.is_some() || en.is_some() || sa.is_some() {
            break;
        }
    }

    if ne.is_none() && en.is_none() && sa.is_none() {
        None
    } else {
        Some(DictionaryEntry { ne, en, sa })
    }
}
