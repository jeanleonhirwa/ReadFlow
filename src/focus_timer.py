"""
Focus Timer for ReadFlow
Pomodoro-style timer for focused reading sessions.
"""

import sys
from datetime import datetime, timedelta

# Import GUI framework
try:
    from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton, 
                                   QLabel, QProgressBar, QDialog, QFrame)
    from PySide6.QtCore import Qt, QTimer, Signal, QPropertyAnimation, QEasingCurve
    from PySide6.QtGui import QFont, QPalette
    pyqtSignal = Signal  # Alias for compatibility
except ImportError:
    from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton, 
                                 QLabel, QProgressBar, QDialog, QFrame)
    from PyQt6.QtCore import Qt, QTimer, pyqtSignal, QPropertyAnimation, QEasingCurve
    from PyQt6.QtGui import QFont, QPalette

from .database_manager import DatabaseManager


class TimerWidget(QFrame):
    """Floating timer widget that appears during focus sessions."""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(120, 120)
        self.setFrameStyle(QFrame.Shape.Box)
        self.setStyleSheet("""
            QFrame {
                background-color: rgba(74, 144, 226, 0.9);
                border-radius: 60px;
                border: 3px solid white;
            }
            QLabel {
                color: white;
                font-weight: bold;
            }
        """)
        
        layout = QVBoxLayout()
        layout.setContentsMargins(10, 10, 10, 10)
        
        # Time display
        self.time_label = QLabel("25:00")
        self.time_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.time_label.setStyleSheet("font-size: 16px;")
        layout.addWidget(self.time_label)
        
        # Progress indicator
        self.progress_label = QLabel("Focus")
        self.progress_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.progress_label.setStyleSheet("font-size: 10px;")
        layout.addWidget(self.progress_label)
        
        self.setLayout(layout)
        
        # Position in bottom right corner
        if parent:
            self.move(parent.width() - 140, parent.height() - 140)
    
    def update_time(self, minutes: int, seconds: int, is_break: bool = False):
        """Update the displayed time."""
        self.time_label.setText(f"{minutes:02d}:{seconds:02d}")
        self.progress_label.setText("Break" if is_break else "Focus")
        
        # Change color for break time
        if is_break:
            self.setStyleSheet("""
                QFrame {
                    background-color: rgba(92, 184, 92, 0.9);
                    border-radius: 60px;
                    border: 3px solid white;
                }
                QLabel {
                    color: white;
                    font-weight: bold;
                }
            """)
        else:
            self.setStyleSheet("""
                QFrame {
                    background-color: rgba(74, 144, 226, 0.9);
                    border-radius: 60px;
                    border: 3px solid white;
                }
                QLabel {
                    color: white;
                    font-weight: bold;
                }
            """)


class SessionCompleteDialog(QDialog):
    """Dialog shown when a focus session completes."""
    
    def __init__(self, session_type: str, xp_earned: int, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Session Complete!")
        self.setModal(True)
        self.setFixedSize(300, 200)
        
        # Remove window frame for cleaner look
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Dialog)
        
        self.setStyleSheet("""
            QDialog {
                background-color: rgba(92, 184, 92, 0.95);
                border-radius: 10px;
            }
            QLabel {
                color: white;
                font-size: 14px;
                padding: 10px;
            }
            QPushButton {
                background-color: white;
                color: #5cb85c;
                border: none;
                padding: 10px 20px;
                border-radius: 5px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #f0f0f0;
            }
        """)
        
        layout = QVBoxLayout()
        
        # Success message
        title = QLabel(f"🎉 {session_type} Session Complete!")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("font-size: 18px; font-weight: bold;")
        layout.addWidget(title)
        
        # XP earned
        xp_label = QLabel(f"You earned {xp_earned} XP!")
        xp_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        xp_label.setStyleSheet("font-size: 14px;")
        layout.addWidget(xp_label)
        
        # Motivational message
        if session_type == "Focus":
            message = "Great job staying focused! Take a well-deserved break."
        else:
            message = "Break time over! Ready for another focused session?"
        
        msg_label = QLabel(message)
        msg_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        msg_label.setWordWrap(True)
        layout.addWidget(msg_label)
        
        # OK button
        ok_button = QPushButton("Continue")
        ok_button.clicked.connect(self.accept)
        layout.addWidget(ok_button)
        
        self.setLayout(layout)


