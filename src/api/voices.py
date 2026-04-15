from fastapi import APIRouter
from src.core.database import get_db
from src.tts.cache import list_voices as tts_list_voices, synthesize_cached
from src.models.schemas import VoiceOut

router = APIRouter(prefix="/api/voices", tags=["voices"])


@router.get("/", response_model=list[VoiceOut])
async def list_voices(language: str | None = None, gender: str | None = None):
    """List available TTS voices, optionally filtered."""
    db = await get_db()
    try:
        rows = await db.execute_fetchall("SELECT id, name, language, gender FROM voices")
        if rows:
            voices = [dict(r) for r in rows]
        else:
            # Fetch from edge-tts and cache in DB
            voices = await tts_list_voices()
            for v in voices:
                await db.execute(
                    "INSERT OR IGNORE INTO voices (id, name, language, gender) VALUES (?, ?, ?, ?)",
                    (v["id"], v["name"], v["language"], v["gender"]),
                )
            await db.commit()

        if language:
            voices = [v for v in voices if v["language"].startswith(language)]
        if gender:
            voices = [v for v in voices if v["gender"] and v["gender"].lower() == gender.lower()]

        return voices
    finally:
        await db.close()


@router.get("/preview/{voice_id:path}")
async def preview_voice(voice_id: str, text: str = "Hello, I am a character in your book."):
    """Generate a preview audio for a voice."""
    from fastapi.responses import FileResponse
    path = await synthesize_cached(text, voice_id)
    return FileResponse(str(path), media_type="audio/mpeg")
