"""
Monier-Williams Sanskrit-English Dictionary
Source: Cologne Digital Sanskrit Lexicon (public domain)
https://www.sanskrit-lexicon.uni-koeln.de/
"""
import re
import sqlite3
import urllib.request
from pathlib import Path

try:
    from indic_transliteration import sanscript
    from indic_transliteration.sanscript import transliterate
    _HAS_TRANSLITERATION = True
except ImportError:
    _HAS_TRANSLITERATION = False

MW_URL = (
    "https://www.sanskrit-lexicon.uni-koeln.de/"
    "scans/MWScan/2020/web/webtc/download/mwtc.txt"
)
ATTRIBUTION = "Monier-Williams Sanskrit-English Dictionary, Cologne Digital Sanskrit Lexicon (public domain)"


def _devanagari(slp1_text: str) -> str:
    if not _HAS_TRANSLITERATION:
        return slp1_text
    try:
        return transliterate(slp1_text, sanscript.SLP1, sanscript.DEVANAGARI)
    except Exception:
        return slp1_text


def _strip_html(text: str) -> str:
    return re.sub(r"<[^>]+>", "", text).strip()


def fetch(cache_dir: Path) -> Path:
    dest = cache_dir / "mwtc.txt"
    if dest.exists():
        print(f"  (cached) {dest}")
        return dest
    print(f"Downloading Monier-Williams from Cologne CDSL (~50 MB)…")
    urllib.request.urlretrieve(MW_URL, dest)
    print(f"  → saved to {dest}")
    return dest


def iter_entries(cache_dir: Path):
    """Yield (word_devanagari, english_def) from MW tab-encoded dump."""
    path = fetch(cache_dir)
    key_re = re.compile(r"<k1>([^<]+)")
    entry_re = re.compile(r"<e>(.+)$")

    with path.open(encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.rstrip()
            if not line:
                continue
            if line.startswith("<L>"):
                k1 = key_re.search(line)
                ent = entry_re.search(line)
                if k1 and ent:
                    slp1_word = k1.group(1).strip()
                    definition = _strip_html(ent.group(1))
                    if slp1_word and definition:
                        deva = _devanagari(slp1_word)
                        yield deva, definition
            else:
                parts = line.split("\t", 1)
                if len(parts) == 2:
                    word, definition = parts
                    yield word.strip(), definition.strip()


def load(conn: sqlite3.Connection, cache_dir: Path) -> int:
    count = 0
    conn.execute("BEGIN")
    try:
        for deva, en_def in iter_entries(cache_dir):
            normalized = deva.strip()
            conn.execute(
                """
                INSERT OR IGNORE INTO entries
                  (word, word_normalized, language, description_en, source)
                VALUES (?, ?, 'sa', ?, ?)
                """,
                (deva, normalized, en_def[:1000], ATTRIBUTION),
            )
            count += conn.execute("SELECT changes()").fetchone()[0]
        conn.execute("COMMIT")
    except Exception:
        conn.execute("ROLLBACK")
        raise
    return count
