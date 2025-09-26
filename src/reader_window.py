"""
Reader Window for ReadFlow
Fullscreen PDF reader with focus timer, highlights, and navigation.
"""

import sys
from pathlib import Path
from datetime import datetime, timedelta

# Import GUI framework
try:
    from PySide6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                                   QPushButton, QLabel, QScrollArea, QDialog,
                                   QTextEdit, QLineEdit, QSpinBox, QSlider,
                                   QFrame, QSplitter, QMessageBox, QFileDialog,
                                   QProgressBar, QApplication)
    from PySide6.QtCore import Qt, QTimer, Signal, QThread, QPropertyAnimation, QEasingCurve
    from PySide6.QtGui import QPixmap, QFont, QAction, QKeySequence, QPalette
    pyqtSignal = Signal  # Alias for compatibility
except ImportError:
    from PyQt6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                                 QPushButton, QLabel, QScrollArea, QDialog,
                                 QTextEdit, QLineEdit, QSpinBox, QSlider,
                                 QFrame, QSplitter, QMessageBox, QFileDialog,
                                 QProgressBar, QApplication)
    from PyQt6.QtCore import Qt, QTimer, pyqtSignal, QThread, QPropertyAnimation, QEasingCurve
    from PyQt6.QtGui import QPixmap, QFont, QAction, QKeySequence, QPalette

from .pdf_manager import PDFManager
from .database_manager import DatabaseManager
from .focus_timer import FocusTimer


class PageTextPanel(QFrame):
    """Panel showing extracted text from current page with highlight functionality."""
    
    highlight_requested = pyqtSignal(str)  # Selected text to highlight
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedWidth(300)
        self.setFrameStyle(QFrame.Shape.StyledPanel)
        
        layout = QVBoxLayout()
        
        # Header
        header = QLabel("Page Text")
        header.setStyleSheet("font-weight: bold; font-size: 14px; padding: 10px;")
        layout.addWidget(header)
        
        # Text display
        self.text_edit = QTextEdit()
        self.text_edit.setReadOnly(True)
        self.text_edit.setStyleSheet("font-family: 'Segoe UI'; font-size: 11px;")
        layout.addWidget(self.text_edit)
        
        # Highlight button
        self.highlight_button = QPushButton("💡 Save Highlight")
        self.highlight_button.setStyleSheet("""
            QPushButton {
                background-color: #ffd700;
                border: none;
                padding: 8px;
                border-radius: 4px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #ffed4e;
            }
            QPushButton:disabled {
                background-color: #cccccc;
                color: #666666;
            }
        """)
        self.highlight_button.clicked.connect(self.save_highlight)
        self.highlight_button.setEnabled(False)
        layout.addWidget(self.highlight_button)
        
        # Connect text selection
        self.text_edit.selectionChanged.connect(self.on_selection_changed)
        
        self.setLayout(layout)
    
    def set_text(self, text: str):
        """Set the text content."""
        self.text_edit.setPlainText(text)
    
    def on_selection_changed(self):
        """Handle text selection changes."""
        has_selection = bool(self.text_edit.textCursor().selectedText().strip())
        self.highlight_button.setEnabled(has_selection)
    
    def save_highlight(self):
        """Emit signal to save selected text as highlight."""
        selected_text = self.text_edit.textCursor().selectedText().strip()
        if selected_text:
            self.highlight_requested.emit(selected_text)


class WhyModal(QDialog):
    """Modal to show the user's "why" before starting a reading session."""
    
    def __init__(self, why_text: str, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Why You're Reading This Book")
        self.setModal(True)
        self.setFixedSize(400, 200)
        
        # Remove window frame for a cleaner look
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Dialog)
        
        # Styling
        self.setStyleSheet("""
            QDialog {
                background-color: rgba(74, 144, 226, 0.95);
                border-radius: 10px;
            }
            QLabel {
                color: white;
                font-size: 14px;
                padding: 20px;
            }
        """)
        
        layout = QVBoxLayout()
        
        # Title
        title = QLabel("Remember why you started:")
        title.setStyleSheet("font-size: 16px; font-weight: bold; text-align: center;")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)
        
        # Why text
        why_label = QLabel(why_text or "Expand your knowledge and grow as a person.")
        why_label.setWordWrap(True)
        why_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        why_label.setStyleSheet("font-size: 14px; font-style: italic;")
        layout.addWidget(why_label)
        
        self.setLayout(layout)
        
        # Auto-close after 4 seconds
        QTimer.singleShot(4000, self.close)


