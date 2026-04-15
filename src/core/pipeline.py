"""
Pipeline: Import book → Parse → Segment → Classify → Ready for voice config.
"""
import re
from src.core.database import get_db
from src.parsers.epub_parser import EpubParser
from src.parsers.pdf_parser import PdfParser


def get_parser(book_format: str):
    if book_format == "epub":
        return EpubParser()
    elif book_format == "pdf":
        return PdfParser()
    raise ValueError(f"Unsupported format: {book_format}")


async def process_book(book_id: int):
    """Run the full import pipeline for a book."""
    db = await get_db()
    try:
        row = await db.execute_fetchall(
            "SELECT id, filepath, format FROM books WHERE id = ?", (book_id,)
        )
        if not row:
            return
        book = row[0]

        await db.execute(
            "UPDATE books SET parsing_status = 'parsing' WHERE id = ?", (book_id,)
        )
        await db.commit()

        try:
            parser = get_parser(book["format"])
            chapters = parser.parse(book["filepath"])

            await db.execute(
                "UPDATE books SET total_chapters = ? WHERE id = ?",
                (len(chapters), book_id),
            )

            # Create narrator character
            await db.execute(
                "INSERT OR IGNORE INTO characters (book_id, name, is_narrator, color) VALUES (?, 'Narrator', TRUE, '#AAAAAA')",
                (book_id,),
            )
            narrator_row = await db.execute_fetchall(
                "SELECT id FROM characters WHERE book_id = ? AND is_narrator = TRUE",
                (book_id,),
            )
            narrator_id = narrator_row[0][0]

            for ch_idx, chapter in enumerate(chapters):
                segments = segment_chapter(chapter["text"])
                for pos, seg in enumerate(segments):
                    char_id = narrator_id if seg["type"] == "narration" else None
                    await db.execute(
                        "INSERT INTO segments (book_id, chapter_index, position, segment_type, text, character_id) VALUES (?, ?, ?, ?, ?, ?)",
                        (book_id, ch_idx, pos, seg["type"], seg["text"], char_id),
                    )

            await db.execute(
                "UPDATE books SET parsing_status = 'parsed' WHERE id = ?", (book_id,)
            )
            await db.commit()

        except Exception as e:
            await db.execute(
                "UPDATE books SET parsing_status = 'error' WHERE id = ?", (book_id,)
            )
            await db.commit()
            raise e

    finally:
        await db.close()


def segment_chapter(text: str) -> list[dict]:
    """Split chapter text into narration and dialogue segments."""
    segments = []
    # Match text in quotes (dialogue) vs everything else (narration)
    pattern = re.compile(r'(["\u201c])(.*?)(["\u201d])', re.DOTALL)

    last_end = 0
    for match in pattern.finditer(text):
        # Narration before this dialogue
        narration = text[last_end:match.start()].strip()
        if narration:
            segments.append({"type": "narration", "text": narration})

        dialogue = match.group(2).strip()
        if dialogue:
            segments.append({"type": "dialogue", "text": dialogue})

        last_end = match.end()

    # Remaining narration after last dialogue
    remaining = text[last_end:].strip()
    if remaining:
        segments.append({"type": "narration", "text": remaining})

    # If no segments found, treat entire text as narration
    if not segments and text.strip():
        segments.append({"type": "narration", "text": text.strip()})

    return segments
