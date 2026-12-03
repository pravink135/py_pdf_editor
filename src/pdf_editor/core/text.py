"""Native text object model."""

from dataclasses import dataclass
from pathlib import Path

from pdf_editor.core.geometry import Rect


@dataclass
class TextObject:
    id: str
    text: str
    bbox: Rect
    font_name: str
    font_file: Path | None
    font_size: float
    color: tuple[int, int, int]
    opacity: float
    rotation: float
    flags: int
    page_index: int
    block_id: str | None = None
    line_id: str | None = None
    source: str = "native"
    origin: tuple[float, float] | None = None
    baseline: float | None = None
    ascender: float | None = None
    descender: float | None = None

    @property
    def is_bold(self) -> bool:
        return bool(self.flags & 16)

    @property
    def is_italic(self) -> bool:
        return bool(self.flags & 2)
