import uvicorn
from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from contextlib import asynccontextmanager

from src.core.config import HOST, PORT, TEMPLATES_DIR, STATIC_DIR
from src.core.database import init_db
from src.api.books import router as books_router
from src.api.characters import router as characters_router
from src.api.voices import router as voices_router
from src.api.playback import router as playback_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


app = FastAPI(title="VoiceReader", version="0.1.0", lifespan=lifespan)

# Mount static files
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

# Templates
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))

# API routes
app.include_router(books_router)
app.include_router(characters_router)
app.include_router(voices_router)
app.include_router(playback_router)


# Page routes
@app.get("/")
async def library_page(request: Request):
    return templates.TemplateResponse("library.html", {"request": request})


@app.get("/book/{book_id}/config")
async def config_page(request: Request, book_id: int):
    return templates.TemplateResponse("config.html", {"request": request, "book_id": book_id})


@app.get("/book/{book_id}/read")
async def reader_page(request: Request, book_id: int):
    return templates.TemplateResponse("reader.html", {"request": request, "book_id": book_id})


if __name__ == "__main__":
    uvicorn.run("run:app", host=HOST, port=PORT, reload=True)
