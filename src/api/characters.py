from fastapi import APIRouter, HTTPException
from src.core.database import get_db
from src.models.schemas import CharacterOut, CharacterUpdate

router = APIRouter(prefix="/api/books/{book_id}/characters", tags=["characters"])


@router.get("/", response_model=list[CharacterOut])
async def list_characters(book_id: int):
    db = await get_db()
    try:
        rows = await db.execute_fetchall(
            "SELECT id, book_id, name, voice_id, is_narrator, color FROM characters WHERE book_id = ? ORDER BY is_narrator DESC, name",
            (book_id,),
        )
        return [dict(r) for r in rows]
    finally:
        await db.close()


@router.post("/", response_model=CharacterOut)
async def create_character(book_id: int, name: str, color: str = "#4A90D9"):
    db = await get_db()
    try:
        cursor = await db.execute(
            "INSERT INTO characters (book_id, name, color) VALUES (?, ?, ?)",
            (book_id, name, color),
        )
        await db.commit()
        char_id = cursor.lastrowid
        rows = await db.execute_fetchall(
            "SELECT id, book_id, name, voice_id, is_narrator, color FROM characters WHERE id = ?",
            (char_id,),
        )
        return dict(rows[0])
    finally:
        await db.close()


@router.patch("/{character_id}", response_model=CharacterOut)
async def update_character(book_id: int, character_id: int, update: CharacterUpdate):
    db = await get_db()
    try:
        fields = []
        values = []
        for field, value in update.model_dump(exclude_none=True).items():
            fields.append(f"{field} = ?")
            values.append(value)

        if not fields:
            raise HTTPException(400, "No fields to update")

        values.append(character_id)
        await db.execute(
            f"UPDATE characters SET {', '.join(fields)} WHERE id = ?", values
        )
        await db.commit()

        rows = await db.execute_fetchall(
            "SELECT id, book_id, name, voice_id, is_narrator, color FROM characters WHERE id = ?",
            (character_id,),
        )
        if not rows:
            raise HTTPException(404, "Character not found")
        return dict(rows[0])
    finally:
        await db.close()


@router.delete("/{character_id}")
async def delete_character(book_id: int, character_id: int):
    db = await get_db()
    try:
        rows = await db.execute_fetchall(
            "SELECT is_narrator FROM characters WHERE id = ?", (character_id,)
        )
        if rows and rows[0]["is_narrator"]:
            raise HTTPException(400, "Cannot delete narrator")

        await db.execute(
            "UPDATE segments SET character_id = NULL WHERE character_id = ?",
            (character_id,),
        )
        await db.execute("DELETE FROM characters WHERE id = ?", (character_id,))
        await db.commit()
        return {"status": "deleted"}
    finally:
        await db.close()


@router.post("/assign-segment")
async def assign_segment_to_character(segment_id: int, character_id: int):
    """Assign a dialogue segment to a character."""
    db = await get_db()
    try:
        await db.execute(
            "UPDATE segments SET character_id = ? WHERE id = ?",
            (character_id, segment_id),
        )
        await db.commit()
        return {"status": "assigned"}
    finally:
        await db.close()