class FocusTimer(QWidget):
    """Focus timer with Pomodoro technique support."""
    
    session_started = pyqtSignal()
    session_ended = pyqtSignal(int)  # Emits session duration in seconds
    
    def __init__(self, db_manager: DatabaseManager, parent=None):
        super().__init__(parent)
        self.db_manager = db_manager
        self.parent_window = parent
        
        # Timer state
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_timer)
        
        self.is_active = False
        self.is_break_time = False
        self.current_book_id = None
        self.session_start_time = None
        
        # Get settings
        settings = self.db_manager.get_settings()
        self.focus_minutes = settings.get("focus_minutes", 25)
        self.break_minutes = settings.get("break_minutes", 5)
        
        # Timer values
        self.total_seconds = self.focus_minutes * 60
        self.remaining_seconds = self.total_seconds
        
        # UI
        self.timer_widget = None
    
    def start_session(self, book_id: str):
        """Start a new focus session."""
        if self.is_active:
            return
        
        self.current_book_id = book_id
        self.is_active = True
        self.is_break_time = False
        self.session_start_time = datetime.now()
        
        # Reset timer
        self.total_seconds = self.focus_minutes * 60
        self.remaining_seconds = self.total_seconds
        
        # Create and show timer widget
        if self.parent_window:
            self.timer_widget = TimerWidget(self.parent_window)
            self.timer_widget.show()
            self.timer_widget.raise_()
        
        # Start timer
        self.timer.start(1000)  # Update every second
        self.session_started.emit()
    
    def stop_session(self):
        """Stop the current session."""
        if not self.is_active:
            return
        
        # Calculate session duration
        if self.session_start_time:
            session_duration = int((datetime.now() - self.session_start_time).total_seconds())
        else:
            session_duration = self.total_seconds - self.remaining_seconds
        
        # Stop timer
        self.timer.stop()
        self.is_active = False
        
        # Hide timer widget
        if self.timer_widget:
            self.timer_widget.hide()
            self.timer_widget = None
        
        # Emit session ended (only for focus sessions, not breaks)
        if not self.is_break_time and session_duration > 60:  # At least 1 minute
            self.session_ended.emit(session_duration)
    
    def update_timer(self):
        """Update timer display and handle completion."""
        if not self.is_active:
            return
        
        self.remaining_seconds -= 1
        
        # Update display
        minutes = self.remaining_seconds // 60
        seconds = self.remaining_seconds % 60
        
        if self.timer_widget:
            self.timer_widget.update_time(minutes, seconds, self.is_break_time)
        
        # Check if session is complete
        if self.remaining_seconds <= 0:
            self.complete_session()
    
    def complete_session(self):
        """Handle session completion."""
        session_type = "Break" if self.is_break_time else "Focus"
        
        # Calculate XP for focus sessions
        xp_earned = 0
        if not self.is_break_time:
            xp_earned = self.focus_minutes  # 1 XP per minute
            
            # Update reading progress
            if self.current_book_id:
                self.db_manager.update_reading_progress(
                    self.current_book_id, 
                    1,  # Page will be updated by reader window
                    self.total_seconds
                )
        
        # Show completion dialog
        if self.parent_window:
            dialog = SessionCompleteDialog(session_type, xp_earned, self.parent_window)
            dialog.exec()
        
        # Start break or end session
        if not self.is_break_time:
            self.start_break()
        else:
            self.stop_session()
    
    def start_break(self):
        """Start break time after focus session."""
        self.is_break_time = True
        self.total_seconds = self.break_minutes * 60
        self.remaining_seconds = self.total_seconds
        
        # Update timer widget
        if self.timer_widget:
            minutes = self.remaining_seconds // 60
            seconds = self.remaining_seconds % 60
            self.timer_widget.update_time(minutes, seconds, True)
        
        # Continue timer
        # Timer is already running, just continue
    
    def is_running(self) -> bool:
        """Check if timer is currently running."""
        return self.is_active
    
    def get_remaining_time(self) -> tuple:
        """Get remaining time as (minutes, seconds)."""
        minutes = self.remaining_seconds // 60
        seconds = self.remaining_seconds % 60
        return minutes, seconds
