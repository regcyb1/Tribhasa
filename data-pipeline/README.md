# Tribhasha Data Pipeline

Builds `dictionary.db` from three public-domain / open-licensed sources.

## Sources

| ID | Source | Language | License |
|----|--------|----------|---------|
| `mw` | Monier-Williams Sanskrit-English Dictionary | Sanskrit → English | Public domain (Cologne Digitization) |
| `wn` | Princeton WordNet 3.1 | English | [WordNet license](https://wordnet.princeton.edu/license-and-commercial-use) (free) |
| `wikt` | English Wiktionary dump | Nepali + Sanskrit | CC BY-SA 4.0 |

Attribution for Wiktionary content must be preserved in any distribution —
see `sources/wiktionary_ne.py` for the required notice.

## Setup

```bash
cd data-pipeline
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Run

```bash
# All sources (recommended for production)
python build_dictionary.py

# Individual sources
python build_dictionary.py --sources mw
python build_dictionary.py --sources wn
python build_dictionary.py --sources mw,wn

# Custom output path
python build_dictionary.py --out /tmp/test.db

# Reuse previously downloaded files (stored in .cache/)
python build_dictionary.py  # subsequent runs skip re-download automatically
```

Output: `../src-tauri/resources/dictionary.db`

## Download sizes

| Source | Compressed | Notes |
|--------|-----------|-------|
| Monier-Williams (`mwtc.txt`) | ~7 MB | One-time download |
| WordNet (via NLTK) | ~12 MB | NLTK downloads automatically |
| Wiktionary XML dump | ~900 MB | Significant; skip with `--sources mw,wn` for dev |

For development builds, `--sources mw,wn` is sufficient and fast (~5 min).
The full build with Wiktionary takes ~20 min depending on hardware.

## Output schema

The `entries` table matches the spec exactly:

```sql
CREATE TABLE entries (
    id INTEGER PRIMARY KEY,
    word TEXT NOT NULL,
    word_normalized TEXT NOT NULL,   -- lowercase, stripped
    language TEXT NOT NULL,          -- 'ne' | 'sa' | 'en'
    description_ne TEXT,
    description_en TEXT,
    description_sa TEXT,
    source TEXT
);
```

At runtime, the app ATTACHes `dictionary.db` read-only to the main `data.db`
connection and queries it as `dict.entries`.
