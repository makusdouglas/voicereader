"""TTS tests — require internet connection."""
import pytest
import asyncio
from pathlib import Path


@pytest.mark.asyncio
async def test_list_voices():
    from src.tts.edge_tts import EdgeTTSEngine
    engine = EdgeTTSEngine()
    voices = await engine.list_voices()
    assert len(voices) > 0
    assert "id" in voices[0]
    assert "name" in voices[0]


@pytest.mark.asyncio
async def test_synthesize():
    from src.tts.edge_tts import EdgeTTSEngine
    engine = EdgeTTSEngine()
    out = Path("/tmp/test_tts_output.mp3")
    result = await engine.synthesize("Hello world", "en-US-AriaNeural", out)
    assert result.exists()
    assert result.stat().st_size > 0
    out.unlink(missing_ok=True)
