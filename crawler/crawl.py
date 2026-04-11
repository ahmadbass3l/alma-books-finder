#!/usr/bin/env python3
"""
Alma Books Finder — Crawler
Searches multiple book APIs for books featuring a character named "Alma".
Writes results to data/books.json.

Sources:
  - Open Library (openlibrary.org)
  - Google Books (public, no API key required)
  - Project Gutenberg (gutendex.com)
"""

import json
import os
import re
import hashlib
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

# ── Configuration ──────────────────────────────────────────────
DATA_DIR = Path(__file__).resolve().parent.parent / "data"
BOOKS_FILE = DATA_DIR / "books.json"
USER_AGENT = "AlmaBooksFinder/1.0 (https://github.com/ahmadbass3l/alma-books-finder)"
REQUEST_TIMEOUT = 20
RATE_LIMIT_PAUSE = 1.5  # seconds between API calls

SEARCH_QUERIES = [
    "Alma",
    "Alma children book",
    "Alma picture book",
    "Alma novel character",
    "Alma Kinderbuch",
    "Alma Bilderbuch",
    "Alma short story",
]

# ── Helpers ────────────────────────────────────────────────────

def make_id(title: str, author: str) -> str:
    """Generate a stable unique ID from title + author."""
    raw = f"{title.strip().lower()}|{author.strip().lower()}"
    return hashlib.sha256(raw.encode()).hexdigest()[:12]


def safe_get(url: str, params: dict = None) -> dict | None:
    """GET with error handling and rate limiting."""
    time.sleep(RATE_LIMIT_PAUSE)
    try:
        r = requests.get(
            url,
            params=params,
            headers={"User-Agent": USER_AGENT},
            timeout=REQUEST_TIMEOUT,
        )
        r.raise_for_status()
        return r.json()
    except Exception as e:
        print(f"  ⚠ Request failed: {url} — {e}")
        return None


def is_alma_relevant(title: str, description: str = "", subjects: list = None) -> bool:
    """
    Check if a book is likely about a character/person named Alma.
    Filters out false positives like 'Alma Mater', 'Almanac', etc.
    """
    subjects = subjects or []
    combined = f"{title} {description} {' '.join(subjects)}".lower()

    # Exclude common false positives
    exclusions = [
        "alma mater", "almanac", "almanach", "alma-ata",
        "alma mahler", "alma thomas", "alma hitchcock",
        "alma college", "alma university", "alma observatory",
        "alma telescope",  # ALMA radio telescope
        "alma tadema", "lorenz alma", "alma redemptoris",
        "alma w. thomas", "alma rose",  # specific person biographies
    ]
    title_lower = title.lower().strip()
    for excl in exclusions:
        if excl in title_lower or excl in combined:
            # Only allow if clearly about a fictional character named Alma
            if any(w in combined for w in ["character named alma", "story of alma", "alma and how she got"]):
                return True
            if excl in title_lower:
                return False

    # Title must contain "Alma" as a standalone word (name)
    if re.search(r'\balma\b', title, re.IGNORECASE):
        return True

    return False


def build_read_link(identifiers: dict, language: str = "en") -> str:
    """Build a reading link from available identifiers."""
    # Try Internet Archive / Open Library
    if identifiers.get("openlibrary_key"):
        return f"https://openlibrary.org{identifiers['openlibrary_key']}"
    if identifiers.get("isbn_13"):
        return f"https://openlibrary.org/isbn/{identifiers['isbn_13'][0]}"
    if identifiers.get("isbn_10"):
        return f"https://openlibrary.org/isbn/{identifiers['isbn_10'][0]}"
    if identifiers.get("gutenberg_id"):
        return f"https://www.gutenberg.org/ebooks/{identifiers['gutenberg_id']}"
    if identifiers.get("google_books_id"):
        return f"https://books.google.com/books?id={identifiers['google_books_id']}"
    return ""


# ── Open Library ───────────────────────────────────────────────

def search_open_library(query: str) -> list[dict]:
    """Search Open Library for books matching the query."""
    print(f"  📚 Open Library: '{query}'")
    results = []
    data = safe_get("https://openlibrary.org/search.json", {
        "q": query,
        "limit": 50,
        "fields": "key,title,author_name,first_publish_year,subject,language,isbn,description,cover_i",
    })
    if not data or "docs" not in data:
        return results

    for doc in data["docs"]:
        title = doc.get("title", "").strip()
        if not title or not is_alma_relevant(title, str(doc.get("description", "")), doc.get("subject", [])):
            continue

        authors = doc.get("author_name", ["Unbekannt"])
        author = ", ".join(authors[:3])
        year = doc.get("first_publish_year")
        languages = doc.get("language", [])
        subjects = doc.get("subject", [])[:10]
        isbn_list = doc.get("isbn", [])
        description_raw = doc.get("description", "")
        if isinstance(description_raw, dict):
            description_raw = description_raw.get("value", "")

        cover_url = ""
        cover_id = doc.get("cover_i")
        if cover_id:
            cover_url = f"https://covers.openlibrary.org/b/id/{cover_id}-M.jpg"

        identifiers = {
            "openlibrary_key": doc.get("key", ""),
            "isbn_13": [i for i in isbn_list if len(i) == 13][:1],
            "isbn_10": [i for i in isbn_list if len(i) == 10][:1],
        }

        results.append({
            "id": make_id(title, author),
            "title": title,
            "author": author,
            "year": year,
            "languages": languages[:5],
            "subjects": subjects,
            "description_en": str(description_raw)[:500] if description_raw else "",
            "description_de": "",
            "cover_url": cover_url,
            "read_link": build_read_link(identifiers),
            "read_link_lang": "en",
            "source": "Open Library",
            "source_url": f"https://openlibrary.org{doc.get('key', '')}",
            "identifiers": identifiers,
            "type": categorize_book(title, subjects),
        })

    return results


