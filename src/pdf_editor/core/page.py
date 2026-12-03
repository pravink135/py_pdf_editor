"""Page model."""

from dataclasses import dataclass, field

from pdf_editor.core.text import TextObject


@dataclass
class PDFPage:
    index: int
    width: float
    height: float
    rotation: int = 0
    text_objects: list[TextObject] = field(default_factory=list)
    is_ocr_page: bool = False
