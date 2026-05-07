#[derive(Debug, Clone, PartialEq, Eq, serde::Serialize, serde::Deserialize)]
#[serde(rename_all = "lowercase")]
pub enum Language {
    Ne,
    Sa,
    En,
}

impl Language {
    pub fn as_str(&self) -> &'static str {
        match self {
            Language::Ne => "ne",
            Language::Sa => "sa",
            Language::En => "en",
        }
    }
}

impl std::fmt::Display for Language {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.write_str(self.as_str())
    }
}

const VIRAMA: char = '\u{094D}';
const VISARGA: char = '\u{0903}';
// Vocalic r (ṛ), long vocalic r (ṝ), vocalic l (ḷ) — rare/absent in Nepali
const VOCALIC_R: char = '\u{090B}';
const VOCALIC_R_LONG: char = '\u{0960}';
const VOCALIC_L: char = '\u{090C}';

// Retroflex: ण (ṇa U+0923), ष (ṣa U+0937) appear in Sanskrit loanwords;
// ज्ञ and क्ष are the strongest Sanskrit conjunct signals.
const CONJUNCTS_SA: &[&str] = &[
    "ज्ञ", // jña
    "क्ष", // kṣa
    "ष्ट", // ṣṭa
    "ष्ठ", // ṣṭha
    "ष्ण", // ṣṇa
    "ङ्ग", // ṅga
    "ञ्च", // ñca
    "ञ्ज", // ñja
    "ण्ड", // ṇḍa
    "त्र", // tra  (also Nepali but high Sanskrit weight)
    "श्र", // śra (also Nepali but high Sanskrit weight)
];

// Weight: each conjunct hit scores +2; vocalic/visarga chars score +1.
// If score > 0 → Sanskrit. Otherwise → Nepali.
const SCORE_CONJUNCT: i32 = 2;
const SCORE_SPECIAL_CHAR: i32 = 1;
const SCORE_VIRAMA_DENSITY: i32 = 1; // per 20% density above threshold

pub fn detect(text: &str) -> Language {
    let trimmed = text.trim();
    if trimmed.is_empty() {
        return Language::En;
    }

    let total_chars = trimmed.chars().count();
    let devanagari_count = trimmed
        .chars()
        .filter(|c| ('\u{0900}'..='\u{097F}').contains(c))
        .count();

    // Less than half Devanagari → treat as Latin/English
    if devanagari_count < total_chars / 2 + 1 {
        return Language::En;
    }

    // Score for Sanskrit signals
    let mut score: i32 = 0;

    for conjunct in CONJUNCTS_SA {
        if trimmed.contains(conjunct) {
            score += SCORE_CONJUNCT;
        }
    }

    for ch in trimmed.chars() {
        if ch == VOCALIC_R || ch == VOCALIC_R_LONG || ch == VOCALIC_L {
            score += SCORE_SPECIAL_CHAR;
        }
        if ch == VISARGA {
            score += SCORE_SPECIAL_CHAR;
        }
    }

    // Virama density: Sanskrit texts cluster many conjuncts
    let virama_count = trimmed.chars().filter(|&c| c == VIRAMA).count();
    let consonants: usize = trimmed
        .chars()
        .filter(|c| is_devanagari_consonant(*c))
        .count();
    if consonants > 0 {
        let density = virama_count * 100 / consonants;
        // >30% virama-per-consonant = heavily conjunct-laden → Sanskrit
        if density > 30 {
            score += (density as i32 - 30) / 10 * SCORE_VIRAMA_DENSITY;
        }
    }

    if score > 0 {
        Language::Sa
    } else {
        Language::Ne
    }
}

fn is_devanagari_consonant(c: char) -> bool {
    // Consonant block: U+0915–U+0939 + U+0958–U+095F (extended)
    ('\u{0915}'..='\u{0939}').contains(&c) || ('\u{0958}'..='\u{095F}').contains(&c)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn english_latin() {
        assert_eq!(detect("knowledge"), Language::En);
        assert_eq!(detect("water"), Language::En);
        assert_eq!(detect("hello world"), Language::En);
    }

    #[test]
    fn nepali_basic() {
        assert_eq!(detect("पानी"), Language::Ne);  // pāni – water (Nepali)
        assert_eq!(detect("घर"), Language::Ne);    // ghar – house
        assert_eq!(detect("माया"), Language::Ne);  // māyā – love
    }

    #[test]
    fn sanskrit_conjuncts() {
        assert_eq!(detect("ज्ञान"), Language::Sa);   // jñāna – knowledge (ज्ञ conjunct)
        assert_eq!(detect("क्षमा"), Language::Sa);   // kṣamā – forgiveness (क्ष conjunct)
        assert_eq!(detect("क्षत्रिय"), Language::Sa); // kṣatriya (क्ष)
        assert_eq!(detect("यज्ञ"), Language::Sa);    // yajña (ज्ञ)
        // धर्म is used in both Sa and Ne; no strong Sanskrit marker → defaults Ne
        assert_eq!(detect("धर्म"), Language::Ne);
    }

    #[test]
    fn sanskrit_vocalic() {
        assert_eq!(detect("ऋषि"), Language::Sa);   // ṛṣi – sage (has vocalic ṛ)
    }

    #[test]
    fn sanskrit_visarga() {
        assert_eq!(detect("नमः"), Language::Sa);    // namaḥ – visarga → Sanskrit
        assert_eq!(detect("रामः"), Language::Sa);   // rāmaḥ
    }

    #[test]
    fn empty_string() {
        assert_eq!(detect(""), Language::En);
    }

    #[test]
    fn mixed_mostly_latin() {
        assert_eq!(detect("hello नमस्ते"), Language::En); // Latin majority
    }
}
