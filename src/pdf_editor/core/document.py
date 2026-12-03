"""Application document model, independent of PyMuPDF."""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from uuid import uuid4

from pdf_editor.core.page import PDFPage


@dataclass
class PDFDocument:
    path: Path | None
    pages: list[PDFPage]
    metadata: dict[str, Any] = field(default_factory=dict)
    dirty: bool = False
    document_id: str = field(default_factory=lambda: str(uuid4()))

    @property
    def page_count(self) -> int:
        return len(self.pages)
