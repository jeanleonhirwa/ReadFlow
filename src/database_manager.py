"""
Database Manager for ReadFlow
Handles all JSON database operations with atomic writes.
"""

import json
import uuid
import tempfile
from pathlib import Path
from datetime import datetime, timezone
from typing import Dict, List, Optional, Any


class DatabaseManager:
    """Manages the local JSON database for ReadFlow."""
    
    def __init__(self):
        """Initialize database manager with default paths."""
        # Get user home directory and create ReadFlow folder
        self.home_dir = Path.home()
        self.app_dir = self.home_dir / ".readflow"
        self.books_dir = self.app_dir / "books"
        self.db_path = self.app_dir / "db.json"
        
        # Default database structure
        self.default_db = {
            "books": {},
            "settings": {
                "focus_minutes": 25,
                "break_minutes": 5,
                "avg_seconds_per_page": 45,
                "last_opened_book": ""
            }
        }
    
    def initialize(self):
        """Create app directories and initialize database if needed."""
        # Create directories
        self.app_dir.mkdir(exist_ok=True)
        self.books_dir.mkdir(exist_ok=True)
        
        # Create database if it doesn't exist
        if not self.db_path.exists():
            self._save_db(self.default_db)
            print(f"ReadFlow: Created new database at {self.db_path}")
        else:
            print(f"ReadFlow: Using existing database at {self.db_path}")
    
    def _load_db(self) -> Dict[str, Any]:
        """Load database from JSON file."""
        try:
            with open(self.db_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError) as e:
            print(f"ReadFlow: Error loading database: {e}")
            return self.default_db.copy()
    
    def _save_db(self, data: Dict[str, Any]):
        """Save database to JSON file atomically."""
        try:
            # Write to temporary file first
            with tempfile.NamedTemporaryFile(
                mode='w', 
                encoding='utf-8', 
                dir=self.app_dir, 
                delete=False,
                suffix='.tmp'
            ) as temp_file:
                json.dump(data, temp_file, indent=2, ensure_ascii=False)
                temp_path = Path(temp_file.name)
            
            # Atomic move to final location
            temp_path.replace(self.db_path)
            
        except Exception as e:
            print(f"ReadFlow: Error saving database: {e}")
            # Clean up temp file if it exists
            if 'temp_path' in locals() and temp_path.exists():
                temp_path.unlink()
    
    def add_book(self, file_path: Path, title: str = "", author: str = "", 
                 pages: int = 0, why: str = "") -> str:
        """Add a new book to the database and return its ID."""
        book_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc).isoformat()
        
        # Create book record
        book_data = {
            "id": book_id,
            "file_name": file_path.name,
            "stored_path": str(self.books_dir / f"{book_id}.pdf"),
            "thumbnail_path": str(self.books_dir / f"{book_id}.png"),
            "title": title or file_path.stem,
            "author": author,
            "pages": pages,
            "current_page": 1,
            "added_at": now,
            "last_read_at": now,
            "total_read_seconds": 0,
            "xp": 0,
            "streak_days": 0,
            "why": why,
            "highlights": [],
            "notes": []
        }
        
        # Save to database
        db = self._load_db()
        db["books"][book_id] = book_data
        self._save_db(db)
        
        return book_id
    
    def get_book(self, book_id: str) -> Optional[Dict[str, Any]]:
        """Get a book by ID."""
        db = self._load_db()
        return db["books"].get(book_id)
    
    def get_all_books(self) -> Dict[str, Dict[str, Any]]:
        """Get all books from database."""
        db = self._load_db()
        return db["books"]
    
    def update_book(self, book_id: str, updates: Dict[str, Any]):
        """Update book data."""
        db = self._load_db()
        if book_id in db["books"]:
            db["books"][book_id].update(updates)
            self._save_db(db)
    
    def delete_book(self, book_id: str):
        """Delete a book from database."""
        db = self._load_db()
        if book_id in db["books"]:
            del db["books"][book_id]
            self._save_db(db)
    
    def add_highlight(self, book_id: str, page: int, text: str) -> str:
        """Add a highlight to a book."""
        highlight_id = str(uuid.uuid4())
        highlight = {
            "id": highlight_id,
            "page": page,
            "text": text,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        
        db = self._load_db()
        if book_id in db["books"]:
            db["books"][book_id]["highlights"].append(highlight)
            self._save_db(db)
        
        return highlight_id
    
    def add_note(self, book_id: str, text: str) -> str:
        """Add a note to a book."""
        note_id = str(uuid.uuid4())
        note = {
            "id": note_id,
            "text": text,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        
        db = self._load_db()
        if book_id in db["books"]:
            db["books"][book_id]["notes"].append(note)
            self._save_db(db)
        
        return note_id
    
    def update_reading_progress(self, book_id: str, current_page: int, 
                              read_seconds: int):
        """Update reading progress for a book."""
        now = datetime.now(timezone.utc).isoformat()
        
        db = self._load_db()
        if book_id in db["books"]:
            book = db["books"][book_id]
            book["current_page"] = current_page
            book["last_read_at"] = now
            book["total_read_seconds"] += read_seconds
            
            # Calculate XP (1 XP per minute)
            book["xp"] += read_seconds // 60
            
            # Update streak logic
            self._update_streak(book, read_seconds)
            
            # Update last opened book
            db["settings"]["last_opened_book"] = book_id
            
            self._save_db(db)
    
    def _update_streak(self, book: Dict[str, Any], read_seconds: int):
        """Update reading streak for a book."""
        # Only count if user read for at least 5 minutes
        if read_seconds < 300:  # 5 minutes
            return
        
        last_read = datetime.fromisoformat(book["last_read_at"].replace('Z', '+00:00'))
        today = datetime.now(timezone.utc).date()
        last_read_date = last_read.date()
        
        if last_read_date == today:
            # Already read today, no change
            return
        elif (today - last_read_date).days == 1:
            # Read yesterday, continue streak
            book["streak_days"] += 1
        else:
            # Gap in reading, reset streak
            book["streak_days"] = 1
    
    def get_settings(self) -> Dict[str, Any]:
        """Get application settings."""
        db = self._load_db()
        return db["settings"]
    
    def update_settings(self, updates: Dict[str, Any]):
        """Update application settings."""
        db = self._load_db()
        db["settings"].update(updates)
        self._save_db(db)
    
    def export_book_data(self, book_id: str) -> str:
        """Export highlights and notes for a book as text."""
        book = self.get_book(book_id)
        if not book:
            return ""
        
        lines = [
            f"ReadFlow Export: {book['title']}",
            f"Author: {book['author']}",
            f"Exported: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            "=" * 50,
            ""
        ]
        
        # Add highlights
        if book["highlights"]:
            lines.append("HIGHLIGHTS:")
            lines.append("-" * 20)
            for highlight in book["highlights"]:
                created = datetime.fromisoformat(highlight["created_at"].replace('Z', '+00:00'))
                lines.append(f"Page {highlight['page']} ({created.strftime('%Y-%m-%d')}):")
                lines.append(f'"{highlight["text"]}"')
                lines.append("")
        
        # Add notes
        if book["notes"]:
            lines.append("NOTES:")
            lines.append("-" * 20)
            for note in book["notes"]:
                created = datetime.fromisoformat(note["created_at"].replace('Z', '+00:00'))
                lines.append(f"{created.strftime('%Y-%m-%d %H:%M')}:")
                lines.append(note["text"])
                lines.append("")
        
        return "\n".join(lines)
