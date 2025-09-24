#!/usr/bin/env python3
"""
ReadFlow - Offline PDF Reading App with Focus Timer
Main entry point for the application.
"""

import sys
import os
from pathlib import Path

# Try to import GUI framework (PySide6 first, then PyQt6)
try:
    from PySide6.QtWidgets import QApplication
    from PySide6.QtCore import Qt
    GUI_FRAMEWORK = "PySide6"
    print("ReadFlow: Using PySide6 for GUI")
except ImportError:
    try:
        from PyQt6.QtWidgets import QApplication
        from PyQt6.QtCore import Qt
        GUI_FRAMEWORK = "PyQt6"
        print("ReadFlow: Using PyQt6 for GUI")
    except ImportError:
        print("ERROR: Neither PySide6 nor PyQt6 is installed.")
        print("Please install one of them: pip install PySide6 or pip install PyQt6")
        sys.exit(1)

from src.main_window import MainWindow
from src.database_manager import DatabaseManager


def main():
    """Main function to start the ReadFlow application."""
    # Create QApplication
    app = QApplication(sys.argv)
    app.setApplicationName("ReadFlow")
    app.setApplicationVersion("1.0.0")
    app.setOrganizationName("ReadFlow")
    
    # Set application icon and style
    app.setStyle('Fusion')  # Modern cross-platform style
    
    # Initialize database
    db_manager = DatabaseManager()
    db_manager.initialize()
    
    # Create and show main window
    main_window = MainWindow(db_manager)
    main_window.show()
    
    # Start the application event loop
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
