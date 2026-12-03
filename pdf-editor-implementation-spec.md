# PDF Editor — Full Implementation Specification for GitHub Copilot

## 1. Project Goal

Build a desktop PDF editor in Python that behaves like a lightweight Adobe Acrobat-style editor.

The primary goal is **true text editing of existing PDFs**, not simply drawing replacement text over the PDF.

The application should:

- Open existing PDFs.
- Render pages accurately.
- Detect whether a page contains native PDF text or is image/scanned based.
- Extract text spans, bounding boxes, fonts, sizes, colors, opacity, rotation, and related styling.
- Allow the user to click/select text and edit it.
- Preserve the original font whenever technically possible.
- Preserve text size, color, rotation, position, and approximate appearance.
- Handle font embedding and subset fonts.
- Measure replacement text width and intelligently fit it.
- Support scanned PDFs through OCR.
- Support annotations, images, shapes, page manipulation, search, zoom, undo/redo, and export.
- Keep the architecture modular so the PDF backend can evolve independently from the UI.

This document is intended to be used directly as a specification/instruction set for GitHub Copilot.

---

# 2. Recommended Technology Stack

## Core

- Python 3.12+
- PyMuPDF (`pymupdf`) — PDF parsing, rendering, text extraction, editing, annotations
- PySide6 — desktop UI
- Pillow — image processing
- NumPy — optional image/layout processing

## OCR

Primary:

- Tesseract OCR

Optional:

- RapidOCR
- EasyOCR

The OCR layer must be abstracted behind an interface so the engine can be replaced later.

## Testing

- pytest
- pytest-qt for UI tests where appropriate

## Packaging

- PyInstaller initially
- Consider Briefcase or Nuitka later if needed

## Optional future components

- OpenCV for advanced image processing
- fontTools for inspecting/manipulating fonts
- HarfBuzz bindings for advanced text shaping
- FreeType/Pillow for font measurement and previews

---

# 3. Critical Architecture Principle

Do NOT make PyMuPDF the application's internal document model.

Use PyMuPDF as the PDF backend.

The architecture should be:

```text
                    PDF Editor Application
                            |
                 Application Document Model
                            |
        +-------------------+-------------------+
        |                   |                   |
    PDF Backend          OCR Backend         UI Layer
    (PyMuPDF)        (Tesseract/RapidOCR)    (PySide6)
        |                   |                   |
        +-------------------+-------------------+
                            |
                     Rendering Layer
```

The application document model must represent the concepts the editor needs independently of the underlying PDF library.

This is important because PDF files are not true word-processing documents. A PDF page can contain independent text objects, glyphs, images, vector paths, annotations, and other drawing instructions.

---

# 4. Suggested Project Structure

Create the project with this structure:

