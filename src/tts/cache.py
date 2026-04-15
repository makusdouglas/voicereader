import hashlib
from pathlib import Path
from src.core.config import CACHE_DIR
from src.tts.edge_tts import EdgeTTSEngine

_engine = EdgeTTSEngine()


def get_cache_path(text: str, voice_id: str) -> Path:
    """Generate a deterministic cache path for a text+voice combo."""
    key = f"{voice_id}:{text}"
    h = hashlib.sha256(key.encode()).hexdigest()[:16]
    return CACHE_DIR / f"{h}.mp3"


async def synthesize_cached(text: str, voice_id: str) -> Path:
    """Synthesize with caching. Returns path to audio file."""
    path = get_cache_path(text, voice_id)
    if path.exists():
        return path
    return await _engine.synthesize(text, voice_id, path)


async def list_voices() -> list[dict]:
    return await _engine.list_voices()
