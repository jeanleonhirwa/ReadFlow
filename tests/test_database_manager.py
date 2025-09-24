"""
Unit tests for DatabaseManager
"""

import unittest
import tempfile
import shutil
from pathlib import Path
import json
import sys
import os

# Add src to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from database_manager import DatabaseManager


class TestDatabaseManager(unittest.TestCase):
    """Test cases for DatabaseManager class."""
    
    def setUp(self):
        """Set up test environment."""
        # Create temporary directory for testing
        self.test_dir = Path(tempfile.mkdtemp())
        
        # Create a test database manager with custom paths
        self.db_manager = DatabaseManager()
        self.db_manager.app_dir = self.test_dir / ".readflow"
        self.db_manager.books_dir = self.db_manager.app_dir / "books"
        self.db_manager.db_path = self.db_manager.app_dir / "db.json"
    
    def tearDown(self):
        """Clean up test environment."""
        # Remove temporary directory
        shutil.rmtree(self.test_dir)
    
    def test_initialize(self):
        """Test database initialization."""
        self.db_manager.initialize()
        
        # Check that directories were created
        self.assertTrue(self.db_manager.app_dir.exists())
        self.assertTrue(self.db_manager.books_dir.exists())
        self.assertTrue(self.db_manager.db_path.exists())
        
        # Check that database has correct structure
        with open(self.db_manager.db_path, 'r') as f:
            data = json.load(f)
        
        self.assertIn('books', data)
        self.assertIn('settings', data)
        self.assertEqual(data['settings']['focus_minutes'], 25)
    
    def test_add_book(self):
        """Test adding a book to the database."""
        self.db_manager.initialize()
        
        # Create a dummy PDF path
        pdf_path = Path("test.pdf")
        
        # Add book
        book_id = self.db_manager.add_book(
            pdf_path, 
            title="Test Book", 
            author="Test Author", 
            pages=100, 
            why="For testing"
        )
        
        # Check that book was added
        self.assertIsInstance(book_id, str)
        self.assertTrue(len(book_id) > 0)
        
        # Retrieve book
        book = self.db_manager.get_book(book_id)
        self.assertIsNotNone(book)
        self.assertEqual(book['title'], "Test Book")
        self.assertEqual(book['author'], "Test Author")
        self.assertEqual(book['pages'], 100)
        self.assertEqual(book['why'], "For testing")
        self.assertEqual(book['current_page'], 1)
        self.assertEqual(book['xp'], 0)
    
    def test_update_book(self):
        """Test updating book data."""
        self.db_manager.initialize()
        
        # Add a book
        book_id = self.db_manager.add_book(Path("test.pdf"), title="Original Title")
        
        # Update book
        self.db_manager.update_book(book_id, {
            'title': 'Updated Title',
            'current_page': 50
        })
        
        # Check updates
        book = self.db_manager.get_book(book_id)
        self.assertEqual(book['title'], 'Updated Title')
        self.assertEqual(book['current_page'], 50)
    
    def test_add_highlight(self):
        """Test adding highlights to a book."""
        self.db_manager.initialize()
        
        # Add a book
        book_id = self.db_manager.add_book(Path("test.pdf"))
        
        # Add highlight
        highlight_id = self.db_manager.add_highlight(book_id, 5, "This is a test highlight")
        
        # Check highlight was added
        book = self.db_manager.get_book(book_id)
        self.assertEqual(len(book['highlights']), 1)
        
        highlight = book['highlights'][0]
        self.assertEqual(highlight['id'], highlight_id)
        self.assertEqual(highlight['page'], 5)
        self.assertEqual(highlight['text'], "This is a test highlight")
        self.assertIn('created_at', highlight)
    
    def test_add_note(self):
        """Test adding notes to a book."""
        self.db_manager.initialize()
        
        # Add a book
        book_id = self.db_manager.add_book(Path("test.pdf"))
        
        # Add note
        note_id = self.db_manager.add_note(book_id, "This is a test note")
        
        # Check note was added
        book = self.db_manager.get_book(book_id)
        self.assertEqual(len(book['notes']), 1)
        
        note = book['notes'][0]
        self.assertEqual(note['id'], note_id)
        self.assertEqual(note['text'], "This is a test note")
        self.assertIn('created_at', note)
    
    def test_update_reading_progress(self):
        """Test updating reading progress."""
        self.db_manager.initialize()
        
        # Add a book
        book_id = self.db_manager.add_book(Path("test.pdf"), pages=100)
        
        # Update progress
        self.db_manager.update_reading_progress(book_id, 25, 1500)  # 25 minutes
        
        # Check progress
        book = self.db_manager.get_book(book_id)
        self.assertEqual(book['current_page'], 25)
        self.assertEqual(book['total_read_seconds'], 1500)
        self.assertEqual(book['xp'], 25)  # 25 minutes = 25 XP
        
        # Check settings updated
        settings = self.db_manager.get_settings()
        self.assertEqual(settings['last_opened_book'], book_id)
    
    def test_export_book_data(self):
        """Test exporting book highlights and notes."""
        self.db_manager.initialize()
        
        # Add a book
        book_id = self.db_manager.add_book(Path("test.pdf"), title="Export Test")
        
        # Add some highlights and notes
        self.db_manager.add_highlight(book_id, 1, "First highlight")
        self.db_manager.add_highlight(book_id, 2, "Second highlight")
        self.db_manager.add_note(book_id, "Test note")
        
        # Export data
        export_text = self.db_manager.export_book_data(book_id)
        
        # Check export content
        self.assertIn("Export Test", export_text)
        self.assertIn("HIGHLIGHTS:", export_text)
        self.assertIn("First highlight", export_text)
        self.assertIn("Second highlight", export_text)
        self.assertIn("NOTES:", export_text)
        self.assertIn("Test note", export_text)
    
    def test_get_all_books(self):
        """Test getting all books."""
        self.db_manager.initialize()
        
        # Add multiple books
        book1_id = self.db_manager.add_book(Path("book1.pdf"), title="Book 1")
        book2_id = self.db_manager.add_book(Path("book2.pdf"), title="Book 2")
        
        # Get all books
        all_books = self.db_manager.get_all_books()
        
        self.assertEqual(len(all_books), 2)
        self.assertIn(book1_id, all_books)
        self.assertIn(book2_id, all_books)
        self.assertEqual(all_books[book1_id]['title'], "Book 1")
        self.assertEqual(all_books[book2_id]['title'], "Book 2")
    
    def test_delete_book(self):
        """Test deleting a book."""
        self.db_manager.initialize()
        
        # Add a book
        book_id = self.db_manager.add_book(Path("test.pdf"))
        
        # Verify book exists
        self.assertIsNotNone(self.db_manager.get_book(book_id))
        
        # Delete book
        self.db_manager.delete_book(book_id)
        
        # Verify book is gone
        self.assertIsNone(self.db_manager.get_book(book_id))


if __name__ == '__main__':
    unittest.main()
