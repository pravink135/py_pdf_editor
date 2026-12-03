"""PyMuPDF backend: extraction, rendering, replacement, and atomic persistence."""

from __future__ import annotations

import logging
import os
from pathlib import Path
import tempfile
from typing import Any

import pymupdf as fitz

from pdf_editor.core.document import PDFDocument
from pdf_editor.core.errors import (
    EncryptedPDFError, PDFOpenError, PDFSaveError, PDFValidationError,
)
from pdf_editor.core.geometry import Rect
from pdf_editor.core.page import PDFPage
from pdf_editor.core.text import TextObject

logger = logging.getLogger(__name__)


class PyMuPDFBackend:
    """Owns the live PyMuPDF document; callers consume application model values."""

    def __init__(self) -> None:
        self._pdf: fitz.Document | None = None
        self.model: PDFDocument | None = None
        self._objects: dict[str, tuple[int, TextObject]] = {}
        self._source_path: Path | None = None

    @property
    def is_open(self) -> bool:
        return self._pdf is not None

    def open(self, path: str | Path) -> PDFDocument:
        source = Path(path).expanduser().resolve()
        if not source.is_file() or source.suffix.lower() != ".pdf":
            raise PDFOpenError("Choose an existing PDF file.")
        try:
            pdf = fitz.open(source)
            if pdf.is_encrypted:
                pdf.close()
                raise EncryptedPDFError("This PDF is password-protected and cannot be opened.")
            if not pdf.is_pdf or pdf.page_count < 1:
                pdf.close()
                raise PDFOpenError("The selected file is not a readable PDF.")
            self.close()
            self._pdf = pdf
            self._source_path = source
            self.model = self._extract_model(pdf, source)
            logger.info("Opened PDF %s (%d pages)", source.name, pdf.page_count)
            return self.model
        except (PDFOpenError, EncryptedPDFError):
            raise
        except Exception as exc:
            logger.exception("Could not open PDF %s", source)
            raise PDFOpenError("The PDF could not be opened.") from exc

    def close(self) -> None:
        if self._pdf is not None:
            self._pdf.close()
        self._pdf = None
        self.model = None
        self._source_path = None
        self._objects.clear()

    def _extract_model(self, pdf: fitz.Document, path: Path) -> PDFDocument:
        pages: list[PDFPage] = []
        self._objects.clear()
        for page_index, page in enumerate(pdf):
            model_page = PDFPage(
                index=page_index,
                width=float(page.rect.width),
                height=float(page.rect.height),
                rotation=int(page.rotation),
            )
            blocks = page.get_text("dict").get("blocks", [])
            for block_index, block in enumerate(blocks):
                if block.get("type") != 0:
                    continue
                for line_index, line in enumerate(block.get("lines", [])):
                    for span_index, span in enumerate(line.get("spans", [])):
                        text = span.get("text", "")
                        if not text.strip():
                            continue
                        x0, y0, x1, y1 = span["bbox"]
                        color = int(span.get("color", 0))
                        obj = TextObject(
                            id=f"p{page_index}-b{block_index}-l{line_index}-s{span_index}",
                            text=text,
                            bbox=Rect(float(x0), float(y0), float(x1), float(y1)),
                            font_name=str(span.get("font", "helv")),
                            font_file=None,
                            font_size=float(span.get("size", 11.0)),
                            color=((color >> 16) & 255, (color >> 8) & 255, color & 255),
                            opacity=1.0,
                            rotation=0.0,
                            flags=int(span.get("flags", 0)),
                            page_index=page_index,
                            block_id=str(block_index),
                            line_id=f"{block_index}-{line_index}",
                            origin=tuple(span.get("origin", (x0, y1))),
                            ascender=span.get("ascender"),
                            descender=span.get("descender"),
                        )
                        model_page.text_objects.append(obj)
                        self._objects[obj.id] = (page_index, obj)
            pages.append(model_page)
        return PDFDocument(path=path, pages=pages, metadata=dict(pdf.metadata or {}))

    def render(self, page_index: int, dpi: int = 120) -> tuple[bytes, int, int]:
        pdf = self._require_open()
        if not 0 <= page_index < pdf.page_count:
            raise IndexError("Page index is out of range.")
        pix = pdf[page_index].get_pixmap(matrix=fitz.Matrix(dpi / 72, dpi / 72), alpha=False)
        return pix.samples, pix.width, pix.height

    def render_png(self, page_index: int, dpi: int = 120) -> bytes:
        pdf = self._require_open()
        pix = pdf[page_index].get_pixmap(matrix=fitz.Matrix(dpi / 72, dpi / 72), alpha=False)
        return pix.tobytes("png")

    def search(self, query: str) -> list[tuple[int, Rect]]:
        pdf = self._require_open()
        results: list[tuple[int, Rect]] = []
        for index, page in enumerate(pdf):
            for rect in page.search_for(query):
                results.append((index, Rect(rect.x0, rect.y0, rect.x1, rect.y1)))
        return results

    def replace_text(self, page_index: int, object_id: str, replacement: str) -> str:
        """Replace one extracted span. Original embedded font may not support new glyphs."""
        pdf = self._require_open()
        try:
            _, obj = self._objects[object_id]
            page = pdf[page_index]
            rect = fitz.Rect(obj.bbox.x0, obj.bbox.y0, obj.bbox.x1, obj.bbox.y1)
            # Use a small safety margin to remove antialiased edge fragments, bounded by page.
            bounds = page.rect
            rect = fitz.Rect(
                max(bounds.x0, rect.x0 - 0.4), max(bounds.y0, rect.y0 - 0.3),
                min(bounds.x1, rect.x1 + 0.4), min(bounds.y1, rect.y1 + 0.3),
            )
            page.add_redact_annot(rect, fill=(1, 1, 1), cross_out=False)
            page.apply_redactions(images=0, graphics=0, text=0)
            fontname = self._font_alias(obj.font_name)
            original_alias = fontname
            origin = obj.origin or (obj.bbox.x0, obj.bbox.y1)
            baseline = float(origin[1])
            fitbox = fitz.Rect(rect.x0, max(0, baseline - obj.font_size * 1.25), rect.x1, min(bounds.y1, baseline + obj.font_size * 1.5))
            fit_size = self._fit_font_size(page, replacement, fontname, obj.font_size, fitbox)
            if replacement:
                rc = page.insert_text(
                    fitz.Point(obj.bbox.x0, baseline),
                    replacement,
                    fontname=fontname,
                    fontsize=fit_size,
                    color=tuple(channel / 255 for channel in obj.color),
                    overlay=True,
                )
                if rc < 0:
                    raise ValueError("Text insertion failed")
            obj.text = replacement
            obj.font_size = fit_size
            self.model.dirty = True  # type: ignore[union-attr]
            recognized_base14 = any(
                marker in obj.font_name.lower()
                for marker in ("helvetica", "times", "courier", "symbol", "zapf")
            )
            return "" if recognized_base14 else f"Font fallback used: {fontname}; original font could not be confirmed."
        except Exception as exc:
            logger.exception("Text replacement failed for %s", object_id)
            raise PDFSaveError("The text could not be replaced safely.") from exc

    @staticmethod
    def _font_alias(font_name: str) -> str:
        name = font_name.lower().replace(" ", "").split("+")[-1]
        bold = any(token in name for token in ("bold", "black", "heavy"))
        italic = any(token in name for token in ("italic", "oblique"))
        if "courier" in name or "mono" in name:
            return "cobi" if bold and italic else "cobo" if bold else "coit" if italic else "cour"
        if "times" in name or "serif" in name:
            return "tibi" if bold and italic else "tibo" if bold else "tiit" if italic else "tiro"
        if "symbol" in name:
            return "symb"
        if "zapf" in name:
            return "zapfd"
        return "hebi" if bold and italic else "hebo" if bold else "heit" if italic else "helv"

    @staticmethod
    def _fit_font_size(page: fitz.Page, text: str, fontname: str, size: float, rect: fitz.Rect) -> float:
        """Reduce size by at most 20%; never silently use a large shrink."""
        if not text:
            return size
        candidate = size
        minimum = size * 0.8
        while candidate > minimum:
            if fitz.get_text_length(text, fontname=fontname, fontsize=candidate) <= rect.width:
                return candidate
            candidate -= 0.25
        return max(minimum, candidate)

    def save_atomic(self, destination: str | Path | None = None) -> Path:
        pdf = self._require_open()
        target = Path(destination or self._source_path or "").expanduser().resolve()
        if not str(target) or target.suffix.lower() != ".pdf":
            raise PDFSaveError("Choose a destination ending in .pdf.")
        if target.exists() and not target.is_file():
            raise PDFSaveError("The destination is not a file.")
        target.parent.mkdir(parents=True, exist_ok=True)
        temp_path: Path | None = None
        source = self._source_path
        was_open = self._pdf is not None
        try:
            fd, temp_name = tempfile.mkstemp(prefix=f".{target.stem}-", suffix=".pdf", dir=target.parent)
            os.close(fd)
            temp_path = Path(temp_name)
            pdf.save(temp_path, garbage=4, deflate=True)
            with fitz.open(temp_path) as check:
                if not check.is_pdf or check.is_encrypted or check.page_count != pdf.page_count:
                    raise PDFValidationError("Saved PDF validation failed.")
                for page in check:
                    _ = page.rect
            # Windows will not replace a path while this process still holds its source handle.
            pdf.close()
            self._pdf = None
            os.replace(temp_path, target)
            self._source_path = target
            self._pdf = fitz.open(target)
            self.model = self._extract_model(self._pdf, target)
            logger.info("Saved and validated PDF %s", target.name)
            return target
        except PDFSaveError:
            if was_open and self._pdf is None:
                self._reopen_after_failed_save(source)
            raise
        except Exception as exc:
            logger.exception("Atomic PDF save failed for %s", target)
            if was_open and self._pdf is None:
                self._reopen_after_failed_save(source)
            raise PDFSaveError("The PDF could not be saved and validated.") from exc
        finally:
            if temp_path and temp_path.exists():
                temp_path.unlink(missing_ok=True)

    def _reopen_after_failed_save(self, source: Path | None) -> None:
        if source and source.exists():
            try:
                self._pdf = fitz.open(source)
                self._source_path = source
                self.model = self._extract_model(self._pdf, source)
            except Exception:
                logger.exception("Could not reopen source PDF after failed save")

    def _require_open(self) -> fitz.Document:
        if self._pdf is None:
            raise PDFOpenError("Open a PDF first.")
        return self._pdf
