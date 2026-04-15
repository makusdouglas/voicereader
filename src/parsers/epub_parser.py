import ebooklib
from ebooklib import epub
from bs4 import BeautifulSoup
from src.parsers.base import BookParser


class EpubParser(BookParser):
    def parse(self, filepath: str) -> list[dict]:
        book = epub.read_epub(filepath, options={"ignore_ncx": True})
        chapters = []

        for item in book.get_items_of_type(ebooklib.ITEM_DOCUMENT):
            content = item.get_content().decode("utf-8", errors="replace")
            soup = BeautifulSoup(content, "lxml")

            # Extract title from headings
            title_tag = soup.find(["h1", "h2", "h3"])
            title = title_tag.get_text(strip=True) if title_tag else None

            text = soup.get_text(separator="\n", strip=True)
            if text and len(text) > 50:  # Skip very short items (TOC, etc.)
                chapters.append({"title": title, "text": text})

        return chapters