# ── Google Books ───────────────────────────────────────────────

def search_google_books(query: str) -> list[dict]:
    """Search Google Books API (public, no key needed)."""
    print(f"  📖 Google Books: '{query}'")
    results = []
    data = safe_get("https://www.googleapis.com/books/v1/volumes", {
        "q": query,
        "maxResults": 40,
        "printType": "books",
        "langRestrict": "",
    })
    if not data or "items" not in data:
        return results

    for item in data["items"]:
        info = item.get("volumeInfo", {})
        title = info.get("title", "").strip()
        if not title or not is_alma_relevant(title, info.get("description", ""), info.get("categories", [])):
            continue

        authors = info.get("authors", ["Unbekannt"])
        author = ", ".join(authors[:3])
        year_str = info.get("publishedDate", "")
        year = None
        if year_str:
            match = re.match(r"(\d{4})", year_str)
            if match:
                year = int(match.group(1))

        language = info.get("language", "")
        categories = info.get("categories", [])[:10]
        description = info.get("description", "")[:500]

        cover_url = ""
        image_links = info.get("imageLinks", {})
        if image_links:
            cover_url = image_links.get("thumbnail", image_links.get("smallThumbnail", ""))
            cover_url = cover_url.replace("http://", "https://") if cover_url else ""

        isbn_ids = info.get("industryIdentifiers", [])
        isbn_13 = [i["identifier"] for i in isbn_ids if i.get("type") == "ISBN_13"]
        isbn_10 = [i["identifier"] for i in isbn_ids if i.get("type") == "ISBN_10"]

        google_id = item.get("id", "")
        identifiers = {
            "google_books_id": google_id,
            "isbn_13": isbn_13[:1],
            "isbn_10": isbn_10[:1],
        }

        # Determine reading link and language
        read_link = ""
        read_link_lang = ""
        preview = info.get("previewLink", "")
        access_info = item.get("accessInfo", {})
        epub_available = access_info.get("epub", {}).get("isAvailable", False)
        pdf_available = access_info.get("pdf", {}).get("isAvailable", False)

        if epub_available or pdf_available:
            read_link = preview or f"https://books.google.com/books?id={google_id}"
            read_link_lang = language if language else "en"
        elif preview:
            read_link = preview
            read_link_lang = language if language else "en"
        else:
            read_link = build_read_link(identifiers)
            read_link_lang = language if language else "en"

        desc_en = description if language == "en" else ""
        desc_de = description if language == "de" else ""
        if not desc_en and not desc_de:
            desc_en = description  # default to original

        results.append({
            "id": make_id(title, author),
            "title": title,
            "author": author,
            "year": year,
            "languages": [language] if language else [],
            "subjects": categories,
            "description_en": desc_en,
            "description_de": desc_de,
            "cover_url": cover_url,
            "read_link": read_link,
            "read_link_lang": read_link_lang,
            "source": "Google Books",
            "source_url": info.get("infoLink", f"https://books.google.com/books?id={google_id}"),
            "identifiers": identifiers,
            "type": categorize_book(title, categories),
        })

    return results


# ── Project Gutenberg ──────────────────────────────────────────

def search_gutenberg(query: str) -> list[dict]:
    """Search Project Gutenberg via Gutendex API."""
    print(f"  📜 Gutenberg: '{query}'")
    results = []
    data = safe_get("https://gutendex.com/books/", {"search": query})
    if not data or "results" not in data:
        return results

    for book in data["results"]:
        title = book.get("title", "").strip()
        subjects = [s.strip() for s in book.get("subjects", [])]
        if not title or not is_alma_relevant(title, "", subjects):
            continue

        authors_list = book.get("authors", [])
        author = ", ".join([a.get("name", "Unbekannt") for a in authors_list[:3]])
        if not author:
            author = "Unbekannt"

        languages = book.get("languages", [])
        gut_id = book.get("id", "")

        # Get best format link
        formats = book.get("formats", {})
        read_link = ""
        for fmt_key in ["text/html", "text/html; charset=utf-8", "text/plain; charset=utf-8", "text/plain"]:
            if fmt_key in formats:
                read_link = formats[fmt_key]
                break
        if not read_link:
            read_link = f"https://www.gutenberg.org/ebooks/{gut_id}"

        # Determine language for link
        read_link_lang = "de" if "de" in languages else ("en" if "en" in languages else (languages[0] if languages else ""))

        cover_url = formats.get("image/jpeg", "")

        identifiers = {"gutenberg_id": str(gut_id)}

        results.append({
            "id": make_id(title, author),
            "title": title,
            "author": author,
            "year": None,
            "languages": languages,
            "subjects": subjects[:10],
            "description_en": "",
            "description_de": "",
            "cover_url": cover_url,
            "read_link": read_link,
            "read_link_lang": read_link_lang,
            "source": "Project Gutenberg",
            "source_url": f"https://www.gutenberg.org/ebooks/{gut_id}",
            "identifiers": identifiers,
            "type": categorize_book(title, subjects),
        })

    return results


