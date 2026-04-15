import shutil
from pathlib import Path
from fastapi import APIRouter, BackgroundTasks, UploadFile, File, Form
from src.core.database import get_db
from src.core.config import BOOKS_DIR
from src.core.pipeline import process_book
from src.models.schemas import BookOut

router = APIRouter(prefix="/api/books", tags=["books"])


@router.get("/", response_model=list[BookOut])
async def list_books():
    db = await get_db()
    try:
        rows = await db.execute_fetchall(
            "SELECT id, title, author, format, total_chapters, parsing_status FROM books ORDER BY created_at DESC"
        )
        return [dict(r) for r in rows]
    finally:
        await db.close()


@router.post("/upload", response_model=BookOut)
async def upload_book(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    title: str = Form(...),
    author: str = Form(None),
):
    # Determine format
    filename = file.filename or "unknown"
    if filename.endswith(".epub"):
        fmt = "epub"
    elif filename.endswith(".pdf"):
        fmt = "pdf"
    else:
        from fastapi import HTTPException
        raise HTTPException(400, "Unsupported format. Use .epub or .pdf")

    # Save file
    dest = BOOKS_DIR / filename
    with open(dest, "wb") as f:
        shutil.copyfileobj(file.file, f)

    db = await get_db()
    try:
        cursor = await db.execute(
            "INSERT INTO books (title, author, filepath, format) VALUES (?, ?, ?, ?)",
            (title, author, str(dest), fmt),
        )
        await db.commit()
        book_id = cursor.lastrowid

        row = await db.execute_fetchall(
            "SELECT id, title, author, format, total_chapters, parsing_status FROM books WHERE id = ?",
            (book_id,),
        )

        background_tasks.add_task(process_book, book_id)
        return dict(row[0])
    finally:
        await db.close()


@router.get("/{book_id}", response_model=BookOut)
async def get_book(book_id: int):
    db = await get_db()
    try:
        rows = await db.execute_fetchall(
            "SELECT id, title, author, format, total_chapters, parsing_status FROM books WHERE id = ?",
            (book_id,),
        )
        if not rows:
            from fastapi import HTTPException
            raise HTTPException(404, "Book not found")
        return dict(rows[0])
    finally:
        await db.close()


@router.delete("/{book_id}")
async def delete_book(book_id: int):
    db = await get_db()
    try:
        rows = await db.execute_fetchall(
            "SELECT filepath FROM books WHERE id = ?", (book_id,)
        )
        if rows:
            filepath = Path(rows[0]["filepath"])
            if filepath.exists():
                filepath.unlink()
        await db.execute("DELETE FROM books WHERE id = ?", (book_id,))
        await db.commit()
        return {"status": "deleted"}
    finally:
        await db.close()


@router.post("/{book_id}/reparse")
async def reparse_book(book_id: int, background_tasks: BackgroundTasks):
    db = await get_db()
    try:
        await db.execute("DELETE FROM segments WHERE book_id = ?", (book_id,))
        await db.execute(
            "DELETE FROM characters WHERE book_id = ? AND is_narrator = FALSE",
            (book_id,),
        )
        await db.execute(
            "UPDATE books SET parsing_status = 'pending' WHERE id = ?", (book_id,)
        )
        await db.commit()
    finally:
        await db.close()

    background_tasks.add_task(process_book, book_id)
    return {"status": "reparsing"}
