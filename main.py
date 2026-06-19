"""
SecureVault – Application Entry Point
"""

import sys
from pathlib import Path

# Ensure project root is on Python path so relative imports work
sys.path.insert(0, str(Path(__file__).parent))

from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QFont, QIcon
from PyQt6.QtCore import Qt

from gui.main_window import MainWindow
from gui.styles import STYLESHEET


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("SecureVault")
    app.setApplicationVersion("1.0.0")
    app.setOrganizationName("SecureVault")

    # Apply dark theme
    app.setStyleSheet(STYLESHEET)

    # Global font
    font = QFont("Segoe UI", 10)
    font.setHintingPreference(QFont.HintingPreference.PreferFullHinting)
    app.setFont(font)

    window = MainWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
