from abc import ABC, abstractmethod
from pathlib import Path


class TTSEngine(ABC):
    """Abstract TTS engine interface."""

    @abstractmethod
    async def synthesize(self, text: str, voice_id: str, output_path: Path) -> Path:
        """Synthesize text to an audio file. Returns path to the file."""
        ...

    @abstractmethod
    async def list_voices(self) -> list[dict]:
        """Return available voices as list of dicts with: id, name, language, gender."""
        ...
