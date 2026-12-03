"""Scrollable page canvas with native text hit-testing and selection overlay."""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QImage, QPainter, QPen, QPixmap
from PySide6.QtWidgets import QWidget

from pdf_editor.core.geometry import Point, Rect
from pdf_editor.core.page import PDFPage


class DocumentView(QWidget):
    page_clicked = Signal(int)
    text_selected = Signal(object)
    text_activated = Signal(object)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self._page: PDFPage | None = None
        self._pixmap = QPixmap()
        self._selected_id: str | None = None
        self._scale = 1.0
        self._dpi = 120
        self._drag_origin: QPointF | None = None
        self.setMinimumSize(320, 420)

    def set_page(self, page: PDFPage | None, png: bytes | None, zoom: float, dpi: int = 120) -> None:
        self._page = page
        self._scale = zoom
        self._dpi = dpi
        self._selected_id = None
        if png:
            image = QImage.fromData(png, "PNG")
            self._pixmap = QPixmap.fromImage(image)
        else:
            self._pixmap = QPixmap()
        if page:
            self.setFixedSize(max(1, round(page.width * zoom)), max(1, round(page.height * zoom)))
        self.update()

    def set_selected(self, obj: object | None) -> None:
        self._selected_id = getattr(obj, "id", None)
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor("#e6e9ee"))
        if self._pixmap.isNull():
            return
        target = QRectF(0, 0, self.width(), self.height())
        painter.fillRect(target, Qt.GlobalColor.white)
        painter.drawPixmap(target, self._pixmap, QRectF(self._pixmap.rect()))
        if self._page and self._selected_id:
            obj = next((item for item in self._page.text_objects if item.id == self._selected_id), None)
            if obj:
                ratio_x = self.width() / max(1, self._page.width)
                ratio_y = self.height() / max(1, self._page.height)
                rect = QRectF(
                    obj.bbox.x0 * ratio_x, obj.bbox.y0 * ratio_y,
                    obj.bbox.width * ratio_x, obj.bbox.height * ratio_y,
                )
                painter.setPen(QPen(QColor("#2563eb"), 2))
                painter.setBrush(QColor(37, 99, 235, 35))
                painter.drawRect(rect)

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_origin = event.position()
            obj = self._hit_test(event.position())
            self._selected_id = getattr(obj, "id", None)
            self.text_selected.emit(obj)
            self.update()

    def mouseDoubleClickEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            obj = self._hit_test(event.position())
            if obj:
                self.text_activated.emit(obj)

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        if self._drag_origin is not None and event.button() == Qt.MouseButton.LeftButton:
            start = self._to_page(self._drag_origin)
            end = self._to_page(event.position())
            if abs(start.x - end.x) > 4 or abs(start.y - end.y) > 4:
                region = Rect(min(start.x, end.x), min(start.y, end.y), max(start.x, end.x), max(start.y, end.y))
                if self._page:
                    hits = [obj for obj in self._page.text_objects if obj.bbox.intersects(region)]
                    if hits:
                        obj = min(hits, key=lambda item: item.bbox.area)
                        self._selected_id = obj.id
                        self.text_selected.emit(obj)
                        self.update()
            self._drag_origin = None

    def _to_page(self, position: QPointF) -> Point:
        if not self._page:
            return Point(0, 0)
        return Point(
            position.x() * self._page.width / max(1, self.width()),
            position.y() * self._page.height / max(1, self.height()),
        )

    def _hit_test(self, position: QPointF):
        if not self._page:
            return None
        point = self._to_page(position)
        hits = [obj for obj in self._page.text_objects if obj.bbox.contains(point)]
        return min(hits, key=lambda item: item.bbox.area) if hits else None
