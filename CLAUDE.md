# VoiceReader

An ebook/PDF/EPUB reader with per-character text-to-speech. Each character in a book gets their own distinct voice that stays consistent throughout. Users configure voice assignments per book via a web UI.

## Architecture

### Tech Stack
- **Backend**: Python 3 + FastAPI
- **Database**: SQLite via aiosqlite
- **Frontend**: Vanilla HTML/CSS/JS (no build tools)
- **TTS Engine**: edge-tts (Microsoft Edge TTS, 300+ free voices)
- **Book Parsing**: ebooklib (EPUB), PyMuPDF/fitz (PDF), BeautifulSoup (HTML cleanup)
- **Audio Playback**: pygame.mixer or mpv via subprocess
- **Runs in**: Termux on Android, served locally on http://localhost:8000

### Core Pipeline

```
Import Book → Parse into Chapters → Split into Segments → Classify Segments
→ User Reviews/Assigns Characters → TTS Synthesizes per Segment → Playback
```

1. **Import**: User uploads or selects a local file (EPUB/PDF)
2. **Parse**: Extract raw text, split into chapters
3. **Segment**: Break chapters into paragraphs/dialogue blocks
4. **Classify**: Detect dialogue (quoted text) vs narration. Attribute dialogue to characters using three tiers:
   - **Tier 1 (MVP)**: Auto-detect quoted text, user manually assigns character names
   - **Tier 2**: Heuristic detection of dialogue tags ("said Alice", "Bob replied")
   - **Tier 3**: LLM-assisted speaker identification via Claude API
5. **Configure**: User assigns a TTS voice to each character via config page
6. **Synthesize**: Generate audio per segment using the mapped voice
7. **Playback**: Play segments sequentially with a reader UI showing highlighted text

### Data Model

```sql
-- Books table
CREATE TABLE books (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    author TEXT,
    filepath TEXT NOT NULL,
    format TEXT NOT NULL CHECK(format IN ('epub', 'pdf')),
    cover_image BLOB,
    total_chapters INTEGER DEFAULT 0,
    parsing_status TEXT DEFAULT 'pending' CHECK(parsing_status IN ('pending', 'parsing', 'parsed', 'error')),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Characters per book (narrator is a special entry)
CREATE TABLE characters (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    book_id INTEGER NOT NULL REFERENCES books(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    voice_id TEXT,             -- edge-tts voice identifier
    voice_preview_url TEXT,    -- cached preview audio path
    is_narrator BOOLEAN DEFAULT FALSE,
    color TEXT,                -- UI color for highlighting
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(book_id, name)
);

-- Text segments (the playback unit)
CREATE TABLE segments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    book_id INTEGER NOT NULL REFERENCES books(id) ON DELETE CASCADE,
    chapter_index INTEGER NOT NULL,
    position INTEGER NOT NULL,       -- order within chapter
    segment_type TEXT NOT NULL CHECK(segment_type IN ('narration', 'dialogue', 'chapter_title')),
    text TEXT NOT NULL,
    character_id INTEGER REFERENCES characters(id),
    audio_cache_path TEXT,           -- path to cached TTS audio file
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Voice registry (cached list of available TTS voices)
CREATE TABLE voices (
    id TEXT PRIMARY KEY,             -- e.g. "en-US-GuyNeural"
    name TEXT NOT NULL,              -- display name
    language TEXT NOT NULL,
    gender TEXT,
    sample_url TEXT                  -- cached sample audio path
);

-- Reading progress
CREATE TABLE reading_progress (
    book_id INTEGER PRIMARY KEY REFERENCES books(id) ON DELETE CASCADE,
    chapter_index INTEGER DEFAULT 0,
    segment_position INTEGER DEFAULT 0,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### Project Structure

```
voicereader/
├── CLAUDE.md              # This file
├── requirements.txt       # Python dependencies
├── run.py                 # Entry point
├── src/
│   ├── api/               # FastAPI routes
│   │   ├── __init__.py
│   │   ├── books.py       # Book CRUD, import, listing
│   │   ├── characters.py  # Character management, voice assignment
│   │   ├── playback.py    # Playback control, progress tracking
│   │   └── voices.py      # Voice listing, preview
│   ├── core/              # Business logic
│   │   ├── __init__.py
│   │   ├── config.py      # App configuration
│   │   ├── database.py    # SQLite connection, migrations
│   │   └── pipeline.py    # Orchestrates parse → segment → classify
│   ├── parsers/           # Book format parsers
│   │   ├── __init__.py
│   │   ├── base.py        # Abstract parser interface
│   │   ├── epub_parser.py
│   │   └── pdf_parser.py
│   ├── tts/               # Text-to-speech engine
│   │   ├── __init__.py
│   │   ├── engine.py      # Abstract TTS interface
│   │   ├── edge_tts.py    # edge-tts implementation
│   │   └── cache.py       # Audio file caching
│   ├── models/            # Pydantic models
│   │   ├── __init__.py
│   │   └── schemas.py     # Request/response schemas
│   ├── static/            # Frontend assets
│   │   ├── css/
│   │   │   └── style.css
│   │   └── js/
│   │       ├── app.js     # Main app logic
│   │       ├── reader.js  # Reader/playback UI
│   │       └── config.js  # Character config UI
│   └── templates/         # Jinja2 HTML templates
│       ├── base.html
│       ├── library.html   # Book library/home page
│       ├── reader.html    # Reading + playback page
│       └── config.html    # Per-book character/voice config page
├── tests/
│   ├── test_parsers.py
│   ├── test_pipeline.py
│   └── test_tts.py
└── data/
    ├── books/             # Imported book files
    ├── cache/             # Cached TTS audio segments
    └── voicereader.db     # SQLite database (auto-created)
```

## Pages / UI

### 1. Library Page (`/`)
- Grid of imported books with covers
- Import button (file picker or path input)
- Shows parsing status per book
- Click a book → go to reader or config

### 2. Book Config Page (`/book/{id}/config`)
- List of detected characters with assigned voices
- Narrator always present as first entry
- Voice dropdown per character (filterable by language/gender)
- "Preview" button plays a sample of the voice reading a line from that character
- "Auto-detect characters" button re-runs detection
- Color picker per character (for text highlighting in reader)

### 3. Reader Page (`/book/{id}/read`)
- Book text displayed with character dialogue color-coded
- Play/Pause/Stop controls
- Speed control (TTS rate adjustment)
- Chapter navigation sidebar
- Current segment highlighted during playback
- Progress bar showing position in chapter
- Auto-scroll follows playback

## Commands

```bash
# Install dependencies
pip install -r requirements.txt

# Run the app
python run.py

# Run tests
pytest tests/
```

## Development Guidelines

- All async: use async/await for I/O operations
- Cache aggressively: TTS audio is expensive, cache every segment
- Segments are the atomic unit: every operation works on segments
- Narrator is always character index 0 for every book
- Voice IDs follow edge-tts naming: e.g. "en-US-GuyNeural"
- Frontend communicates via JSON REST API, no websockets needed for MVP
- Keep parsing and TTS synthesis as background tasks (FastAPI BackgroundTasks)
- Error messages should be user-friendly, log technical details to console
