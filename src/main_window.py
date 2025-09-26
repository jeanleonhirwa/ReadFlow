"""
Main Window for ReadFlow
Contains the library view, book management, and navigation to reader.
"""

import sys
from pathlib import Path
from datetime import datetime

# Import GUI framework
try:
    from PySide6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                                   QPushButton, QLabel, QListWidget, QListWidgetItem,
                                   QFileDialog, QMessageBox, QProgressBar, QDialog,
                                   QTextEdit, QLineEdit, QSplitter, QFrame, QScrollArea,
                                   QGridLayout, QSizePolicy)
    from PySide6.QtCore import Qt, QThread, Signal, QTimer, QSize
    from PySide6.QtGui import QPixmap, QFont, QDragEnterEvent, QDropEvent, QAction, QKeySequence
    pyqtSignal = Signal  # Alias for compatibility
except ImportError:
    from PyQt6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                                 QPushButton, QLabel, QListWidget, QListWidgetItem,
                                 QFileDialog, QMessageBox, QProgressBar, QDialog,
                                 QTextEdit, QLineEdit, QSplitter, QFrame, QScrollArea,
                                 QGridLayout, QSizePolicy)
    from PyQt6.QtCore import Qt, QThread, pyqtSignal, QTimer, QSize
    from PyQt6.QtGui import QPixmap, QFont, QDragEnterEvent, QDropEvent, QAction, QKeySequence

from .database_manager import DatabaseManager
from .pdf_manager import PDFManager
from .reader_window import ReaderWindow


class ImportWorker(QThread):
    """Worker thread for importing PDFs without blocking the UI."""
    
    progress = pyqtSignal(str)  # Progress message
    finished = pyqtSignal(str)  # Book ID when done
    error = pyqtSignal(str)     # Error message
    
    def __init__(self, pdf_path: Path, db_manager: DatabaseManager, why: str = ""):
        super().__init__()
        self.pdf_path = pdf_path
        self.db_manager = db_manager
        self.why = why
    
    def run(self):
        """Import PDF in background thread."""
        try:
            self.progress.emit("Opening PDF...")
            
            # Check if PDF is valid
            pdf_manager = PDFManager()
            if not pdf_manager.open_pdf(self.pdf_path):
                self.error.emit("Could not open PDF file")
                return
            
            self.progress.emit("Reading metadata...")
            
            # Get metadata
            title, author = pdf_manager.get_metadata()
            pages = pdf_manager.get_page_count()
            
            # Add to database
            book_id = self.db_manager.add_book(
                self.pdf_path, title, author, pages, self.why
            )
            
            self.progress.emit("Copying PDF...")
            
            # Copy PDF to library
            stored_path = Path(self.db_manager.books_dir) / f"{book_id}.pdf"
            if not pdf_manager.copy_pdf(self.pdf_path, stored_path):
                self.error.emit("Could not copy PDF to library")
                return
            
            self.progress.emit("Generating thumbnail...")
            
            # Generate thumbnail
            thumbnail_path = Path(self.db_manager.books_dir) / f"{book_id}.png"
            pdf_manager.generate_thumbnail(thumbnail_path)
            
            pdf_manager.close_pdf()
            
            self.finished.emit(book_id)
            
        except Exception as e:
            self.error.emit(f"Error importing PDF: {str(e)}")


class WhyDialog(QDialog):
    """Dialog to ask user why they want to read a book."""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Why do you want to read this book?")
        self.setModal(True)
        self.resize(400, 200)
        
        layout = QVBoxLayout()
        
        # Instructions
        label = QLabel("Enter a short reason why you want to read this book.\n"
                      "This will be shown before each reading session to keep you motivated.")
        label.setWordWrap(True)
        layout.addWidget(label)
        
        # Text input
        self.text_edit = QTextEdit()
        self.text_edit.setPlaceholderText("Example: Learn about machine learning algorithms")
        layout.addWidget(self.text_edit)
        
        # Buttons
        button_layout = QHBoxLayout()
        
        self.ok_button = QPushButton("Add Book")
        self.ok_button.clicked.connect(self.accept)
        
        self.cancel_button = QPushButton("Cancel")
        self.cancel_button.clicked.connect(self.reject)
        
        button_layout.addWidget(self.cancel_button)
        button_layout.addWidget(self.ok_button)
        
        layout.addLayout(button_layout)
        self.setLayout(layout)
    
    def get_why_text(self) -> str:
        """Get the why text from the dialog."""
        return self.text_edit.toPlainText().strip()


