"""Application configuration."""

from dataclasses import dataclass
import os
from pathlib import Path


@dataclass(frozen=True)
class AppConfig:
    app_name: str = "Local PDF Editor"
    render_dpi: int = 120
    max_render_cache_pages: int = 8
    max_fit_reduction: float = 0.20

    @staticmethod
    def log_directory() -> Path:
        base = os.environ.get("LOCALAPPDATA") or str(Path.home() / ".local" / "share")
        return Path(base) / "LocalPdfEditor" / "logs"
