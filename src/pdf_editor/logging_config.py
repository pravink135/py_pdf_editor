"""Logging setup; technical diagnostics are kept out of user-facing dialogs."""

import logging
from logging.handlers import RotatingFileHandler

from pdf_editor.config import AppConfig


def configure_logging() -> None:
    directory = AppConfig.log_directory()
    directory.mkdir(parents=True, exist_ok=True)
    handler = RotatingFileHandler(
        directory / "pdf-editor.log", maxBytes=2_000_000, backupCount=3, encoding="utf-8"
    )
    handler.setFormatter(
        logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s")
    )
    root = logging.getLogger()
    root.setLevel(logging.INFO)
    if not any(isinstance(item, RotatingFileHandler) for item in root.handlers):
        root.addHandler(handler)
