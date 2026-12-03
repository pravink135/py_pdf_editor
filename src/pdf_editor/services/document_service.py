"""Document editing workflow over the PDF adapter."""

from pdf_editor.core.history import CommandHistory, TextEditCommand
from pdf_editor.pdf.backend import PyMuPDFBackend


class DocumentService:
    def __init__(self, backend: PyMuPDFBackend | None = None) -> None:
        self.backend = backend or PyMuPDFBackend()
        self.history = CommandHistory()

    def replace(self, page_index: int, object_id: str, text: str) -> str:
        model = self.backend.model
        if model is None:
            raise RuntimeError("No PDF is open.")
        obj = next(item for item in model.pages[page_index].text_objects if item.id == object_id)
        before = obj.text
        warning = self.backend.replace_text(page_index, object_id, text)
        if before != text:
            self.history.push(TextEditCommand(self.backend.replace_text, page_index, object_id, before, text))
        return warning

    def undo(self) -> bool:
        return self.history.undo()

    def redo(self) -> bool:
        return self.history.redo()

    def saved(self) -> None:
        self.history.clear()
