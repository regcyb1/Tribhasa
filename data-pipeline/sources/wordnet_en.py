"""
Princeton WordNet 3.1 — English definitions.
License: WordNet 3.1 license (free for any purpose with attribution).
https://wordnet.princeton.edu/
"""
import sqlite3
from pathlib import Path

ATTRIBUTION = "Princeton WordNet 3.1, Princeton University (free license)"


def ensure_nltk_data():
    import nltk

    for pkg in ["wordnet", "omw-1.4"]:
        try:
            nltk.data.find(f"corpora/{pkg}")
        except LookupError:
            print(f"Downloading NLTK corpus: {pkg}")
            nltk.download(pkg, quiet=True)


def load(conn: sqlite3.Connection, _cache_dir: Path) -> int:
    ensure_nltk_data()
    from nltk.corpus import wordnet as wn  # noqa: PLC0415

    count = 0
    conn.execute("BEGIN")
    try:
        seen: set[str] = set()
        for synset in wn.all_synsets():
            lemmas = synset.lemma_names()
            definition = synset.definition()
            if not lemmas or not definition:
                continue
            word = lemmas[0].replace("_", " ")
            if word in seen:
                continue
            seen.add(word)
            normalized = word.lower()
            conn.execute(
                """
                INSERT OR IGNORE INTO entries
                  (word, word_normalized, language, description_en, source)
                VALUES (?, ?, 'en', ?, ?)
                """,
                (word, normalized, definition[:1000], ATTRIBUTION),
            )
            count += conn.execute("SELECT changes()").fetchone()[0]
        conn.execute("COMMIT")
    except Exception:
        conn.execute("ROLLBACK")
        raise
    return count