class BookWidget(QFrame):
    """Widget to display a single book in the library."""
    
    def __init__(self, book_data: dict, main_window, parent=None):
        super().__init__(parent)
        self.book_data = book_data
        self.main_window = main_window  # Reference to main window
        self.setFrameStyle(QFrame.Shape.Box)
        self.setFixedSize(120, 180)
        self.setStyleSheet("""
            BookWidget {
                border: 1px solid palette(mid);
                border-radius: 5px;
                background-color: palette(base);
            }
            BookWidget:hover {
                border: 2px solid #4a90e2;
                background-color: palette(alternate-base);
            }
        """)
        
        layout = QVBoxLayout()
        layout.setContentsMargins(5, 5, 5, 5)
        
        # Thumbnail
        self.thumbnail_label = QLabel()
        self.thumbnail_label.setFixedSize(100, 140)
        self.thumbnail_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.thumbnail_label.setStyleSheet("border: 1px solid #ddd;")
        
        # Load thumbnail if exists
        thumbnail_path = Path(book_data["thumbnail_path"])
        if thumbnail_path.exists():
            pixmap = QPixmap(str(thumbnail_path))
            scaled_pixmap = pixmap.scaled(100, 140, Qt.AspectRatioMode.KeepAspectRatio, 
                                        Qt.TransformationMode.SmoothTransformation)
            self.thumbnail_label.setPixmap(scaled_pixmap)
        else:
            self.thumbnail_label.setText("No\nThumbnail")
            self.thumbnail_label.setStyleSheet("border: 1px solid palette(mid); color: palette(dark); background-color: palette(alternate-base);")
        
        layout.addWidget(self.thumbnail_label)
        
        # Title (truncated)
        title = book_data["title"]
        if len(title) > 20:
            title = title[:17] + "..."
        
        title_label = QLabel(title)
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_label.setWordWrap(True)
        title_label.setStyleSheet("font-weight: bold; font-size: 10px;")
        layout.addWidget(title_label)
        
        # Progress
        progress = int((book_data["current_page"] / max(book_data["pages"], 1)) * 100)
        progress_label = QLabel(f"{progress}%")
        progress_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        progress_label.setStyleSheet("font-size: 9px; color: palette(dark);")
        layout.addWidget(progress_label)
        
        self.setLayout(layout)
    
    def mouseDoubleClickEvent(self, event):
        """Handle double click to open book."""
        if self.main_window:
            self.main_window.open_book(self.book_data["id"])