# ── Categorisation ─────────────────────────────────────────────

def categorize_book(title: str, subjects: list) -> str:
    """Guess the book type from title and subjects."""
    combined = f"{title} {' '.join(subjects)}".lower()
    if any(w in combined for w in ["children", "kinder", "picture book", "bilderbuch", "juvenile", "young reader"]):
        return "children"
    if any(w in combined for w in ["short stor", "kurzgeschichte", "erzählung", "novelle", "tale"]):
        return "short_story"
    if any(w in combined for w in ["novel", "roman", "fiction"]):
        return "novel"
    if any(w in combined for w in ["poem", "gedicht", "poetry", "lyrik"]):
        return "poetry"
    if any(w in combined for w in ["newspaper", "zeitung", "magazine", "journal", "article"]):
        return "article"
    return "book"


# ── Deduplication ──────────────────────────────────────────────

def deduplicate(books: list[dict]) -> list[dict]:
    """Merge duplicate books, preferring richer records."""
    seen = {}
    for book in books:
        bid = book["id"]
        if bid not in seen:
            seen[bid] = book
        else:
            existing = seen[bid]
            # Merge: prefer non-empty fields
            if not existing["description_en"] and book["description_en"]:
                existing["description_en"] = book["description_en"]
            if not existing["description_de"] and book["description_de"]:
                existing["description_de"] = book["description_de"]
            if not existing["cover_url"] and book["cover_url"]:
                existing["cover_url"] = book["cover_url"]
            if not existing["read_link"] and book["read_link"]:
                existing["read_link"] = book["read_link"]
                existing["read_link_lang"] = book["read_link_lang"]
            if not existing["year"] and book["year"]:
                existing["year"] = book["year"]
            # Merge languages
            for lang in book.get("languages", []):
                if lang not in existing["languages"]:
                    existing["languages"].append(lang)
            # Merge subjects
            for subj in book.get("subjects", []):
                if subj not in existing["subjects"] and len(existing["subjects"]) < 15:
                    existing["subjects"].append(subj)
            # Prefer German reading link
            if book.get("read_link_lang") == "de" and existing.get("read_link_lang") != "de":
                existing["read_link"] = book["read_link"]
                existing["read_link_lang"] = "de"

    return list(seen.values())


# ── Merge with existing data ──────────────────────────────────

def load_existing() -> list[dict]:
    """Load existing books.json if it exists."""
    if BOOKS_FILE.exists():
        try:
            with open(BOOKS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data.get("books", [])
        except (json.JSONDecodeError, KeyError):
            pass
    return []


def save_books(books: list[dict]):
    """Save books to data/books.json."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    # Sort: books with covers first, then by year (newest first), then by title
    books.sort(key=lambda b: (
        0 if b.get("cover_url") else 1,
        -(b.get("year") or 0),
        b.get("title", "").lower(),
    ))

    output = {
        "last_updated": datetime.now(timezone.utc).isoformat(),
        "total_count": len(books),
        "books": books,
    }

    with open(BOOKS_FILE, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print(f"\n✅ Saved {len(books)} books to {BOOKS_FILE}")


# ── Main ──────────────────────────────────────────────────────

def main():
    print("=" * 60)
    print("🔭 Alma Books Finder — Crawler")
    print(f"   {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}")
    print("=" * 60)

    all_books = []

    for query in SEARCH_QUERIES:
        print(f"\n🔍 Searching: '{query}'")
        all_books.extend(search_open_library(query))
        all_books.extend(search_google_books(query))
        all_books.extend(search_gutenberg(query))

    print(f"\n📊 Raw results: {len(all_books)} books")

    # Merge with existing data
    existing = load_existing()
    if existing:
        print(f"📂 Existing books: {len(existing)}")
        all_books.extend(existing)

    # Deduplicate
    unique_books = deduplicate(all_books)
    print(f"🧹 After deduplication: {len(unique_books)} unique books")

    # Save
    save_books(unique_books)

    print("\n🎉 Crawl complete!")
    return len(unique_books)


if __name__ == "__main__":
    main()
