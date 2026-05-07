#!/usr/bin/env python3
"""
Tribhasha dictionary builder.

Downloads and processes public-domain / open-licensed data sources and
writes a single SQLite database for offline lookup.

Usage:
    python build_dictionary.py [--out PATH] [--cache DIR] [--sources mw,wn,wikt]

Defaults:
    --out     ../src-tauri/resources/dictionary.db
    --cache   .cache/
    --sources mw,wn,wikt      (all sources)
"""
import argparse
import sqlite3
import sys
from pathlib import Path

SCHEMA = """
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
"""

VALID_SOURCES = {"mw", "wn", "wikt"}


def build(out_path: Path, cache_dir: Path, sources: set[str]) -> None:
    cache_dir.mkdir(parents=True, exist_ok=True)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(out_path))
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL")
    conn.executescript(SCHEMA)

    total = 0

    if "mw" in sources:
        from sources.monier_williams import load as load_mw  # noqa: PLC0415
        print("\n── Monier-Williams Sanskrit-English ──")
        n = load_mw(conn, cache_dir)
        print(f"   inserted {n:,} entries")
        total += n

    if "wn" in sources:
        from sources.wordnet_en import load as load_wn  # noqa: PLC0415
        print("\n── Princeton WordNet (English) ──")
        n = load_wn(conn, cache_dir)
        print(f"   inserted {n:,} entries")
        total += n

    if "wikt" in sources:
        from sources.wiktionary_ne import load as load_wikt  # noqa: PLC0415
        print("\n── Wiktionary (Nepali + Sanskrit) ──")
        n = load_wikt(conn, cache_dir)
        print(f"   inserted {n:,} entries")
        total += n

    conn.execute("PRAGMA optimize")
    conn.close()
    size_mb = out_path.stat().st_size / 1_048_576
    print(f"\n✓ {total:,} total entries → {out_path} ({size_mb:.1f} MB)")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out",
        default=str(Path(__file__).parent.parent / "src-tauri" / "resources" / "dictionary.db"),
        help="Output SQLite path",
    )
    parser.add_argument(
        "--cache",
        default=str(Path(__file__).parent / ".cache"),
        help="Directory for downloaded source files",
    )
    parser.add_argument(
        "--sources",
        default="mw,wn,wikt",
        help="Comma-separated list of sources to include: mw,wn,wikt",
    )
    args = parser.parse_args()

    requested = {s.strip() for s in args.sources.split(",")}
    unknown = requested - VALID_SOURCES
    if unknown:
        print(f"Unknown sources: {unknown}. Valid: {VALID_SOURCES}", file=sys.stderr)
        sys.exit(1)

    build(Path(args.out), Path(args.cache), requested)


if __name__ == "__main__":
    main()
