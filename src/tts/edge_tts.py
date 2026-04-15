import edge_tts
from pathlib import Path
from src.tts.engine import TTSEngine


class EdgeTTSEngine(TTSEngine):
    async def synthesize(self, text: str, voice_id: str, output_path: Path) -> Path:
        communicate = edge_tts.Communicate(text, voice_id)
        await communicate.save(str(output_path))
        return output_path

    async def list_voices(self) -> list[dict]:
        voices_raw = await edge_tts.list_voices()
        voices = []
        for v in voices_raw:
            voices.append({
                "id": v["ShortName"],
                "name": v["FriendlyName"],
                "language": v["Locale"],
                "gender": v["Gender"],
            })
        return voices
