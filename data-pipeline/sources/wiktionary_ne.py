"""
Wiktionary — Nepali (ne) and Sanskrit (sa) entries from English Wiktionary dump.
License: CC BY-SA 4.0 — attribution required.
https://en.wiktionary.org/wiki/Wiktionary:Database_download

Attribution: This app includes data from Wiktionary (https://en.wiktionary.org),
licensed under CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/).
"""
import bz2
import re
import sqlite3
from pathlib import Path
from xml.etree import ElementTree as ET

import requests
import mwparserfromhell
from tqdm import tqdm

DUMP_URL = "https://dumps.wikimedia.org/enwiktionary/latest/enwiktionary-latest-pages-articles.xml.bz2"
ATTRIBUTION = "English Wiktionary (CC BY-SA 4.0, https://creativecommons.org/licenses/by-sa/4.0/)"

LANG_HEADERS = {
    "ne": ["Nepali"],
    "sa": ["Sanskrit"],
}

_DEF_RE = re.compile(r"^#\s*(.+)$", re.MULTILINE)
_WIKILINK_RE = re.compile(r"\[\[(?:[^|\]]*\|)?([^\]]+)\]\]")
_TEMPLATE_RE = re.compile(r"\{\{[^}]+\}\}")


def _clean(text: str) -> str:
    text = _WIKILINK_RE.sub(r"\1", text)
    text = _TEMPLATE_RE.sub("", text)
    return text.strip()


def fetch(cache_dir: Path) -> Path:
    dest = cache_dir / "enwiktionary-dump.xml.bz2"
    if dest.exists():
        print(f"Using cached Wiktionary dump: {dest}")
        return dest
    print(f"Downloading Wiktionary dump — this is large (~900 MB)…")
    print(f"URL: {DUMP_URL}")
    resp = requests.get(DUMP_URL, stream=True, timeout=300)
    resp.raise_for_status()
    total = int(resp.headers.get("content-length", 0))
    with dest.open("wb") as f, tqdm(total=total, unit="B", unit_scale=True) as bar:
        for chunk in resp.iter_content(65536):
            f.write(chunk)
            bar.update(len(chunk))
    return dest


def _extract_definitions(wikitext: str, target_lang: str) -> str | None:
    """Extract first definition for target_lang section from wikitext."""
    headers = LANG_HEADERS.get(target_lang, [])
    if not headers:
        return None

    wikicode = mwparserfromhell.parse(wikitext)
    sections = wikicode.get_sections(levels=[2])
    for section in sections:
        headings = section.filter_headings()
        if not headings:
            continue
        heading_title = headings[0].title.strip()
        if heading_title not in headers:
            continue

        for match in _DEF_RE.finditer(str(section)):
            raw = match.group(1)
            cleaned = _clean(raw)
            if cleaned and not cleaned.startswith("#"):
                return cleaned[:500]
    return None


def load(conn: sqlite3.Connection, cache_dir: Path) -> int:
    dump_path = fetch(cache_dir)
    count = 0

    print("Parsing Wiktionary dump (this takes a few minutes)…")
    ns_map = {"mw": "http://www.mediawiki.org/xml/Special:Export-0.10/"}

    def _iter_pages():
        with bz2.open(str(dump_path), "rb") as fh:
            context = ET.iterparse(fh, events=("end",))
            for event, elem in context:
                tag = elem.tag.split("}")[-1] if "}" in elem.tag else elem.tag
                if tag == "page":
                    ns_elem = elem.find(".//{http://www.mediawiki.org/xml/Special:Export-0.10/}ns")
                    if ns_elem is not None and ns_elem.text != "0":
                        elem.clear()
                        continue
                    title_elem = elem.find(".//{http://www.mediawiki.org/xml/Special:Export-0.10/}title")
                    text_elem = elem.find(".//{http://www.mediawiki.org/xml/Special:Export-0.10/}text")
                    if title_elem is not None and text_elem is not None:
                        yield title_elem.text or "", text_elem.text or ""
                    elem.clear()

    conn.execute("BEGIN")
    try:
        for title, wikitext in _iter_pages():
            if not title or not wikitext:
                continue
            for lang_code in ("ne", "sa"):
                definition = _extract_definitions(wikitext, lang_code)
                if definition:
                    normalized = title.lower()
                    col = "description_ne" if lang_code == "ne" else "description_en"
                    conn.execute(
                        f"""
                        INSERT OR IGNORE INTO entries
                          (word, word_normalized, language, {col}, source)
                        VALUES (?, ?, ?, ?, ?)
                        """,
                        (title, normalized, lang_code, definition, ATTRIBUTION),
                    )
                    count += conn.execute("SELECT changes()").fetchone()[0]
        conn.execute("COMMIT")
    except Exception:
        conn.execute("ROLLBACK")
        raise
    return count
