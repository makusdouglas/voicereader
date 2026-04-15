from pydantic import BaseModel


class BookCreate(BaseModel):
    title: str
    author: str | None = None
    filepath: str
    format: str


class BookOut(BaseModel):
    id: int
    title: str
    author: str | None
    format: str
    total_chapters: int
    parsing_status: str


class CharacterOut(BaseModel):
    id: int
    book_id: int
    name: str
    voice_id: str | None
    is_narrator: bool
    color: str | None


class CharacterUpdate(BaseModel):
    voice_id: str | None = None
    color: str | None = None
    name: str | None = None


class SegmentOut(BaseModel):
    id: int
    chapter_index: int
    position: int
    segment_type: str
    text: str
    character_id: int | None
    audio_cache_path: str | None


class VoiceOut(BaseModel):
    id: str
    name: str
    language: str
    gender: str | None


class ProgressUpdate(BaseModel):
    chapter_index: int
    segment_position: int
