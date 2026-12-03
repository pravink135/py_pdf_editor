from pdf_editor.core.geometry import Point, Rect
from pdf_editor.core.history import CommandHistory


def test_rect_contains_intersection_and_union():
    rect = Rect(1, 2, 11, 12)
    assert rect.contains(Point(5, 6))
    assert rect.intersects(Rect(10, 10, 15, 15))
    assert rect.union(Rect(-2, 4, 4, 20)) == Rect(-2, 2, 11, 20)
    assert rect.area == 100


def test_command_history_undo_redo_and_branching():
    values = []

    class Command:
        def __init__(self, value):
            self.value = value

        def undo(self):
            values.pop()

        def redo(self):
            values.append(self.value)

    history = CommandHistory()
    values.append("first")
    history.push(Command("first"))
    assert history.undo()
    assert values == []
    assert history.redo()
    assert values == ["first"]
    history.push(Command("second"))
    assert not history.can_redo
