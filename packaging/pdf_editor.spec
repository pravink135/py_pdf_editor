# PyInstaller Windows entry point.
from pathlib import Path

root = Path(SPECPATH).parent.parent
block_cipher = None

a = Analysis(
    [str(root / "src" / "pdf_editor" / "main.py")],
    pathex=[str(root / "src")],
    binaries=[],
    datas=[],
    hiddenimports=["fitz", "PySide6.QtSvg", "PySide6.QtNetwork"],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["tkinter", "pytest"],
    noarchive=False,
)
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name="LocalPdfEditor",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
)
