# Integration hand-off

## Backend
- Project: `src/pdf_editor/` (local PySide6 process; no backend server).
- Run: `python -m pip install -e ".[dev]"`, then `pdf-editor` (Python 3.12+).
- Build: `python -m compileall -q src tests`; tests: `python -m pytest`.
- Port / health endpoint: none; application is not networked.

## Frontend
- Project: `src/pdf_editor/ui/` (native PySide6 widgets, not a web frontend).
- Run: `python -m pdf_editor.main`; build: not applicable (desktop executable packaging is `packaging/pdf_editor.spec`).
- API seam / mock files: none; the UI calls `DocumentService` directly. No mock client or mock-data files.
- Frontend-to-backend data wiring: not applicable; PDF operations are in-process via `PyMuPDFBackend`.

## API routes
- None. This application exposes no HTTP service or routes.

## Database
- Type: none (approved plan explicitly requires no datastore).
- Migrations / connection environment variables: none. Do not create a database schema or seed data.

## Shared types
- Application model lives in `src/pdf_editor/core/`; no separate shared package or client alias.

## Services
- Essential: `desktop-app` (PySide6), `pdf-backend` (PyMuPDF).
- Enhancement/deferred: `ocr-engine` abstraction only; no OCR implementation or UI workflow in MVP.

## Integration tasks
- Backend endpoint smoke tests, frontend live-API wiring, and database migrations are not applicable to this local desktop architecture.
- Verification currently covered by `tests/unit/` and `tests/integration/`; run from project root with Python 3.12+.