```text
pdf-editor/
│
├── pyproject.toml
├── README.md
├── LICENSE
├── .gitignore
├── .env.example
│
├── src/
│   └── pdf_editor/
│       │
│       ├── __init__.py
│       ├── main.py
│       │
│       ├── core/
│       │   ├── __init__.py
│       │   ├── document.py
│       │   ├── page.py
│       │   ├── text.py
│       │   ├── image.py
│       │   ├── shape.py
│       │   ├── annotation.py
│       │   ├── font.py
│       │   ├── geometry.py
│       │   ├── history.py
│       │   └── events.py
│       │
│       ├── pdf/
│       │   ├── __init__.py
│       │   ├── reader.py
│       │   ├── writer.py
│       │   ├── renderer.py
│       │   ├── text_extractor.py
│       │   ├── text_editor.py
│       │   ├── font_manager.py
│       │   ├── image_manager.py
│       │   ├── annotations.py
│       │   └── page_manager.py
│       │
│       ├── ocr/
│       │   ├── __init__.py
│       │   ├── base.py
│       │   ├── tesseract.py
│       │   ├── rapidocr.py
│       │   ├── detector.py
│       │   └── models.py
│       │
│       ├── layout/
│       │   ├── __init__.py
│       │   ├── text_blocks.py
│       │   ├── line_detector.py
│       │   ├── font_matcher.py
│       │   └── style_detector.py
│       │
│       ├── editing/
│       │   ├── __init__.py
│       │   ├── text_replacement.py
│       │   ├── text_insertion.py
│       │   ├── text_deletion.py
│       │   ├── fit_text.py
│       │   ├── image_editing.py
│       │   └── operations.py
│       │
│       ├── rendering/
│       │   ├── __init__.py
│       │   ├── page_renderer.py
│       │   ├── overlays.py
│       │   └── selection.py
│       │
│       ├── ui/
│       │   ├── __init__.py
│       │   ├── main_window.py
│       │   ├── document_view.py
│       │   ├── page_panel.py
│       │   ├── toolbar.py
│       │   ├── properties_panel.py
│       │   ├── search_panel.py
│       │   ├── dialogs/
│       │   └── widgets/
│       │
│       ├── services/
│       │   ├── __init__.py
│       │   ├── document_service.py
│       │   ├── render_service.py
│       │   ├── font_service.py
│       │   ├── ocr_service.py
│       │   └── export_service.py
│       │
│       └── utils/
│           ├── __init__.py
│           ├── colors.py
│           ├── coordinates.py
│           ├── logging.py
│           └── filesystem.py
│
├── tests/
│   ├── fixtures/
│   ├── unit/
│   ├── integration/
│   └── ui/
│
└── docs/
    ├── architecture.md
    ├── font-handling.md
    ├── ocr.md
    └── editing.md
```

---

# 5. Internal Document Model

The application must have its own data structures.

Use dataclasses where appropriate.

## PDFDocument

```python
@dataclass
class PDFDocument:
    path: Path | None
    pages: list["PDFPage"]
    metadata: dict[str, Any]
    dirty: bool = False
```

## PDFPage

```python
@dataclass
class PDFPage:
    index: int
    width: float
    height: float
    rotation: int
    text_objects: list["PDFText"]
    images: list["PDFImage"]
    shapes: list["PDFShape"]
    annotations: list["PDFAnnotation"]
    is_ocr_page: bool = False
```

## PDFText

At minimum:

```python
@dataclass
class PDFText:
    id: str
    text: str
    bbox: Rect
    font_name: str
    font_file: Path | None
    font_size: float
    color: tuple[int, int, int]
    opacity: float
    rotation: float
    flags: int
    line_id: str | None
    block_id: str | None
    page_index: int
    source: str  # "native" or "ocr"
```

Add optional fields for:

- character spacing
- word spacing
- horizontal scaling
- baseline
- ascender
- descender
- writing direction
- text rendering mode
- font resource name
- embedded font status
- font subset status

---

# 6. Native PDF Text Extraction

For every page, first determine whether native text exists.

Use PyMuPDF.

Conceptually:

```python
page.get_text("dict")
```

Each text block contains lines and spans.

Each span can contain:

- text
- bounding box
- origin
- font
- font size
- flags
- color
- ascender
- descender

Store this information in the application's `PDFText`.

Do not OCR a page that already has usable native text.

---

# 7. Text Selection

The user must be able to click a visible text object.

The selection engine should:

1. Convert mouse coordinates from Qt coordinates to PDF coordinates.
2. Search text objects on the page.
3. Determine which bounding box contains the click.
4. If multiple objects overlap, choose the smallest/closest object.
5. Select the text object.
6. Display a visual selection rectangle.
7. Load its properties into the properties panel.

Support:

- click
- drag selection
- shift-click
- multi-selection where practical

---

# 8. Text Editing

When the user double-clicks a text object:

1. Enter edit mode.
2. Display a text editor overlay at the exact PDF location.
3. Populate it with the original text.
4. Preserve the original style.
5. Allow normal typing.
6. On commit, calculate the new text metrics.
7. Replace the underlying PDF content.
8. Re-render the page.
9. Update the document model.
10. Add an undo history entry.

The editor must never assume that replacing text with the same number of characters preserves layout.

