"""Main PySide6 window."""

from __future__ import annotations

import logging
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QKeySequence
from PySide6.QtWidgets import (
    QDialog, QDialogButtonBox, QFileDialog, QFormLayout, QLabel, QLineEdit,
    QListWidget, QListWidgetItem, QMainWindow, QMessageBox, QScrollArea,
    QSplitter, QToolBar, QVBoxLayout, QWidget,
)

from pdf_editor.config import AppConfig
from pdf_editor.core.text import TextObject
from pdf_editor.pdf.backend import PyMuPDFBackend
from pdf_editor.services.document_service import DocumentService
from pdf_editor.ui.document_view import DocumentView

logger = logging.getLogger(__name__)


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Local PDF Editor")
        self.resize(1280, 820)
        self.config = AppConfig()
        self.service = DocumentService(PyMuPDFBackend())
        self._page_index = 0
        self._zoom = 1.0
        self._selected: TextObject | None = None
        self._build_ui()
        self._build_actions()
        self._update_enabled()

    def _build_ui(self) -> None:
        toolbar = QToolBar("Main")
        toolbar.setMovable(False)
        self.addToolBar(toolbar)
        self._toolbar = toolbar

        splitter = QSplitter(Qt.Orientation.Horizontal)
        self.setCentralWidget(splitter)

        self.thumbnails = QListWidget()
        self.thumbnails.setMaximumWidth(185)
        self.thumbnails.currentRowChanged.connect(self._set_page)
        splitter.addWidget(self.thumbnails)

        scroll = QScrollArea()
        scroll.setWidgetResizable(False)
        self.canvas = DocumentView()
        self.canvas.text_selected.connect(self._select_text)
        self.canvas.text_activated.connect(self._edit_text)
        scroll.setWidget(self.canvas)
        self._scroll = scroll
        splitter.addWidget(scroll)

        side = QWidget()
        side.setMinimumWidth(230)
        side.setMaximumWidth(320)
        form = QFormLayout(side)
        self.file_label = QLabel("No document")
        self.page_label = QLabel("—")
        self.font_label = QLabel("—")
        self.size_label = QLabel("—")
        self.color_label = QLabel("—")
        self.text_value = QLineEdit()
        self.text_value.setReadOnly(True)
        self.edit_button = self._button("Edit selected text", self._edit_selected)
        form.addRow("Document", self.file_label)
        form.addRow("Page", self.page_label)
        form.addRow("Font", self.font_label)
        form.addRow("Size", self.size_label)
        form.addRow("Color", self.color_label)
        form.addRow("Text", self.text_value)
        form.addRow(self.edit_button)
        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText("Search document…")
        self.search_box.returnPressed.connect(self._search)
        self.search_results = QListWidget()
        self.search_results.itemActivated.connect(self._open_search_result)
        form.addRow("Search", self.search_box)
        form.addRow(self.search_results)
        splitter.addWidget(side)
        splitter.setStretchFactor(1, 1)

    @staticmethod
    def _button(label: str, callback) -> object:
        from PySide6.QtWidgets import QPushButton
        button = QPushButton(label)
        button.clicked.connect(callback)
        return button

    def _build_actions(self) -> None:
        file_menu = self.menuBar().addMenu("&File")
        edit_menu = self.menuBar().addMenu("&Edit")
        view_menu = self.menuBar().addMenu("&View")

        self._action(file_menu, "Open…", self._open, QKeySequence.StandardKey.Open)
        self._action(file_menu, "Save", self._save, QKeySequence.StandardKey.Save)
        self._action(file_menu, "Save As…", self._save_as, QKeySequence("Ctrl+Shift+S"))
        file_menu.addSeparator()
        self._action(file_menu, "Close", self._close_document, QKeySequence("Ctrl+W"))
        self._action(edit_menu, "Undo", self._undo, QKeySequence.StandardKey.Undo)
        self._action(edit_menu, "Redo", self._redo, QKeySequence.StandardKey.Redo)
        self._action(edit_menu, "Edit selected text", self._edit_selected, QKeySequence("F2"))
        self._action(edit_menu, "Find", self.search_box.setFocus, QKeySequence.StandardKey.Find)
        self._action(view_menu, "Zoom in", lambda: self._change_zoom(1.2), QKeySequence("Ctrl+="))
        self._action(view_menu, "Zoom out", lambda: self._change_zoom(1 / 1.2), QKeySequence("Ctrl+-"))
        self._action(view_menu, "Fit page", lambda: self._change_zoom(1.0), QKeySequence("Ctrl+0"))
        for action in file_menu.actions() + edit_menu.actions() + view_menu.actions():
            if action.isSeparator():
                continue
            self._toolbar.addAction(action)
        self._undo_action = edit_menu.actions()[0]
        self._redo_action = edit_menu.actions()[1]
        self._save_action = file_menu.actions()[1]

    def _action(self, menu, name, callback, shortcut=None) -> QAction:
        action = QAction(name, self)
        if shortcut:
            action.setShortcut(shortcut)
        action.triggered.connect(callback)
        menu.addAction(action)
        return action

    def _open(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Open PDF", "", "PDF files (*.pdf)")
        if path:
            self._load(path)

    def _load(self, path: str) -> None:
        try:
            model = self.service.backend.open(path)
            self._page_index = 0
            self.thumbnails.clear()
            for page in model.pages:
                item = QListWidgetItem(f"Page {page.index + 1}\n{len(page.text_objects)} text spans")
                self.thumbnails.addItem(item)
            self.thumbnails.setCurrentRow(0)
            self.file_label.setText(Path(path).name)
            self.setWindowTitle(f"{Path(path).name} — Local PDF Editor")
            self._show_page()
            self.statusBar().showMessage(f"Opened {model.page_count} page(s)", 4000)
        except Exception as exc:
            logger.exception("Open failed")
            QMessageBox.warning(self, "Could not open PDF", str(exc))
        self._update_enabled()

    def _set_page(self, index: int) -> None:
        model = self.service.backend.model
        if model and 0 <= index < model.page_count:
            self._page_index = index
            self._selected = None
            self._show_page()

    def _show_page(self) -> None:
        model = self.service.backend.model
        if not model:
            return
        try:
            page = model.pages[self._page_index]
            png = self.service.backend.render_png(self._page_index, round(self.config.render_dpi * self._zoom))
            self.canvas.set_page(page, png, self._zoom, self.config.render_dpi)
            self.page_label.setText(f"{self._page_index + 1} / {model.page_count}")
        except Exception:
            logger.exception("Page rendering failed")
            QMessageBox.warning(self, "Render failed", "This page could not be rendered.")

    def _select_text(self, obj: TextObject | None) -> None:
        self._selected = obj
        self.canvas.set_selected(obj)
        if obj:
            self.text_value.setText(obj.text)
            self.font_label.setText(obj.font_name)
            self.size_label.setText(f"{obj.font_size:.1f} pt")
            self.color_label.setText("#%02X%02X%02X" % obj.color)
        else:
            self.text_value.clear()
            self.font_label.setText("—")
            self.size_label.setText("—")
            self.color_label.setText("—")

    def _edit_selected(self) -> None:
        if self._selected:
            self._edit_text(self._selected)

    def _edit_text(self, obj: TextObject) -> None:
        dialog = QDialog(self)
        dialog.setWindowTitle("Edit PDF text")
        layout = QVBoxLayout(dialog)
        field = QLineEdit(obj.text, dialog)
        layout.addWidget(QLabel(f"Font: {obj.font_name} · {obj.font_size:.1f} pt"))
        layout.addWidget(field)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        if dialog.exec() == QDialog.DialogCode.Accepted and field.text() != obj.text:
            try:
                warning = self.service.replace(self._page_index, obj.id, field.text())
                self._selected = obj
                self._show_page()
                self._select_text(obj)
                self._update_enabled()
                if warning:
                    self.statusBar().showMessage(warning, 10000)
                else:
                    self.statusBar().showMessage("Text updated", 3000)
            except Exception as exc:
                logger.exception("Edit failed")
                QMessageBox.warning(self, "Edit failed", str(exc))

    def _save(self) -> None:
        model = self.service.backend.model
        if not model:
            return
        target = model.path
        if target is None:
            self._save_as()
            return
        self._save_to(target)

    def _save_as(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "Save PDF As", "", "PDF files (*.pdf)")
        if path:
            if not path.lower().endswith(".pdf"):
                path += ".pdf"
            self._save_to(Path(path))

    def _save_to(self, path: Path) -> None:
        try:
            result = self.service.backend.save_atomic(path)
            self.service.saved()
            self._selected = None
            self._select_text(None)
            self._show_page()
            self.setWindowTitle(f"{result.name} — Local PDF Editor")
            self.statusBar().showMessage("PDF saved and validated", 5000)
        except Exception as exc:
            logger.exception("Save failed")
            QMessageBox.warning(self, "Save failed", str(exc))
        self._update_enabled()

    def _undo(self) -> None:
        try:
            if self.service.undo():
                self._show_page()
                self._select_text(self._selected)
        except Exception as exc:
            logger.exception("Undo failed")
            QMessageBox.warning(self, "Undo failed", str(exc))
        self._update_enabled()

    def _redo(self) -> None:
        try:
            if self.service.redo():
                self._show_page()
                self._select_text(self._selected)
        except Exception as exc:
            logger.exception("Redo failed")
            QMessageBox.warning(self, "Redo failed", str(exc))
        self._update_enabled()

    def _search(self) -> None:
        self.search_results.clear()
        query = self.search_box.text().strip()
        if not query or not self.service.backend.is_open:
            return
        try:
            results = self.service.backend.search(query)
            for page_index, rect in results:
                item = QListWidgetItem(f"Page {page_index + 1}: {query} ({rect.x0:.0f}, {rect.y0:.0f})")
                item.setData(Qt.ItemDataRole.UserRole, (page_index, rect))
                self.search_results.addItem(item)
            self.statusBar().showMessage(f"{len(results)} result(s)", 3000)
        except Exception:
            logger.exception("Search failed")
            QMessageBox.warning(self, "Search failed", "The document could not be searched.")

    def _open_search_result(self, item: QListWidgetItem) -> None:
        data = item.data(Qt.ItemDataRole.UserRole)
        if not data:
            return
        self.thumbnails.setCurrentRow(data[0])
        page = self.service.backend.model.pages[data[0]]
        rect = data[1]
        candidate = [obj for obj in page.text_objects if obj.bbox.intersects(rect)]
        self._select_text(min(candidate, key=lambda obj: obj.bbox.area) if candidate else None)

    def _change_zoom(self, multiplier: float) -> None:
        self._zoom = max(0.35, min(3.0, self._zoom * multiplier))
        self._show_page()

    def _close_document(self) -> None:
        self.service.backend.close()
        self.thumbnails.clear()
        self.search_results.clear()
        self.file_label.setText("No document")
        self.page_label.setText("—")
        self._selected = None
        self.canvas.set_page(None, None, 1.0)
        self._select_text(None)
        self.setWindowTitle("Local PDF Editor")
        self._update_enabled()

    def _update_enabled(self) -> None:
        opened = self.service.backend.is_open
        dirty = bool(self.service.backend.model and self.service.backend.model.dirty)
        self._undo_action.setEnabled(self.service.history.can_undo)
        self._redo_action.setEnabled(self.service.history.can_redo)
        self._save_action.setEnabled(opened and dirty)
        self.edit_button.setEnabled(self._selected is not None)

    def closeEvent(self, event) -> None:  # noqa: N802
        model = self.service.backend.model
        if model and model.dirty:
            answer = QMessageBox.question(
                self, "Unsaved changes", "Save changes before closing?",
                QMessageBox.StandardButton.Save | QMessageBox.StandardButton.Discard | QMessageBox.StandardButton.Cancel,
            )
            if answer == QMessageBox.StandardButton.Cancel:
                event.ignore()
                return
            if answer == QMessageBox.StandardButton.Save:
                self._save()
                if model.dirty:
                    event.ignore()
                    return
        self.service.backend.close()
        event.accept()
