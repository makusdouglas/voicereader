import fitz  # PyMuPDF
from src.parsers.base import BookParser


class PdfParser(BookParser):
    def parse(self, filepath: str) -> list[dict]:
        doc = fitz.open(filepath)
        chapters = []
        current_text = []
        current_title = None

        for page in doc:
            blocks = page.get_text("dict")["blocks"]
            for block in blocks:
                if "lines" not in block:
                    continue
                for line in block["lines"]:
                    text = "".join(span["text"] for span in line["spans"]).strip()
                    if not text:
                        continue

                    # Heuristic: large font = chapter title
                    max_size = max(span["size"] for span in line["spans"])
                    if max_size > 16 and len(text) < 100:
                        # Save previous chapter
                        if current_text:
                            chapters.append({
                                "title": current_title,
                                "text": "\n".join(current_text),
                            })
                        current_title = text
                        current_text = []
                    else:
                        current_text.append(text)

        # Last chapter
        if current_text:
            chapters.append({
                "title": current_title,
                "text": "\n".join(current_text),
            })

        doc.close()

        # If no chapters detected, treat entire doc as one chapter
        if not chapters:
            doc = fitz.open(filepath)
            full_text = ""
            for page in doc:
                full_text += page.get_text() + "\n"
            doc.close()
            if full_text.strip():
                chapters.append({"title": None, "text": full_text.strip()})

        return chapters
