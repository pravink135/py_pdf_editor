# PDF Editor Project Plan

**Status**: Approved
**Created**: 2026-12-02
**Mode**: Approval-gated
**Project Path**: D:\Learnings\Python\Pdf_Editor

## 1. Project Overview

Build a Windows local desktop application for editing native text in existing PDF documents. The MVP emphasizes reliable PDF rendering and text editing rather than recreating the full Adobe-like feature set.

### MVP Outcomes

- Open, close, navigate, render, zoom, pan, and search local PDF files.
- Extract native text spans and preserve their font metadata, size, color, opacity, position, and rotation.
- Select text with the mouse and display an inline properties panel.
- Double-click native text to edit it in place.
- Reuse the original font where available; provide a visible fallback warning when it is not.
- Measure replacement text and adjust fitting within controlled limits.
- Save through an atomic temporary-file workflow, validate the saved PDF, and reopen it.
- Support undo and redo for text edits.
- Keep PDF library behavior behind an application document model and replaceable backend interfaces.

### Explicitly Out of MVP

- Scanned-PDF OCR as a working user feature.
- OCR font reconstruction.
- Native image editing.
- Highlights, drawings, sticky notes, and other annotations.
- Page insert, delete, reorder, merge, or split operations.
- PDF forms and signatures.
- Cloud services, accounts, sign-in, web hosting, and Azure resources.

## 2. Architecture

The application is a local Python desktop process. PyMuPDF is an implementation backend, not the application's internal document model.

```text
PySide6 UI
    |
Application services
    |
Application document model
    |
+----------------+----------------+
|                                 |
PyMuPDF PDF backend               OCR abstraction (reserved/future)
|                                 |
PyMuPDF document                  Tesseract implementation later
```

### Architectural Boundaries

- `core` owns independent dataclasses for documents, pages, text objects, geometry, fonts, and history.
- `pdf` isolates PyMuPDF opening, extraction, rendering, text replacement, font inspection, and validation.
- `editing` owns text replacement, width fitting, and command operations.
- `rendering` owns PDF-to-image rendering, overlays, selection, coordinate mapping, and render caching.
- `ui` owns PySide6 windows, widgets, menus, toolbar, properties, search, and interaction.
- `services` coordinates document, render, font, and future OCR/export operations.
- `OCR` remains interface-based and replaceable, but Tesseract integration is deferred beyond MVP unless native-text-only MVP discovery proves a text-poor page can be represented safely.

## 3. Services

### desktop-app

- **Type**: Local desktop application
- **Language**: Python 3.12+
- **Framework**: PySide6
- **Responsibilities**: Native Windows UI, document lifecycle, canvas interaction, selection, editing overlays, properties, search, and undo/redo presentation.
- **MVP features**: Open, save/save as, render, navigate, zoom/pan, thumbnails, text selection, text properties, inline editing, search, undo/redo.

### pdf-backend

- **Type**: Internal Python library
- **Language**: Python
- **Framework**: PyMuPDF (`pymupdf`)
- **Responsibilities**: Local file opening, page metadata, native text extraction, page rendering, text replacement, font inspection, saving, and reopening validation.
- **MVP features**: Open/close, page metadata, native text extraction, rendering/cache support, controlled text replacement, save, and validation.

### ocr-engine

- **Type**: Internal Python library reserved for later phases
- **Language**: Python
- **Framework**: Tesseract behind an abstract interface
- **MVP status**: Define the interface and keep native-text-only behavior isolated; do not implement OCR workflow in the MVP UI or replacement engine.
- **Future responsibilities**: Detect text-poor pages, return OCR words and bounding boxes, and support replacement OCR engines.

## 4. Data Stores

**Data Stores**: No datastore required

The application reads and writes local PDF files only. It must not require a database, Blob Storage, queue, cache service, or Azure Storage account.

Transient state may be held in memory:

- Loaded document and page models
- Page-render and thumbnail caches
- Undo/redo command history
- Font metadata and diagnostics
- Unsaved dirty state

Rendered images and caches must remain local and are not a persistent application datastore.

## 5. Security

