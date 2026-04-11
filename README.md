# 📚 Alma Books Finder

Eine automatisierte Plattform, die Bücher, Kinderbücher und Kurzgeschichten sammelt, in denen **Alma** die Hauptfigur ist. Die Datenbank wird monatlich durch einen Web-Crawler aktualisiert und über GitHub Pages als interaktive Website bereitgestellt.

🌐 **Live:** [https://ahmadbass3l.github.io/alma-books-finder/](https://ahmadbass3l.github.io/alma-books-finder/)

---

## 🏗 Architektur

![System Architecture](docs/architecture.svg)

### Überblick

Das System besteht aus drei Hauptkomponenten:

| Komponente | Technologie | Beschreibung |
|---|---|---|
| **Crawler** | Python 3.12 | Durchsucht mehrere Buch-APIs nach Werken mit der Hauptfigur Alma |
| **Datenbank** | `data/books.json` | Leichtgewichtige JSON-Datei im Repository — kein externer Datenbankserver nötig |
| **Frontend** | HTML / CSS / JS | Statische Website, gehostet auf GitHub Pages |
| **Automatisierung** | GitHub Actions | Monatlicher Cron-Job, der den Crawler ausführt und die Daten aktualisiert |

### Datenfluss

```
┌─────────────────┐     API-Anfragen     ┌──────────────────┐
│  Open Library    │ ──────────────────▶  │                  │
│  Google Books    │ ──────────────────▶  │   Crawler (Py)   │
│  Gutenberg       │ ──────────────────▶  │                  │
└─────────────────┘                       └────────┬─────────┘
                                                   │
                                          Schreibt Daten
                                                   │
                                                   ▼
                                          ┌──────────────────┐
                                          │  data/books.json │
                                          └────────┬─────────┘
                                                   │
                                          Wird gelesen via fetch()
                                                   │
                                                   ▼
                                          ┌──────────────────┐
                                          │  Frontend (HTML)  │
                                          │  GitHub Pages     │
                                          └────────┬─────────┘
                                                   │
                                                   ▼
                                          ┌──────────────────┐
                                          │  Benutzer         │
                                          │  (Browser)        │
                                          └──────────────────┘
```

### Monatlicher Ablauf (GitHub Actions)

1. **Trigger:** Am 1. jedes Monats um 06:00 UTC (oder manuell via `workflow_dispatch`)
2. **Crawl:** Python-Script durchsucht alle konfigurierten Quellen
3. **Merge:** Neue Funde werden mit bestehenden Daten zusammengeführt und dedupliziert
4. **Commit:** Aktualisierte `books.json` wird automatisch committed und gepusht
5. **Deploy:** GitHub Pages aktualisiert die Website automatisch

---

## 📁 Projektstruktur

```
alma-books-finder/
├── .github/
│   └── workflows/
│       └── crawl.yml          # GitHub Actions: monatlicher Crawler-Lauf
├── crawler/
│   ├── crawl.py               # Haupt-Crawler-Script
│   └── requirements.txt       # Python-Abhängigkeiten
├── data/
│   └── books.json             # Buch-Datenbank (automatisch aktualisiert)
├── docs/
│   └── architecture.svg       # Architekturdiagramm
├── frontend/
│   ├── index.html             # Website-Einstiegspunkt
│   ├── style.css              # Styles (Dark/Light Mode)
│   └── app.js                 # Frontend-Logik (Suche, Filter, Sortierung)
└── README.md                  # Diese Datei
```

---

## 📊 Datenbankschema

Jedes Buch in `data/books.json` hat folgende Felder:

| Feld | Typ | Beschreibung |
|---|---|---|
| `id` | string | Eindeutige ID (SHA256-Hash von Titel + Autor) |
| `title` | string | Buchtitel |
| `author` | string | Autor(en) |
| `year` | number \| null | Erstveröffentlichungsjahr |
| `languages` | string[] | Verfügbare Sprachen (ISO 639-1) |
| `subjects` | string[] | Themen / Kategorien |
| `description_en` | string | Zusammenfassung auf Englisch |
| `description_de` | string | Zusammenfassung auf Deutsch |
| `cover_url` | string | URL zum Buchcover |
| `read_link` | string | Link zum Online-Lesen (bevorzugt DE, dann EN) |
| `read_link_lang` | string | Sprache des Leselinks |
| `source` | string | Quelle (Open Library / Google Books / Gutenberg) |
| `source_url` | string | Link zur Quellseite |
| `type` | string | `children` \| `novel` \| `short_story` \| `poetry` \| `article` \| `book` |
| `identifiers` | object | ISBN-13, ISBN-10, Google Books ID, Gutenberg ID, etc. |

---

## 🔍 Datenquellen

| Quelle | API | Kosten | Was wird gesucht |
|---|---|---|---|
| [Open Library](https://openlibrary.org) | REST (openlibrary.org/search.json) | Kostenlos | Bücher mit Alma im Titel |
| [Google Books](https://books.google.com) | REST (googleapis.com/books/v1) | Kostenlos (öffentlich) | Bücher, Kinderbücher, Kurzgeschichten |
| [Project Gutenberg](https://www.gutenberg.org) | REST (gutendex.com) | Kostenlos | Ältere/klassische Werke |

### False-Positive-Filter

Der Crawler filtert automatisch irrelevante Ergebnisse heraus, z.B.:
- Alma Mater (Universitätsbegriff)
- ALMA Teleskop (Radioteleskop in Chile)
- Almanac/Almanach
- Biografien über Personen namens Alma (Alma Mahler, Alma Thomas, etc.)

---

## 🖥 Frontend-Features

- **Suche:** Volltextsuche über Titel, Autor, Themen und Beschreibungen
- **Filter:** Nach Buchtyp (Kinderbuch, Roman, etc.) und Sprache
- **Sortierung:** Neueste/Älteste zuerst, alphabetisch
- **Dark/Light Mode:** Folgt den Systemeinstellungen, manuell umschaltbar
- **Responsive:** Funktioniert auf Desktop und Mobilgeräten
- **Leselinks:** Direkter Zugang zu Online-Versionen (bevorzugt Deutsch)

---

## 🚀 Lokal starten

### Crawler manuell ausführen

```bash
pip install -r crawler/requirements.txt
python crawler/crawl.py
```

### Frontend lokal testen

```bash
# Beliebiger HTTP-Server, z.B.:
cd frontend
python -m http.server 8000
# → http://localhost:8000
```

---

## 🔧 Konfiguration

### Suchbegriffe anpassen

In `crawler/crawl.py` → `SEARCH_QUERIES`:

```python
SEARCH_QUERIES = [
    "Alma",
    "Alma children book",
    "Alma picture book",
    # Weitere Suchbegriffe hinzufügen...
]
```

### Crawler-Zeitplan ändern

In `.github/workflows/crawl.yml`:

```yaml
schedule:
  - cron: '0 6 1 * *'  # 1. des Monats, 06:00 UTC
```

---

## 📄 Lizenz

MIT License — frei nutzbar.