---

# 9. Text Replacement Strategy

For native PDF text, do not simply draw a white rectangle over text unless necessary.

Preferred approach:

1. Identify the exact original text region.
2. Determine whether the PDF content can be safely redacted.
3. Remove/redact the old text.
4. Insert replacement text.
5. Reuse original font where possible.
6. Reuse original size, color, opacity, rotation, and alignment.
7. Measure replacement width.
8. Adjust fitting if needed.
9. Re-render.

If precise modification of an existing PDF content stream is not practical, use a controlled redaction + replacement approach.

The result must visually match the original as closely as possible.

---

# 10. Font Preservation

Font preservation is a core requirement.

For every native text object, inspect:

- font name
- resource name
- whether font is embedded
- whether font is subsetted
- whether a local font file can be found
- glyph availability
- font metrics

Do not assume that the font name corresponds to an installed system font.

PDFs frequently contain subset fonts such as:

```text
ABCDEE+SomeFont-Regular
```

The subset may contain only the glyphs originally used in the document.

---

# 11. Font Manager

Create:

```python
class FontManager:
    def inspect_pdf_font(...)
    def find_local_font(...)
    def extract_embedded_font(...)
    def is_subset_font(...)
    def glyphs_available(...)
    def choose_fallback_font(...)
    def register_font(...)
```

Use `fontTools` where useful for font inspection.

The manager must distinguish:

- embedded font
- system font
- application font
- subset font
- unavailable font

---

# 12. Font Matching Priority

When inserting replacement text, use this order:

```text
1. Original embedded font
        ↓
2. Extracted original font
        ↓
3. Original locally installed font
        ↓
4. Equivalent system font
        ↓
5. Font-family/style match
        ↓
6. Generic fallback
```

Never silently change the font if the original font is available.

If the exact font cannot be reused, record a warning in the document diagnostics.

---

# 13. Subset Font Challenge

A subset font may contain only the glyphs required by the original document.

Example:

Original:

```text
John Smith
```

Replacement:

```text
Željko Müller
```

The subset may not contain:

- Ž
- ü
- etc.

Therefore:

```python
font_supports_text(font, replacement_text)
```

must be checked before reuse.

If glyphs are missing:

1. Try the full original font if accessible.
2. Try a compatible font.
3. Preserve size/color/layout as closely as possible.
4. Warn the user if an exact match is impossible.

---

# 14. Text Width / Layout Matching

This is one of the most important parts of the editor.

Original:

```text
Customer: John Smith
```

Replacement:

```text
Customer: Alexander Johnson
```

The replacement may be much wider.

Implement:

```python
fit_text_to_bbox(
    text,
    font,
    initial_size,
    target_bbox,
    max_size_reduction=0.20,
)
```

Use the following strategy:

1. Measure text at the original font size.
2. If it fits, keep the original size.
3. If it does not fit, reduce font size gradually.
4. Optionally adjust character spacing.
5. Optionally adjust horizontal scaling.
6. Stop at configured limits.
7. If it still does not fit, allow overflow only when explicitly configured.

Do not aggressively shrink text because this makes the result visibly different.

Recommended default:

```text
Keep original font size whenever possible.
Allow small size reduction only when required.
```

---

# 15. Alignment

Preserve:

- left alignment
- center alignment
- right alignment
- justified appearance where possible

When replacement text changes width:

### Left aligned

Keep left edge fixed.

### Right aligned

Keep right edge fixed.

### Center aligned

Keep center fixed.

### Justified

Attempt to preserve word spacing.

---

# 16. Text Rotation

PDF text can be rotated.

Preserve:

- page rotation
- object rotation
- text direction

Do not assume all text is horizontal.

The editing overlay must transform correctly.

---

# 17. OCR Architecture

OCR must be isolated behind:

```python
class OCREngine(ABC):
    @abstractmethod
    def recognize(self, image) -> OCRResult:
        ...
```

Implement:

```text
TesseractEngine
RapidOCREngine
```

`OCRResult` should include:

```python
@dataclass
class OCRWord:
    text: str
    bbox: Rect
    confidence: float
```

Optionally include:

- line
- paragraph
- block
- orientation
- language

---

# 18. OCR Detection

Do not OCR every page automatically.

Page analysis:

```text
Page
 |
 +-- native text exists and is meaningful?
 |       |
 |       +-- YES -> native PDF text
 |
 +-- NO -> OCR
```

A page containing only a few characters may still be scanned.

Define a configurable threshold.

For example:

```python
MIN_NATIVE_TEXT_CHARS = 20
```

Do not hard-code assumptions without allowing configuration.

---

# 19. OCR Font Matching

For OCR pages, the original font is not available because the PDF contains an image.

The system should estimate:

- font family
- font weight
- italic
- approximate font size
- color
- text height

Possible approach:

1. OCR text and bounding boxes.
2. Render/crop the text region from the page image.
3. Analyze glyph appearance.
4. Estimate font family/style.
5. Search installed fonts.
6. Render candidate fonts.
7. Compare rendered candidates to the source image.
8. Choose the closest candidate.

This is an advanced feature.

For MVP, use:

- OCR bbox
- estimated size
- nearest common font
- detected text color
- same placement

Document that exact font reconstruction from a scan is not guaranteed.

---

# 20. Scanned PDF Editing

For scanned PDFs:

1. Render the page at sufficient DPI.
2. OCR the page.
3. Identify text region.
4. User edits text.
5. Remove/cover original text region.
6. Render replacement text over the region.
7. Match:
   - size
   - color
   - rotation
   - approximate font
8. Reconstruct the page.

Prefer retaining the original page image and adding an editable overlay when lossless reconstruction is impossible.

---

# 21. Rendering Architecture

Use PyMuPDF to render pages.

The renderer should support:

- zoom
- high DPI
- page rotation
- antialiasing
- thumbnails
- viewport rendering

Do not render every page at maximum resolution simultaneously.

Use caching.

Suggested cache key:

```text
(document_id, page_index, zoom, rotation, render_options)
```

---

# 22. Qt Canvas

Build a custom `DocumentView`.

Responsibilities:

- display page
- zoom
- pan
- selection
- text overlays
- mouse interaction
- keyboard shortcuts
- editing overlays
- annotations

Coordinate conversion is critical.

Create:

```python
class CoordinateMapper:
    def pdf_to_view(...)
    def view_to_pdf(...)
    def rect_pdf_to_view(...)
    def rect_view_to_pdf(...)
```

All editing operations must operate in PDF coordinates.

---

# 23. Page Panel

Left sidebar:

- page thumbnails
- page number
- drag-and-drop reorder
- insert page
- delete page
- duplicate page
- rotate page

Lazy-load thumbnails for large documents.

---

# 24. Toolbar

Minimum toolbar:

```text
Open
Save
Save As
Undo
Redo
Select
Edit Text
Add Text
Image
Highlight
Underline
Strikethrough
Draw
Zoom In
Zoom Out
Search
```

---

# 25. Properties Panel

When a text object is selected:

```text
Text
-------------------------
Font: Arial
Size: 11.5
Color: #333333
Opacity: 100%
Rotation: 0°
Alignment: Left

[Edit Font]
[Edit Color]
```

Changes must immediately update the selected object.

---

# 26. Search

Implement document-wide search.

Use native PDF search when available.

Search results should include:

- page
- text
- bounding box

Clicking a result should:

1. Navigate to page.
2. Scroll to the text.
3. Highlight it.
4. Select it.

---

# 27. Images

Create an internal `PDFImage` model.

Support:

- select
- move
- resize
- rotate
- delete
- replace
- crop

Do not destroy the original image quality unnecessarily.

---

# 28. Annotations

Support at minimum:

- highlight
- underline
- strikethrough
- freehand drawing
- rectangle
- ellipse
- line
- sticky note

Keep annotations as actual PDF annotations whenever possible rather than flattening them into page images.

---

