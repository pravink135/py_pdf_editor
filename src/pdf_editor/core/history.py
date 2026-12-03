"""Small command history with redo invalidation after new edits."""

from dataclasses import dataclass
from typing import Protocol


class Command(Protocol):
    def undo(self) -> None: ...
    def redo(self) -> None: ...


@dataclass
class TextEditCommand:
    apply_text: object
    page_index: int
    object_id: str
    before: str
    after: str

    def undo(self) -> None:
        self.apply_text(self.page_index, self.object_id, self.before)  # type: ignore[operator]

    def redo(self) -> None:
        self.apply_text(self.page_index, self.object_id, self.after)  # type: ignore[operator]


class CommandHistory:
    def __init__(self) -> None:
        self._undo: list[Command] = []
        self._redo: list[Command] = []

    @property
    def can_undo(self) -> bool:
        return bool(self._undo)

    @property
    def can_redo(self) -> bool:
        return bool(self._redo)

    def push(self, command: Command) -> None:
        self._undo.append(command)
        self._redo.clear()

    def undo(self) -> bool:
        if not self._undo:
            return False
        command = self._undo.pop()
        command.undo()
        self._redo.append(command)
        return True

    def redo(self) -> bool:
        if not self._redo:
            return False
        command = self._redo.pop()
        command.redo()
        self._undo.append(command)
        return True

    def clear(self) -> None:
        self._undo.clear()
        self._redo.clear()
