from src.core.pipeline import segment_chapter


def test_segment_narration_only():
    result = segment_chapter("The sun set over the mountains.")
    assert len(result) == 1
    assert result[0]["type"] == "narration"


def test_segment_dialogue():
    text = 'He looked up. "Hello there," he said. She nodded.'
    result = segment_chapter(text)
    assert any(s["type"] == "dialogue" for s in result)
    assert any(s["type"] == "narration" for s in result)


def test_segment_multiple_dialogues():
    text = '"First line," said Alice. "Second line," said Bob.'
    result = segment_chapter(text)
    dialogues = [s for s in result if s["type"] == "dialogue"]
    assert len(dialogues) == 2


def test_segment_empty():
    result = segment_chapter("")
    assert result == []


def test_segment_curly_quotes():
    text = '\u201cHello,\u201d she said. \u201cGoodbye.\u201d'
    result = segment_chapter(text)
    dialogues = [s for s in result if s["type"] == "dialogue"]
    assert len(dialogues) == 2