# 29. Page Operations

Support:

- insert blank page
- delete page
- duplicate page
- rotate page
- reorder pages
- extract pages
- merge documents

---

# 30. Undo / Redo

Use the command pattern.

Example:

```python
class Command(ABC):
    def execute(self): ...
    def undo(self): ...
```

Commands:

```text
EditTextCommand
InsertTextCommand
DeleteTextCommand
MoveTextCommand
ResizeTextCommand
InsertImageCommand
DeleteImageCommand
AddAnnotationCommand
DeletePageCommand
RotatePageCommand
```

Keep enough state to restore the previous document state.

---

# 31. Save Strategy

Never overwrite the original file immediately.

When the user selects Save:

1. Write to a temporary file.
2. Validate the resulting PDF.
3. Replace original atomically if safe.
4. Clear dirty state.

For Save As:

```text
input.pdf
   ↓
save_as(output.pdf)
```

---

# 32. PDF Validation

After saving:

- reopen the generated PDF
- ensure all pages are readable
- ensure page count is correct
- ensure modified objects exist
- ensure fonts are accessible
- ensure file is not corrupted

Implement:

```python
validate_pdf(path) -> ValidationResult
```

---

# 33. Important PDF Edge Cases

The implementation must expect:

- encrypted PDFs
- password-protected PDFs
- malformed PDFs
- subset fonts
- missing fonts
- Type1 fonts
- TrueType fonts
- OpenType fonts
- CID fonts
- CJK text
- RTL languages
- rotated text
- transparent text
- overlapping text
- text converted to vector outlines
- glyph-by-glyph text
- unusual encodings
- text represented by multiple spans
- clipped text
- transparency groups
- PDF forms
- annotations
- scanned pages

Do not promise perfect editing for every arbitrary PDF.

Provide graceful fallback behavior.

---

# 34. Text Outlines

Some PDFs contain text converted into vector outlines.

There may be no actual text/font object.

The system should detect that text cannot be natively edited.

Possible behavior:

```text
"This content appears to be vector outlines and cannot be
edited as native text. You can use OCR/reconstruction."
```

Do not pretend it is native text.

---

# 35. Forms

Later phase:

Support:

- AcroForm text fields
- checkboxes
- radio buttons
- dropdowns
- signatures

Do not confuse form fields with static PDF text.

---

# 36. Performance Requirements

Large PDFs must not freeze the UI.

Use worker threads for:

- PDF opening
- rendering
- OCR
- font analysis
- thumbnail generation
- saving

Use Qt signals to return results to the UI thread.

Never run expensive OCR or rendering synchronously on the main UI thread.

---

# 37. Caching

Cache:

- page renders
- thumbnails
- extracted text
- font metadata
- OCR results

Invalidate caches when the corresponding page changes.

---

# 38. Logging

Use Python `logging`.

Log:

- PDF open
- PDF save
- rendering failures
- font detection
- font fallback
- OCR errors
- unsupported features
- exceptions

Never silently swallow exceptions.

---

# 39. Error Handling

Use domain-specific exceptions:

```python
PDFOpenError
PDFSaveError
FontNotFoundError
FontEmbeddingError
OCRError
UnsupportedPDFError
EncryptedPDFError
```

Show user-friendly messages in the UI.

Keep technical details in logs.

---

# 40. Security

PDFs can be malicious.

Do not execute embedded JavaScript.

Do not automatically launch external files.

Do not trust PDF metadata or file names.

Treat all opened PDFs as untrusted input.

Validate paths.

Avoid arbitrary command execution.

---

# 41. MVP Definition

The first working version should ONLY target:

1. Open PDF.
2. Render pages.
3. Extract native text.
4. Click text.
5. Show text properties.
6. Edit text.
7. Preserve font if possible.
8. Preserve size.
9. Preserve color.
10. Preserve position.
11. Handle width changes.
12. Save PDF.
13. Undo/redo.
14. Search.

Do NOT attempt every Adobe feature initially.

---

# 42. MVP User Flow

Expected flow:

```text
Launch
  ↓
Open PDF
  ↓
Render page
  ↓
Extract native text
  ↓
User clicks "John Smith"
  ↓
Selection rectangle appears
  ↓
Properties panel shows:
  Font: XYZ
  Size: 12
  Color: #333333
  ↓
User double-clicks
  ↓
Inline editor appears
  ↓
User changes:
"John Smith"
to
"Robert Smith"
  ↓
Measure replacement
  ↓
Reuse original font
  ↓
Fit replacement
  ↓
Commit
  ↓
Re-render
  ↓
Save
```

---

# 43. Example PyMuPDF Extraction

Use a structure similar to:

```python
import pymupdf

doc = pymupdf.open("input.pdf")

for page_index, page in enumerate(doc):
    data = page.get_text("dict")

    for block in data.get("blocks", []):
        if "lines" not in block:
            continue

        for line in block["lines"]:
            for span in line["spans"]:
                print({
                    "text": span["text"],
                    "font": span["font"],
                    "size": span["size"],
                    "color": span["color"],
                    "bbox": span["bbox"],
                    "flags": span["flags"],
                })
```

Do not build the entire application directly around this dictionary. Convert it into the application's document model.

---

# 44. Example Text Editing API

Create an API such as:

```python
class TextEditor:
    def replace_text(
        self,
        page_index: int,
        text_id: str,
        new_text: str,
    ) -> TextEditResult:
        ...
```

The implementation should:

1. Resolve the text object.
2. Resolve its original font.
3. Check glyph availability.
4. Measure replacement.
5. Determine alignment.
6. Remove/redact original text.
7. Insert replacement.
8. Preserve styling.
9. Return a result describing what happened.

Example:

```python
@dataclass
class TextEditResult:
    success: bool
    exact_font_match: bool
    font_fallback_used: bool
    original_size: float
    final_size: float
    width_adjusted: bool
    warning: str | None
```

---

# 45. Font Matching Result

The UI should be able to tell the user:

```text
Font: Helvetica Neue
Status: Exact match
```

or:

```text
Font: Helvetica Neue
Status: Fallback used
Fallback: Arial
```

or:

```text
Font: ABCDEF+CustomFont
Status: Embedded subset
Missing glyphs: 2
Fallback: Noto Sans
```

This makes behavior transparent.

---

# 46. Color Handling

PDF colors can be represented in different spaces.

Support at least:

- RGB
- grayscale
- CMYK where practical

Normalize internally into a common representation but preserve the original color space where possible.

Do not assume every PDF color is RGB.

---

# 47. Transparency

Text may have opacity/transparency.

Preserve:

- alpha/opacity
- blend mode when relevant

Do not automatically make transparent text opaque.

---

# 48. Coordinate System

PDF coordinates generally use a bottom-left-oriented coordinate system while UI frameworks commonly use top-left coordinates.

Do not mix them.

All conversions must go through `CoordinateMapper`.

Test coordinate conversion extensively.

---

# 49. Testing Strategy

Create test PDFs for:

1. Arial-like fonts
2. Helvetica
3. Times
4. Embedded fonts
5. Subset fonts
6. Rotated text
7. Colored text
8. Different font sizes
9. Multi-line text
10. CJK text
11. RTL text
12. Scanned pages
13. Outlined text
14. Images
15. Transparent text

For each:

```text
open
extract
select
edit
save
reopen
verify
```

---

# 50. Visual Regression Testing

For critical editing operations:

1. Render original page.
2. Render edited page.
3. Compare screenshots.
4. Check expected regions.

Use image comparison with configurable tolerance.

Do not expect pixel-perfect equality when text content changes.

The goal is to verify that unrelated content has not moved or changed.

---

# 51. Copilot Implementation Rules

When generating code:

1. Prefer small modules.
2. Use type hints.
3. Use dataclasses for domain models.
4. Avoid global state.
5. Keep UI and PDF logic separate.
6. Write unit tests alongside core functionality.
7. Add docstrings to public classes/functions.
8. Do not silently ignore exceptions.
9. Do not hard-code font paths.
10. Do not assume Arial or Helvetica exists.
11. Do not OCR pages that have valid native text.
12. Do not rasterize the entire PDF just to perform text editing.
13. Do not flatten annotations unless explicitly requested.
14. Preserve PDF quality.
15. Preserve original fonts whenever possible.
16. Report fallback behavior.
17. Never modify the source file until the user saves.
18. Keep long-running operations off the Qt main thread.

---

# 52. Copilot Development Order

Implement in exactly this general order.

## Phase 1 — Foundation

Create:

- project structure
- `pyproject.toml`
- logging
- configuration
- document model
- geometry types
- basic tests

## Phase 2 — PDF Backend

Implement:

- open PDF
- close PDF
- page count
- page metadata
- rendering
- native text extraction

## Phase 3 — Viewer

Implement:

- PySide6 main window
- PDF canvas
- page navigation
- thumbnails
- zoom
- pan

## Phase 4 — Selection

Implement:

- text hit testing
- selection rectangle
- properties panel

## Phase 5 — Editing

Implement:

- inline text editor
- text replacement
- font detection
- font preservation
- text measurement
- width fitting
- save

## Phase 6 — Undo/Redo

Implement command system.

## Phase 7 — Search

Implement document-wide search.

## Phase 8 — OCR

Implement OCR abstraction and Tesseract backend.

## Phase 9 — Annotations

Implement highlight, underline, strikethrough, shapes, drawing.

## Phase 10 — Images

Implement image selection and manipulation.

## Phase 11 — Page Management

Implement reorder, delete, insert, rotate, merge, split.

## Phase 12 — Advanced Font Handling

Implement:

- embedded font inspection
- subset handling
- glyph availability
- fallback selection
- fontTools integration
- advanced text shaping where required

---

# 53. Important Reality About Font Matching

The system must distinguish three cases.

## Case A — Native PDF text with embedded font

Best case.

Example:

```text
PDF
 ├── text
 ├── embedded font
 └── font metrics
```

Try to reuse the exact font.

Expected result:

**Very high visual fidelity.**

## Case B — Native PDF text but font unavailable

Example:

```text
PDF
 └── references CustomFont
       └── font unavailable
```

Use font matching.

Expected result:

**Close but not guaranteed exact.**

## Case C — Scanned PDF

Example:

```text
PDF
 └── page image
       └── text pixels
```

The font does not exist as a font object.

Use OCR + font estimation.

Expected result:

**Approximate visual match.**

Never claim exact font preservation for a scanned document unless the actual font can independently be identified and verified.

---

# 54. Advanced Text Shaping

For MVP, PyMuPDF text insertion may be enough for many Latin-script PDFs.

For advanced support, consider:

- HarfBuzz
- FreeType
- fontTools

This becomes important for:

- Arabic
- Indic scripts
- complex ligatures
- combining marks
- CJK
- right-to-left text

Do not manually calculate glyph positions for complex scripts.

---

# 55. Performance Targets

Aim for:

- PDF open: < 2 seconds for normal 10-page PDFs
- Page render: < 300 ms at normal zoom
- Text selection: < 50 ms
- Native text extraction: < 1 second for typical documents
- UI remains responsive during OCR/save/render

Performance targets can be relaxed for extremely large PDFs.

---

# 56. UI Design

Use a modern desktop layout:

```text
┌──────────────────────────────────────────────────────┐
│ File Edit View Insert Annotate Help                 │
├──────────────────────────────────────────────────────┤
│ Select | Text | Image | Highlight | Draw | ...       │
├──────────────┬─────────────────────────┬─────────────┤
│              │                         │             │
│ Page         │                         │ Properties  │
│ thumbnails   │       PDF Canvas        │             │
│              │                         │ Font        │
│              │                         │ Size        │
│              │                         │ Color       │
│              │                         │             │
├──────────────┴─────────────────────────┴─────────────┤
│ Page 1 / 10                 100%                     │
└──────────────────────────────────────────────────────┘
```

