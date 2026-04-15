from abc import ABC, abstractmethod


class BookParser(ABC):
    """Abstract base for book format parsers."""

    @abstractmethod
    def parse(self, filepath: str) -> list[dict]:
        """Parse a book file and return a list of chapters.

        Returns:
            List of dicts with keys: title (str|None), text (str)
        """
        ...