- Treat every opened PDF as untrusted input.
- Never execute embedded JavaScript or automatically launch external files.
- Validate source and destination paths before file operations.
- Never overwrite the original document directly during Save; write and validate a temporary file first, then replace safely.
- Password-protected or encrypted PDFs must fail through a user-friendly error or supported password flow; do not silently corrupt or strip protection.
- Keep technical exceptions and PDF diagnostics in Python logging rather than exposing raw details in dialogs.
- Use domain-specific exceptions for open, save, font, OCR, unsupported PDF, encrypted PDF, and validation failures.
- Do not add credentials, identity providers, or account sign-in.
- Package external runtime dependencies securely and avoid shell-based PDF processing.

## 6. Design System & UI

**Component Library**: Qt Widgets / PySide6

- Use the native Qt desktop idiom with a configurable high-DPI main window.
- Main layout: menu and toolbar, collapsible left thumbnail rail, central PDF document canvas, and right properties/search panels.
- Selection is shown with a PDF-coordinate-aligned rectangle; text editing uses an in-place Qt overlay.
- Properties include font, size, RGB/CMYK-normalized color, opacity, alignment, and rotation.
- Search results identify page and text location and navigate/highlight the matching object.
- Zoom and pan controls remain separate from PDF-coordinate editing calculations.
- Loading, save validation, missing-font fallback, unsupported-content, and OCR-deferral states use clear dialogs or status messaging.
- Keyboard shortcuts support open, save, undo, redo, search, zoom, and text editing.

## 7. Testing & Quality

### Core Test Suites

- Unit tests for dataclasses, geometry, coordinate conversion, font matching, text fitting, and command history.
- PyMuPDF integration tests for open, extraction, rendering, replacement, save, reopen, and validation.
- `pytest-qt` UI tests for selection, edit commit, search navigation, shortcuts, and properties updates.
- Visual regression tests for representative edited pages with configurable image tolerances.

### Required PDF Fixtures

- Helvetica and Times-like text
- Embedded and subset fonts
- Rotated text
- RGB, grayscale, CMYK, and transparent text
- Multi-line, CJK, and RTL text
- Scanned-page fixtures
- Outlined-text fixtures
- Malformed, encrypted, and password-protected PDFs
- Opaque and overlapping text

Each critical fixture should follow open → extract → select → edit → save → reopen → verify.

### Acceptance Bar

- No unreleased document modification changes the original file.
- Saving produces a readable PDF with the original page count and expected edited object.
- Font fallback is reported; the system never silently claims an unavailable original font was preserved.
- Unrelated page regions remain visually unchanged within configured regression tolerances.
- Coordinate conversions pass top-left/view versus bottom-left/PDF tests.
- Search finds native text and navigates to the correct page and bbox.
- Undo/redo restores prior text and document dirty state.
- Large documents keep expensive open, render, thumbnail, and save work off the Qt main thread.

## 8. Deployment

The MVP is a packaged Windows desktop application.

- Package with PyInstaller initially.
- Add `pyproject.toml`, package metadata, entry point, logging configuration, and a PySide6 application entry.
- Use local environment/dependency configuration for PyMuPDF and optional font tooling.
- Do not require Azure CLI, Azure credentials, Azure SDK resources, or cloud deployment.
- Packaging validation includes launching on Windows, opening a representative local PDF, editing, saving, reopening, and verifying logs.
- Briefcase or Nuitka may be evaluated after MVP; they are not MVP deliverables.

## 9. Implementation Roadmap

Implement in MVP order:

1. Create the Python package, project metadata, configuration, logging, geometry types, and application document dataclasses.
2. Implement PyMuPDF open/close, page metadata, native text extraction, and page rendering.
3. Build the PySide6 main window, document canvas, page navigation, thumbnails, zoom, and pan.
4. Add PDF/view coordinate mapping and native text hit testing.
5. Implement selection rectangles and the text properties panel.
6. Implement the inline text editor, replacement command, font inspection, glyph checks, fallback reporting, and text fitting.
7. Add atomic Save/Save As and reopen validation.
8. Add command-based undo/redo.
9. Add native document-wide search and result navigation.
10. Finish logging, error handling, caching, worker-thread integration, tests, PyInstaller packaging, and Windows smoke validation.

### Deferred Sequence

- OCR abstraction and Tesseract implementation
- OCR font estimation and scanned-page editing
- Annotations and image tools
- Page operations and document merge/split
- PDF forms and signatures

