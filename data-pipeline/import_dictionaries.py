#!/usr/bin/env python3
"""
Download and import dictionaries into dictionary.db.

Sources:
  - Nepali:   bikashpadhikari/nepali-brihat-sabdakosh-json (~122k entries, Devanagari)
  - English:  eddydn/DictionaryDatabase — Webster's OPTED (~70k entries)
  - Sanskrit: Monier-Williams Sanskrit-English Dictionary, Cologne CDSL (~188k entries)
              Requires: pip install -r data-pipeline/requirements.txt

Run from the tribhasha/ root:
    python3 data-pipeline/import_dictionaries.py
"""

import gzip
import json
import os
import sqlite3
import sys
import urllib.request
from collections import defaultdict
from pathlib import Path

DB_PATH = os.path.join(
    os.path.dirname(__file__), "..", "src-tauri", "resources", "dictionary.db"
)

NEPALI_URL = (
    "https://github.com/bikashpadhikari/nepali-brihat-sabdakosh-json"
    "/raw/main/sabdakosh.json.gz"
)
ENGLISH_URL = (
    "https://raw.githubusercontent.com/eddydn/DictionaryDatabase"
    "/master/EDMTDictionary.json"
)

SCHEMA = """
CREATE TABLE IF NOT EXISTS entries (
    id               INTEGER PRIMARY KEY,
    word             TEXT NOT NULL,
    word_normalized  TEXT NOT NULL,
    language         TEXT NOT NULL,
    description_ne   TEXT,
    description_en   TEXT,
    description_sa   TEXT,
    source           TEXT,
    UNIQUE(word_normalized, language)
);
CREATE INDEX IF NOT EXISTS idx_word_norm ON entries(word_normalized);
CREATE INDEX IF NOT EXISTS idx_word_lang ON entries(language, word_normalized);
"""


def download(url: str, dest: str):
    if os.path.exists(dest):
        print(f"  (cached) {dest}")
        return
    print(f"Downloading {url}")
    print(f"  → {dest}")
    urllib.request.urlretrieve(url, dest)


def import_nepali(conn: sqlite3.Connection):
    path = "/tmp/tribhasha_nepali.json.gz"
    download(NEPALI_URL, path)

    print("Parsing Nepali dictionary…")
    with gzip.open(path, "rt", encoding="utf-8") as f:
        data = json.load(f)

    rows = []
    for entry in data:
        word = entry.get("word", "").strip()
        if not word:
            continue

        senses: list[str] = []
        for defn in entry.get("definitions", []):
            for sense in defn.get("senses", []):
                s = sense.strip()
                if s:
                    senses.append(s)

        description_ne = " | ".join(senses) if senses else None
        rows.append(
            (word, word.strip(), "ne", description_ne, None, None, "brihat-sabdakosh")
        )

    conn.executemany(
        "INSERT OR IGNORE INTO entries"
        " (word, word_normalized, language, description_ne, description_en, description_sa, source)"
        " VALUES (?,?,?,?,?,?,?)",
        rows,
    )
    conn.commit()
    print(f"  → {len(rows):,} Nepali entries imported")


def import_english(conn: sqlite3.Connection):
    path = "/tmp/tribhasha_english.json"
    download(ENGLISH_URL, path)

    print("Parsing English dictionary…")
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    word_defs: dict[str, list[str]] = defaultdict(list)
    for entry in data:
        word = entry.get("word", "").strip()
        desc = entry.get("description", "").strip()
        pos  = entry.get("type", "").strip().strip("()")
        if not word or not desc:
            continue
        line = f"({pos}) {desc}" if pos else desc
        word_defs[word].append(line)

    rows = [
        (w, w.lower().strip(), "en", None, " | ".join(defs[:3]), None, "edmt-webster")
        for w, defs in word_defs.items()
    ]

    conn.executemany(
        "INSERT OR IGNORE INTO entries"
        " (word, word_normalized, language, description_ne, description_en, description_sa, source)"
        " VALUES (?,?,?,?,?,?,?)",
        rows,
    )
    conn.commit()
    print(f"  → {len(rows):,} English entries imported")


def import_sanskrit_mw(conn: sqlite3.Connection):
    """Import Monier-Williams Sanskrit-English Dictionary (requires indic-transliteration)."""
    try:
        sys.path.insert(0, os.path.dirname(__file__))
        from sources import monier_williams as mw
    except ImportError as e:
        print(f"\nSkipping Sanskrit (Monier-Williams): missing dependency — {e}")
        print("  Install with: pip install -r data-pipeline/requirements.txt")
        print("  Then re-run this script to add ~188k Sanskrit entries.\n")
        return 0

    print("Importing Monier-Williams Sanskrit-English Dictionary…")
    cache_dir = Path("/tmp/tribhasha_mw")
    cache_dir.mkdir(exist_ok=True)
    count = mw.load(conn, cache_dir)
    print(f"  → {count:,} Sanskrit entries imported")
    return count


def main():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)

    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
        print(f"Removed old {DB_PATH}")

    conn = sqlite3.connect(DB_PATH)
    conn.executescript(SCHEMA)

    import_nepali(conn)
    import_english(conn)
    import_sanskrit_mw(conn)

    total = conn.execute("SELECT COUNT(*) FROM entries").fetchone()[0]
    size_mb = os.path.getsize(DB_PATH) / 1_048_576
    print(f"\nDone!  {total:,} total entries  ({size_mb:.1f} MB)  → {DB_PATH}")
    conn.close()


if __name__ == "__main__":
    main()
