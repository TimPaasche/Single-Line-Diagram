# PyInstaller-Spezifikation für sld.exe (eine Datei, Konsolenprogramm).
# Bauen aus dem Repository-Wurzelverzeichnis:  pyinstaller packaging/sld.spec
from PyInstaller.utils.hooks import collect_submodules, copy_metadata

# Komponenten werden zur Laufzeit per pkgutil gefunden -> explizit einpacken
hiddenimports = collect_submodules("sld") + [
    # matplotlib lädt die Ausgabe-Backends erst beim Speichern
    "matplotlib.backends.backend_agg",
    "matplotlib.backends.backend_svg",
    "matplotlib.backends.backend_pdf",
]

a = Analysis(
    ["sld_entry.py"],
    pathex=["../src"],
    hiddenimports=hiddenimports,
    datas=copy_metadata("sld"),  # für sld --version
    excludes=["tkinter", "PyQt5", "PyQt6", "PySide2", "PySide6", "IPython", "pytest"],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    name="sld",
    console=True,
    upx=False,
)