class MainWindow(QMainWindow):
    """Main application window with library view."""
    
    def __init__(self, db_manager: DatabaseManager):
        super().__init__()
        self.db_manager = db_manager
        self.pdf_manager = PDFManager()
        self.reader_window = None
        self.import_worker = None
        
        self.setWindowTitle("ReadFlow - Your Personal Reading Library")
        self.setMinimumSize(800, 600)
        self.resize(1000, 700)
        
        # Enable drag and drop
        self.setAcceptDrops(True)
        
        self.setup_ui()
        self.setup_shortcuts()
        self.load_books()
    
    def setup_ui(self):
        """Set up the user interface."""
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Set minimal styling that respects system theme
        self.setStyleSheet("""
            QLineEdit {
                border: 1px solid palette(mid);
                border-radius: 4px;
                padding: 6px;
            }
            QListWidget {
                border: 1px solid palette(mid);
                border-radius: 4px;
            }
            QListWidget::item {
                padding: 8px;
                border-bottom: 1px solid palette(midlight);
            }
            QListWidget::item:selected {
                background-color: palette(highlight);
                color: palette(highlighted-text);
            }
            QListWidget::item:hover {
                background-color: palette(alternate-base);
            }
        """)
        
        # Main layout
        main_layout = QHBoxLayout(central_widget)
        
        # Left panel - Library
        left_panel = QFrame()
        left_panel.setFrameStyle(QFrame.Shape.StyledPanel)
        left_panel.setFixedWidth(300)
        left_layout = QVBoxLayout(left_panel)
        
        # Library header
        library_label = QLabel("Library")
        library_label.setStyleSheet("font-size: 16px; font-weight: bold; padding: 10px;")
        left_layout.addWidget(library_label)
        
        # Search box
        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText("Search books...")
        self.search_box.textChanged.connect(self.filter_books)
        left_layout.addWidget(self.search_box)
        
        # Books list
        self.books_list = QListWidget()
        self.books_list.itemDoubleClicked.connect(self.on_book_double_clicked)
        left_layout.addWidget(self.books_list)
        
        # XP and streak display
        self.stats_label = QLabel("XP: 0 | Streak: 0 days")
        self.stats_label.setStyleSheet("padding: 10px; background-color: palette(alternate-base); border-radius: 5px; font-weight: 500;")
        left_layout.addWidget(self.stats_label)
        
        main_layout.addWidget(left_panel)
        
        # Right panel - Details and actions
        right_panel = QFrame()
        right_panel.setFrameStyle(QFrame.Shape.StyledPanel)
        right_layout = QVBoxLayout(right_panel)
        
        # Action buttons
        button_layout = QHBoxLayout()
        
        self.read_now_button = QPushButton("📖 Read Now")
        self.read_now_button.setStyleSheet("""
            QPushButton {
                font-size: 16px;
                font-weight: bold;
                padding: 15px 30px;
                background-color: #4a90e2;
                color: white;
                border: none;
                border-radius: 8px;
            }
            QPushButton:hover {
                background-color: #357abd;
            }
            QPushButton:disabled {
                background-color: #cccccc;
                color: #666666;
            }
        """)
        self.read_now_button.clicked.connect(self.read_now)
        self.read_now_button.setEnabled(False)
        
        self.add_book_button = QPushButton("➕ Add Book")
        self.add_book_button.setStyleSheet("""
            QPushButton {
                font-size: 14px;
                padding: 10px 20px;
                background-color: #5cb85c;
                color: white;
                border: none;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #449d44;
            }
        """)
        self.add_book_button.clicked.connect(self.add_book)
        
        button_layout.addWidget(self.read_now_button)
        button_layout.addWidget(self.add_book_button)
        button_layout.addStretch()
        
        right_layout.addLayout(button_layout)
        
        # Book details area
        self.details_area = QScrollArea()
        self.details_widget = QWidget()
        self.details_layout = QGridLayout(self.details_widget)
        self.details_area.setWidget(self.details_widget)
        self.details_area.setWidgetResizable(True)
        
        right_layout.addWidget(self.details_area)
        
        # Progress bar for imports
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        right_layout.addWidget(self.progress_bar)
        
        self.progress_label = QLabel()
        self.progress_label.setVisible(False)
        right_layout.addWidget(self.progress_label)
        
        main_layout.addWidget(right_panel, 1)
    
    def setup_shortcuts(self):
        """Set up keyboard shortcuts."""
        # Ctrl+O to add book
        add_book_action = QAction(self)
        add_book_action.setShortcut(QKeySequence("Ctrl+O"))
        add_book_action.triggered.connect(self.add_book)
        self.addAction(add_book_action)
        
        # Ctrl+Q to quit
        quit_action = QAction(self)
        quit_action.setShortcut(QKeySequence("Ctrl+Q"))
        quit_action.triggered.connect(self.close)
        self.addAction(quit_action)
    
    def load_books(self):
        """Load books from database and display in library."""
        books = self.db_manager.get_all_books()
        self.books_list.clear()
        
        # Clear details area
        for i in reversed(range(self.details_layout.count())):
            self.details_layout.itemAt(i).widget().setParent(None)
        
        total_xp = 0
        max_streak = 0
        
        for book_id, book_data in books.items():
            # Add to list
            item = QListWidgetItem(f"{book_data['title']} ({book_data['current_page']}/{book_data['pages']})")
            item.setData(Qt.ItemDataRole.UserRole, book_id)
            self.books_list.addItem(item)
            
            # Add to grid view
            book_widget = BookWidget(book_data, self, self.details_widget)
            row = len(books) // 4
            col = len(books) % 4
            self.details_layout.addWidget(book_widget, row, col)
            
            # Update stats
            total_xp += book_data.get('xp', 0)
            max_streak = max(max_streak, book_data.get('streak_days', 0))
        
        # Update stats display
        self.stats_label.setText(f"Total XP: {total_xp} | Best Streak: {max_streak} days")
        
        # Enable Read Now button if there are books
        settings = self.db_manager.get_settings()
        last_book_id = settings.get('last_opened_book', '')
        # Enable if there are books (either last book exists or just any book)
        self.read_now_button.setEnabled(bool(books))
    
    def filter_books(self, text: str):
        """Filter books based on search text."""
        for i in range(self.books_list.count()):
            item = self.books_list.item(i)
            item.setHidden(text.lower() not in item.text().lower())
    
    def add_book(self):
        """Add a new book to the library."""
        file_path, _ = QFileDialog.getOpenFileName(
            self, 
            "Select PDF Book", 
            str(Path.home()), 
            "PDF Files (*.pdf)"
        )
        
        if file_path:
            self.import_pdf(Path(file_path))
    
    def import_pdf(self, pdf_path: Path):
        """Import a PDF file to the library."""
        # Check if file is valid PDF
        if not PDFManager.is_valid_pdf(pdf_path):
            QMessageBox.warning(self, "Invalid File", "The selected file is not a valid PDF.")
            return
        
        # Ask for "why" reason
        why_dialog = WhyDialog(self)
        if why_dialog.exec() != QDialog.DialogCode.Accepted:
            return
        
        why_text = why_dialog.get_why_text()
        
        # Start import in background
        self.progress_bar.setVisible(True)
        self.progress_label.setVisible(True)
        self.progress_bar.setRange(0, 0)  # Indeterminate progress
        
        self.import_worker = ImportWorker(pdf_path, self.db_manager, why_text)
        self.import_worker.progress.connect(self.on_import_progress)
        self.import_worker.finished.connect(self.on_import_finished)
        self.import_worker.error.connect(self.on_import_error)
        self.import_worker.start()
    
    def on_import_progress(self, message: str):
        """Handle import progress updates."""
        self.progress_label.setText(message)
    
    def on_import_finished(self, book_id: str):
        """Handle successful import completion."""
        self.progress_bar.setVisible(False)
        self.progress_label.setVisible(False)
        
        # Reload books
        self.load_books()
        
        # Show success message
        QMessageBox.information(self, "Success", "Book added to library successfully!")
    
    def on_import_error(self, error_message: str):
        """Handle import errors."""
        self.progress_bar.setVisible(False)
        self.progress_label.setVisible(False)
        
        QMessageBox.critical(self, "Import Error", error_message)
    
    def on_book_double_clicked(self, item: QListWidgetItem):
        """Handle double click on book in list."""
        book_id = item.data(Qt.ItemDataRole.UserRole)
        self.open_book(book_id)
    
    def open_book(self, book_id: str):
        """Open a book in the reader."""
        book_data = self.db_manager.get_book(book_id)
        if not book_data:
            QMessageBox.warning(self, "Error", "Book not found in database.")
            return
        
        # Check if PDF file exists
        pdf_path = Path(book_data["stored_path"])
        if not pdf_path.exists():
            QMessageBox.warning(self, "Error", f"PDF file not found: {pdf_path}")
            return
        
        # Create and show reader window
        if self.reader_window:
            self.reader_window.close()
        
        self.reader_window = ReaderWindow(book_data, self.db_manager, self)
        self.reader_window.show()
        
        # Update last opened book
        self.db_manager.update_settings({"last_opened_book": book_id})
    
    def read_now(self):
        """Open the last read book or first available book."""
        settings = self.db_manager.get_settings()
        last_book_id = settings.get('last_opened_book', '')
        
        # Try to open last book first
        if last_book_id:
            book = self.db_manager.get_book(last_book_id)
            if book:
                self.open_book(last_book_id)
                return
        
        # If no last book or it doesn't exist, open first available book
        books = self.db_manager.get_all_books()
        if books:
            first_book_id = next(iter(books.keys()))
            self.open_book(first_book_id)
        else:
            QMessageBox.information(self, "No Book", "No books in library. Add a book first!")
    
    def dragEnterEvent(self, event: QDragEnterEvent):
        """Handle drag enter events."""
        if event.mimeData().hasUrls():
            # Check if any URL is a PDF file
            for url in event.mimeData().urls():
                if url.toLocalFile().lower().endswith('.pdf'):
                    event.acceptProposedAction()
                    return
        event.ignore()
    
    def dropEvent(self, event: QDropEvent):
        """Handle drop events."""
        for url in event.mimeData().urls():
            file_path = Path(url.toLocalFile())
            if file_path.suffix.lower() == '.pdf':
                self.import_pdf(file_path)
                break  # Import only the first PDF
        
        event.acceptProposedAction()
    
    def closeEvent(self, event):
        """Handle window close event."""
        if self.reader_window:
            self.reader_window.close()
        
        if self.import_worker and self.import_worker.isRunning():
            self.import_worker.terminate()
            self.import_worker.wait()
        
        event.accept()
