from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from src.core.database import get_db
from src.tts.cache import synthesize_cached
from src.models.schemas import SegmentOut, ProgressUpdate

router = APIRouter(prefix="/api/books/{book_id}", tags=["playback"])


@router.get("/segments", response_model=list[SegmentOut])
async def get_segments(book_id: int, chapter: int = 0):
    """Get all segments for a chapter."""
    db = await get_db()
    try:
        rows = await db.execute_fetchall(
            """SELECT s.id, s.chapter_index, s.position, s.segment_type, s.text,
                      s.character_id, s.audio_cache_path
               FROM segments s
               WHERE s.book_id = ? AND s.chapter_index = ?
               ORDER BY s.position""",
            (book_id, chapter),
        )
        return [dict(r) for r in rows]
    finally:
        await db.close()


@router.get("/segments/{segment_id}/audio")
async def get_segment_audio(book_id: int, segment_id: int):
    """Synthesize and return audio for a segment."""
    db = await get_db()
    try:
        rows = await db.execute_fetchall(
            """SELECT s.text, s.character_id, c.voice_id
               FROM segments s
               LEFT JOIN characters c ON s.character_id = c.id
               WHERE s.id = ? AND s.book_id = ?""",
            (segment_id, book_id),
        )
        if not rows:
            raise HTTPException(404, "Segment not found")

        seg = rows[0]
        voice_id = seg["voice_id"] or "en-US-AriaNeural"  # Default voice

        path = await synthesize_cached(seg["text"], voice_id)

        # Cache the path in DB
        await db.execute(
            "UPDATE segments SET audio_cache_path = ? WHERE id = ?",
            (str(path), segment_id),
        )
        await db.commit()

        return FileResponse(str(path), media_type="audio/mpeg")
    finally:
        await db.close()


@router.get("/progress")
async def get_progress(book_id: int):
    db = await get_db()
    try:
        rows = await db.execute_fetchall(
            "SELECT chapter_index, segment_position FROM reading_progress WHERE book_id = ?",
            (book_id,),
        )
        if rows:
            return dict(rows[0])
        return {"chapter_index": 0, "segment_position": 0}
    finally:
        await db.close()


@router.put("/progress")
async def update_progress(book_id: int, progress: ProgressUpdate):
    db = await get_db()
    try:
        await db.execute(
            """INSERT INTO reading_progress (book_id, chapter_index, segment_position)
               VALUES (?, ?, ?)
               ON CONFLICT(book_id) DO UPDATE SET
                   chapter_index = excluded.chapter_index,
                   segment_position = excluded.segment_position,
                   updated_at = CURRENT_TIMESTAMP""",
            (book_id, progress.chapter_index, progress.segment_position),
        )
        await db.commit()
        return {"status": "saved"}
    finally:
        await db.close()
