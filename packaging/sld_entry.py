"""Einstiegspunkt für die mit PyInstaller gebaute Programmdatei (sld.exe)."""

import sys

from sld.cli import main

if __name__ == "__main__":
    sys.exit(main())