class ReaderWindow(QMainWindow):
    """Main reader window with PDF display and controls."""
    
    def __init__(self, book_data: dict, db_manager: DatabaseManager, parent=None):
        super().__init__(parent)
        self.book_data = book_data
        self.db_manager = db_manager
        self.pdf_manager = PDFManager()
        self.current_page = book_data["current_page"]
        self.zoom_level = 1.5  # Start with 150% zoom for better readability
        self.quality_level = "ultra"  # Start with ultra quality rendering
        self.is_fullscreen = False
        self.session_start_time = None
        self.total_session_seconds = 0
        
        # UI elements
        self.page_label = None
        self.page_text_panel = None
        self.toolbar = None
        self.focus_timer = None
        
        self.setWindowTitle(f"ReadFlow - {book_data['title']}")
        self.setMinimumSize(1000, 700)
        self.resize(1400, 900)  # Larger default size for better page visibility
        
        # Load PDF
        pdf_path = Path(book_data["stored_path"])
        if not self.pdf_manager.open_pdf(pdf_path):
            QMessageBox.critical(self, "Error", f"Could not open PDF: {pdf_path}")
            self.close()
            return
        
        self.setup_ui()
        self.setup_shortcuts()
        self.load_current_page()
        
        # Show "why" modal
        if book_data.get("why"):
            self.show_why_modal()
    
    def setup_ui(self):
        """Set up the user interface."""
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Main layout
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        
        # Toolbar (initially visible)
        self.create_toolbar()
        main_layout.addWidget(self.toolbar)
        
        # Content area
        content_layout = QHBoxLayout()
        content_layout.setContentsMargins(0, 0, 0, 0)
        
        # PDF display area
        self.scroll_area = QScrollArea()
        self.scroll_area.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.scroll_area.setStyleSheet("background-color: #f5f5dc;")  # Cream background
        
        self.page_label = QLabel()
        self.page_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.page_label.setStyleSheet("background-color: white; border: 1px solid #ccc; margin: 10px;")
        self.page_label.setMinimumSize(600, 800)  # Minimum size for better visibility
        self.scroll_area.setWidget(self.page_label)
        
        content_layout.addWidget(self.scroll_area, 1)
        
        # Page text panel (initially hidden)
        self.page_text_panel = PageTextPanel()
        self.page_text_panel.setVisible(False)
        self.page_text_panel.highlight_requested.connect(self.save_highlight)
        content_layout.addWidget(self.page_text_panel)
        
        main_layout.addLayout(content_layout, 1)
        
        # Focus timer
        self.focus_timer = FocusTimer(self.db_manager, self)
        self.focus_timer.session_started.connect(self.on_session_started)
        self.focus_timer.session_ended.connect(self.on_session_ended)
        
        # Status bar
        self.statusBar().showMessage(f"Page {self.current_page} of {self.book_data['pages']}")
    
    def create_toolbar(self):
        """Create the toolbar with navigation and controls."""
        self.toolbar = QFrame()
        self.toolbar.setFrameStyle(QFrame.Shape.StyledPanel)
        self.toolbar.setStyleSheet("""
            QFrame {
                background-color: palette(window);
                border-bottom: 1px solid palette(mid);
            }
            QPushButton {
                padding: 8px 12px;
                margin: 2px;
                border: 1px solid palette(mid);
                border-radius: 4px;
                background-color: palette(button);
                color: palette(button-text);
                font-weight: 500;
            }
            QPushButton:hover {
                background-color: palette(light);
                border-color: #4a90e2;
            }
            QPushButton:pressed {
                background-color: palette(midlight);
            }
            QLabel {
                color: palette(window-text);
            }
            QSpinBox {
                background-color: palette(base);
                color: palette(text);
                border: 1px solid palette(mid);
                border-radius: 3px;
                padding: 4px;
            }
        """)
        
        layout = QHBoxLayout(self.toolbar)
        
        # Back to library
        back_button = QPushButton("← Library")
        back_button.clicked.connect(self.close)
        layout.addWidget(back_button)
        
        layout.addStretch()
        
        # Navigation
        prev_button = QPushButton("◀ Previous")
        prev_button.clicked.connect(self.previous_page)
        layout.addWidget(prev_button)
        
        # Page input
        self.page_input = QSpinBox()
        self.page_input.setRange(1, self.book_data["pages"])
        self.page_input.setValue(self.current_page)
        self.page_input.valueChanged.connect(self.go_to_page)
        layout.addWidget(self.page_input)
        
        page_total_label = QLabel(f"of {self.book_data['pages']}")
        layout.addWidget(page_total_label)
        
        next_button = QPushButton("Next ▶")
        next_button.clicked.connect(self.next_page)
        layout.addWidget(next_button)
        
        layout.addStretch()
        
        # Zoom controls
        zoom_out_button = QPushButton("🔍-")
        zoom_out_button.clicked.connect(self.zoom_out)
        layout.addWidget(zoom_out_button)
        
        zoom_label = QLabel("100%")
        self.zoom_label = zoom_label
        layout.addWidget(zoom_label)
        
        zoom_in_button = QPushButton("🔍+")
        zoom_in_button.clicked.connect(self.zoom_in)
        layout.addWidget(zoom_in_button)
        
        # Page text toggle
        text_button = QPushButton("📄 Page Text")
        text_button.setCheckable(True)
        text_button.clicked.connect(self.toggle_page_text)
        layout.addWidget(text_button)
        
        # Focus timer
        timer_button = QPushButton("⏱️ Focus Timer")
        timer_button.clicked.connect(self.toggle_focus_timer)
        layout.addWidget(timer_button)
        
        # Fullscreen toggle
        fullscreen_button = QPushButton("⛶ Fullscreen")
        fullscreen_button.clicked.connect(self.toggle_fullscreen)
        layout.addWidget(fullscreen_button)
        
        # Quality cycle button
        self.quality_button = QPushButton("🔍 UQ")
        self.quality_button.setToolTip("Cycle Quality: Ultra → High → Standard")
        self.quality_button.clicked.connect(self.cycle_quality)
        layout.addWidget(self.quality_button)
        
        # Export highlights
        export_button = QPushButton("📤 Export")
        export_button.clicked.connect(self.export_highlights)
        layout.addWidget(export_button)
    
    def setup_shortcuts(self):
        """Set up keyboard shortcuts."""
        # Page navigation
        left_action = QAction(self)
        left_action.setShortcut(QKeySequence(Qt.Key.Key_Left))
        left_action.triggered.connect(self.previous_page)
        self.addAction(left_action)
        
        right_action = QAction(self)
        right_action.setShortcut(QKeySequence(Qt.Key.Key_Right))
        right_action.triggered.connect(self.next_page)
        self.addAction(right_action)
        
        # Focus timer toggle
        space_action = QAction(self)
        space_action.setShortcut(QKeySequence(Qt.Key.Key_Space))
        space_action.triggered.connect(self.toggle_focus_timer)
        self.addAction(space_action)
        
        # Escape to exit fullscreen
        escape_action = QAction(self)
        escape_action.setShortcut(QKeySequence(Qt.Key.Key_Escape))
        escape_action.triggered.connect(self.exit_fullscreen)
        self.addAction(escape_action)
    
    def show_why_modal(self):
        """Show the why modal before starting reading."""
        modal = WhyModal(self.book_data.get("why", ""), self)
        modal.show()
    
    def load_current_page(self):
        """Load and display the current page."""
        page_data = self.pdf_manager.render_page(self.current_page, self.zoom_level, quality_level=self.quality_level)
        if page_data:
            pixmap = QPixmap()
            pixmap.loadFromData(page_data)
            
            # Scale pixmap to fit better in the scroll area while maintaining aspect ratio
            scroll_size = self.scroll_area.size()
            available_width = scroll_size.width() - 40  # Account for margins and scrollbars
            available_height = scroll_size.height() - 40
            
            # Only scale down if the image is larger than available space
            if pixmap.width() > available_width or pixmap.height() > available_height:
                # Use the highest quality scaling available
                scaled_pixmap = pixmap.scaled(
                    available_width, available_height,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation  # Best quality scaling
                )
                self.page_label.setPixmap(scaled_pixmap)
            else:
                # For ultra quality, ensure we're not scaling unnecessarily
                self.page_label.setPixmap(pixmap)
            
            # Resize label to fit content
            self.page_label.adjustSize()
            
            # Update page text if panel is visible
            if self.page_text_panel.isVisible():
                text = self.pdf_manager.get_page_text(self.current_page)
                self.page_text_panel.set_text(text)
        
        # Update UI
        self.page_input.setValue(self.current_page)
        self.statusBar().showMessage(f"Page {self.current_page} of {self.book_data['pages']}")
        
        # Save progress
        self.save_progress()
    
    def previous_page(self):
        """Go to previous page."""
        if self.current_page > 1:
            self.current_page -= 1
            self.load_current_page()
    
    def next_page(self):
        """Go to next page."""
        if self.current_page < self.book_data["pages"]:
            self.current_page += 1
            self.load_current_page()
    
    def go_to_page(self, page_num: int):
        """Go to specific page."""
        if 1 <= page_num <= self.book_data["pages"]:
            self.current_page = page_num
            self.load_current_page()
    
    def zoom_in(self):
        """Increase zoom level."""
        self.zoom_level = min(3.0, self.zoom_level + 0.25)
        self.update_zoom()
    
    def zoom_out(self):
        """Decrease zoom level."""
        self.zoom_level = max(0.5, self.zoom_level - 0.25)
        self.update_zoom()
    
    def update_zoom(self):
        """Update zoom display."""
        self.zoom_label.setText(f"{int(self.zoom_level * 100)}%")
        self.load_current_page()
    
    def toggle_page_text(self, checked: bool):
        """Toggle page text panel visibility."""
        self.page_text_panel.setVisible(checked)
        if checked:
            text = self.pdf_manager.get_page_text(self.current_page)
            self.page_text_panel.set_text(text)
    
    def toggle_focus_timer(self):
        """Toggle focus timer on/off."""
        if self.focus_timer.is_running():
            self.focus_timer.stop_session()
        else:
            self.focus_timer.start_session(self.book_data["id"])
    
    def toggle_fullscreen(self):
        """Toggle fullscreen mode."""
        if self.is_fullscreen:
            self.exit_fullscreen()
        else:
            self.enter_fullscreen()
    
    def cycle_quality(self):
        """Cycle through quality levels: Ultra → High → Standard → Ultra."""
        quality_cycle = {"ultra": "high", "high": "standard", "standard": "ultra"}
        self.quality_level = quality_cycle[self.quality_level]
        
        # Update button text and tooltip
        quality_labels = {"ultra": "UQ", "high": "HQ", "standard": "SQ"}
        quality_names = {"ultra": "Ultra Quality (216 DPI)", "high": "High Quality (180 DPI)", "standard": "Standard Quality (108 DPI)"}
        
        self.quality_button.setText(f"🔍 {quality_labels[self.quality_level]}")
        self.quality_button.setToolTip(f"Current: {quality_names[self.quality_level]}\nClick to cycle quality")
        
        # Reload current page with new quality setting
        self.load_current_page()
        
        # Show status message
        self.statusBar().showMessage(f"Switched to {quality_names[self.quality_level]}", 3000)
    
    def enter_fullscreen(self):
        """Enter fullscreen mode."""
        self.is_fullscreen = True
        self.showFullScreen()
        self.toolbar.setVisible(False)
        
        # Hide toolbar, show on hover
        self.setMouseTracking(True)
    
    def exit_fullscreen(self):
        """Exit fullscreen mode."""
        if self.is_fullscreen:
            self.is_fullscreen = False
            self.showNormal()
            self.toolbar.setVisible(True)
            self.setMouseTracking(False)
    
    def mouseMoveEvent(self, event):
        """Show toolbar on mouse hover in fullscreen."""
        if self.is_fullscreen:
            if event.pos().y() < 50:  # Top 50 pixels
                self.toolbar.setVisible(True)
            else:
                self.toolbar.setVisible(False)
        super().mouseMoveEvent(event)
    
    def save_highlight(self, text: str):
        """Save selected text as a highlight."""
        if text.strip():
            self.db_manager.add_highlight(self.book_data["id"], self.current_page, text)
            QMessageBox.information(self, "Highlight Saved", "Text saved as highlight!")
    
    def export_highlights(self):
        """Export highlights and notes to a text file."""
        export_text = self.db_manager.export_book_data(self.book_data["id"])
        
        if not export_text.strip():
            QMessageBox.information(self, "No Data", "No highlights or notes to export.")
            return
        
        # Save file dialog
        filename = f"{self.book_data['title']}_highlights.txt"
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Export Highlights", filename, "Text Files (*.txt)"
        )
        
        if file_path:
            try:
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(export_text)
                QMessageBox.information(self, "Export Success", f"Highlights exported to {file_path}")
            except Exception as e:
                QMessageBox.critical(self, "Export Error", f"Could not save file: {e}")
    
    def on_session_started(self):
        """Handle focus session start."""
        self.session_start_time = datetime.now()
        self.statusBar().showMessage("Focus session started! 🎯")
    
    def on_session_ended(self, session_seconds: int):
        """Handle focus session end."""
        self.total_session_seconds += session_seconds
        self.statusBar().showMessage(f"Session completed! +{session_seconds//60} XP earned")
        
        # Update reading progress
        self.db_manager.update_reading_progress(
            self.book_data["id"], 
            self.current_page, 
            session_seconds
        )
    
    def save_progress(self):
        """Save current reading progress."""
        # Update book data
        self.book_data["current_page"] = self.current_page
        self.db_manager.update_book(self.book_data["id"], {
            "current_page": self.current_page,
            "last_read_at": datetime.now().isoformat()
        })
    
    def resizeEvent(self, event):
        """Handle window resize to adjust page display."""
        super().resizeEvent(event)
        # Reload current page to adjust to new window size
        if hasattr(self, 'page_label') and self.page_label:
            QTimer.singleShot(100, self.load_current_page)  # Small delay to ensure resize is complete
    
    def closeEvent(self, event):
        """Handle window close."""
        # Stop any running timer
        if self.focus_timer and self.focus_timer.is_running():
            self.focus_timer.stop_session()
        
        # Save final progress
        self.save_progress()
        
        # Close PDF
        if self.pdf_manager:
            self.pdf_manager.close_pdf()
        
        event.accept()
