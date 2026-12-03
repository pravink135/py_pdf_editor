import pymupdf as fitz
import pytest

from pdf_editor.core.errors import PDFOpenError
from pdf_editor.pdf.backend import PyMuPDFBackend


@pytest.fixture
def sample_pdf(tmp_path):
    path = tmp_path / "sample.pdf"
    doc = fitz.open()
    page = doc.new_page(width=400, height=300)
    page.insert_text((48, 80), "Original native text", fontsize=18, fontname="helv")
    doc.save(path)
    doc.close()
    return path


def test_open_extract_render_search_and_atomic_save(sample_pdf, tmp_path):
    backend = PyMuPDFBackend()
    model = backend.open(sample_pdf)
    assert model.page_count == 1
    assert model.pages[0].text_objects[0].text == "Original native text"
    assert len(backend.render_png(0)) > 100
    assert backend.search("native")

    obj = model.pages[0].text_objects[0]
    backend.replace_text(0, obj.id, "Changed text")
    destination = tmp_path / "saved.pdf"
    assert backend.save_atomic(destination) == destination.resolve()
    assert backend.model.dirty is False
    backend.close()

    with fitz.open(destination) as check:
        assert check.page_count == 1
        assert "Changed text" in check[0].get_text()


def test_rejects_non_pdf_path(tmp_path):
    backend = PyMuPDFBackend()
    path = tmp_path / "not-pdf.txt"
    path.write_text("not a PDF", encoding="utf-8")
    with pytest.raises(PDFOpenError):
        backend.open(path)


def test_atomic_save_over_source(sample_pdf):
    backend = PyMuPDFBackend()
    model = backend.open(sample_pdf)
    obj = model.pages[0].text_objects[0]
    backend.replace_text(0, obj.id, "Saved over source")
    backend.save_atomic()
    backend.close()
    with fitz.open(sample_pdf) as check:
        assert "Saved over source" in check[0].get_text()
