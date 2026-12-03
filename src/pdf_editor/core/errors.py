"""Domain exceptions presented safely by the UI."""


class PDFEditorError(Exception):
    """Base for expected application errors."""


class PDFOpenError(PDFEditorError):
    pass


class EncryptedPDFError(PDFOpenError):
    pass


class PDFSaveError(PDFEditorError):
    pass


class PDFValidationError(PDFSaveError):
    pass


class UnsupportedPDFError(PDFEditorError):
    pass
