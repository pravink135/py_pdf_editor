"""PDF-independent geometry values (points, with top-left page origin)."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Point:
    x: float
    y: float


@dataclass(frozen=True)
class Rect:
    x0: float
    y0: float
    x1: float
    y1: float

    @property
    def width(self) -> float:
        return max(0.0, self.x1 - self.x0)

    @property
    def height(self) -> float:
        return max(0.0, self.y1 - self.y0)

    @property
    def area(self) -> float:
        return self.width * self.height

    def contains(self, point: Point) -> bool:
        return self.x0 <= point.x <= self.x1 and self.y0 <= point.y <= self.y1

    def intersects(self, other: "Rect") -> bool:
        return not (
            self.x1 < other.x0 or other.x1 < self.x0 or
            self.y1 < other.y0 or other.y1 < self.y0
        )

    def union(self, other: "Rect") -> "Rect":
        return Rect(
            min(self.x0, other.x0), min(self.y0, other.y0),
            max(self.x1, other.x1), max(self.y1, other.y1)
        )

    def inset(self, amount: float) -> "Rect":
        return Rect(self.x0 + amount, self.y0 + amount, self.x1 - amount, self.y1 - amount)