Keep the interface simple.

---

# 57. First Copilot Prompt

Start implementation by giving Copilot this instruction:

> Create the project structure described in `README.md`/implementation specification. Use Python 3.12+, PySide6, and PyMuPDF. Build a clean modular architecture with a document model independent of PyMuPDF. Do not implement the entire application in one file. Create the core dataclasses, PDF backend interfaces, renderer interfaces, service layer, and basic test setup. Ensure the project runs before adding advanced features.

Then proceed phase-by-phase.

---

# 58. Second Copilot Prompt — PDF Backend

> Implement the PyMuPDF backend. It must open PDFs, expose page metadata, render pages, extract native text into the application's PDFText model, preserve font/size/color/bbox/flags information, and expose a clean interface that does not leak PyMuPDF types into the UI layer. Add unit tests using fixture PDFs.

---

# 59. Third Copilot Prompt — Viewer

> Implement the PySide6 desktop viewer. Add a main window, toolbar, page thumbnail panel, PDF canvas, zoom, pan, and page navigation. Rendering must happen off the UI thread where appropriate. Add coordinate mapping between PDF coordinates and Qt view coordinates. Keep the viewer independent of PyMuPDF.

---

# 60. Fourth Copilot Prompt — Text Editing

> Implement native PDF text selection and editing. Clicking a text object must select the corresponding PDFText. Double-click must enter inline editing. On commit, replace the original text while preserving original font, size, color, opacity, rotation, and alignment whenever possible. Measure replacement width and fit it conservatively. Add undo/redo and tests.

---

# 61. Fifth Copilot Prompt — Font Handling

> Implement FontManager. Inspect embedded fonts, subset fonts, local font availability, glyph coverage, and fallback fonts. Never assume a font name maps to a local font file. Before inserting replacement text, verify that the selected font contains all required glyphs. Prefer the exact embedded/original font and only fall back when necessary. Expose exact/fallback status to the UI.

---

# 62. Sixth Copilot Prompt — OCR

> Implement the OCR abstraction and Tesseract backend. Detect scanned pages only when native text is unavailable or insufficient. Return OCR text, bounding boxes, confidence, lines, and blocks. Add an OCR document model. Do not claim original font preservation for scanned pages. Implement approximate font/style matching as a separate service.

---

# 63. Seventh Copilot Prompt — Quality

> Add comprehensive tests for native text editing, embedded fonts, subset fonts, missing fonts, replacement text width changes, rotated text, colors, OCR pages, coordinate conversion, save/reopen validation, undo/redo, and visual regression. Fix all issues before moving to the next feature.

---

# 64. Definition of Done for MVP

The MVP is complete when:

- A user can open a PDF.
- Pages render correctly.
- Native text is selectable.
- Text properties are visible.
- Text can be edited.
- Original font is reused whenever possible.
- Font fallback is detected and reported.
- Text color is preserved.
- Text size is preserved when possible.
- Replacement text is positioned correctly.
- Text width is handled intelligently.
- Rotated text works.
- Undo/redo works.
- Search works.
- PDF saves successfully.
- Saved PDF can be reopened.
- Existing unrelated content remains unchanged.
- UI does not freeze during expensive operations.
- Tests pass.

---

# 65. Final Engineering Principle

Do not try to build "Adobe Acrobat" in one pass.

Build the engine around this core capability:

```text
OPEN
  ↓
UNDERSTAND PDF
  ↓
SELECT OBJECT
  ↓
EDIT OBJECT
  ↓
PRESERVE APPEARANCE
  ↓
SAVE
```

Once that foundation is reliable, add OCR, images, annotations, forms, signatures, and page management.

The most technically important component is the **text editing engine**, especially:

```text
PDF text extraction
        +
font discovery
        +
font embedding
        +
glyph availability
        +
text measurement
        +
layout preservation
        +
coordinate transformation
```

If these are designed correctly from the beginning, the rest of the editor becomes significantly easier to build.
