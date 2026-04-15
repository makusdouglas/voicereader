"""Parser tests — require sample files to run."""
import pytest
from pathlib import Path


@pytest.mark.skipif(
    not Path("tests/fixtures/sample.epub").exists(),
    reason="No sample EPUB file",
)
def test_epub_parser():
    from src.parsers.epub_parser import EpubParser
    parser = EpubParser()
    chapters = parser.parse("tests/fixtures/sample.epub")
    assert len(chapters) > 0
    assert "text" in chapters[0]


@pytest.mark.skipif(
    not Path("tests/fixtures/sample.pdf").exists(),
    reason="No sample PDF file",
)
def test_pdf_parser():
    from src.parsers.pdf_parser import PdfParser
    parser = PdfParser()
    chapters = parser.parse("tests/fixtures/sample.pdf")
    assert len(chapters) > 0
    assert "text" in chapters[0]
