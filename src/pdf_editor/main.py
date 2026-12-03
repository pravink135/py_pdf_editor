"""Application entry point."""

import logging
import sys

from PySide6.QtWidgets import QApplication

from pdf_editor.logging_config import configure_logging
from pdf_editor.ui.main_window import MainWindow


def main() -> int:
    configure_logging()
    logging.getLogger(__name__).info("Starting Local PDF Editor")
    app = QApplication(sys.argv)
    app.setApplicationName("Local PDF Editor")
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
