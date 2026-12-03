"""Replaceable OCR interface reserved for a later release."""

from abc import ABC, abstractmethod
from dataclasses import dataclass

from pdf_editor.core.geometry import Rect


@dataclass(frozen=True)
class OCRWord:
    text: str
    bbox: Rect
    confidence: float


class OCREngine(ABC):
    @abstractmethod
    def recognize(self, image: bytes) -> list[OCRWord]:
        """Return recognized words; implementations are intentionally deferred."""
        raise NotImplementedError
