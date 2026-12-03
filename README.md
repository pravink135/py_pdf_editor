# Local PDF Editor

A Windows-first desktop MVP for selecting and replacing native PDF text. The application
uses an independent document model, PyMuPDF backend, and PySide6 UI. It processes local
files only. OCR, image editing, and annotations are intentionally deferred.

## Setup

Requires Python 3.12 or newer. The commands below use Python 3.12; to use another
installed version, replace `3.12` with its version number (for example, `3.15`).
Newer Python versions require compatible PySide6 and PyMuPDF releases.

```powershell
py -3.12 --version
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\python.exe -m pdf_editor.main
```

Run tests with:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

Create a Windows executable with:

```powershell
.\.venv\Scripts\python.exe -m PyInstaller packaging\pdf_editor.spec
```

## Editing note

PDF text is drawing content rather than reflowable document text. Replacement is done
through a tightly bounded redaction followed by insertion, and may use a named fallback
font when the source font cannot be reused. Review edited documents before distribution.
The source file is never overwritten until the temporary output passes PDF validation.
