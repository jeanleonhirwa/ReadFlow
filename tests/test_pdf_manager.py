"""
Unit tests for PDFManager
"""

import unittest
import tempfile
import shutil
from pathlib import Path
import sys
import os

# Add src to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from pdf_manager import PDFManager


class TestPDFManager(unittest.TestCase):
    """Test cases for PDFManager class."""
    
    def setUp(self):
        """Set up test environment."""
        self.pdf_manager = PDFManager()
        self.test_dir = Path(tempfile.mkdtemp())
    
    def tearDown(self):
        """Clean up test environment."""
        self.pdf_manager.close_pdf()
        shutil.rmtree(self.test_dir)
    
    def create_dummy_pdf(self) -> Path:
        """Create a simple PDF for testing using PyMuPDF."""
        import fitz
        
        pdf_path = self.test_dir / "test.pdf"
        doc = fitz.open()  # Create new PDF
        
        # Add a page with some text
        page = doc.new_page()
        text = "This is a test PDF for ReadFlow.\nIt contains multiple lines of text.\nPage 1 content."
        page.insert_text((50, 50), text, fontsize=12)
        
        # Add another page
        page2 = doc.new_page()
        text2 = "This is page 2 of the test PDF.\nMore content here for testing."
        page2.insert_text((50, 50), text2, fontsize=12)
        
        # Set metadata
        doc.set_metadata({
            'title': 'Test PDF Document',
            'author': 'Test Author',
            'subject': 'Testing'
        })
        
        doc.save(str(pdf_path))
        doc.close()
        
        return pdf_path
    
    def test_is_valid_pdf(self):
        """Test PDF validation."""
        # Create a valid PDF
        pdf_path = self.create_dummy_pdf()
        self.assertTrue(PDFManager.is_valid_pdf(pdf_path))
        
        # Test with non-existent file
        fake_path = Path("nonexistent.pdf")
        self.assertFalse(PDFManager.is_valid_pdf(fake_path))
        
        # Test with non-PDF file
        text_file = self.test_dir / "test.txt"
        text_file.write_text("This is not a PDF")
        self.assertFalse(PDFManager.is_valid_pdf(text_file))
    
    def test_open_pdf(self):
        """Test opening a PDF file."""
        pdf_path = self.create_dummy_pdf()
        
        # Test successful open
        self.assertTrue(self.pdf_manager.open_pdf(pdf_path))
        self.assertEqual(self.pdf_manager.current_path, pdf_path)
        self.assertIsNotNone(self.pdf_manager.current_doc)
        
        # Test opening non-existent file
        fake_path = Path("nonexistent.pdf")
        self.assertFalse(self.pdf_manager.open_pdf(fake_path))
    
    def test_get_page_count(self):
        """Test getting page count."""
        pdf_path = self.create_dummy_pdf()
        self.pdf_manager.open_pdf(pdf_path)
        
        self.assertEqual(self.pdf_manager.get_page_count(), 2)
    
    def test_get_metadata(self):
        """Test extracting PDF metadata."""
        pdf_path = self.create_dummy_pdf()
        self.pdf_manager.open_pdf(pdf_path)
        
        title, author = self.pdf_manager.get_metadata()
        self.assertEqual(title, "Test PDF Document")
        self.assertEqual(author, "Test Author")
    
    def test_get_page_text(self):
        """Test extracting text from pages."""
        pdf_path = self.create_dummy_pdf()
        self.pdf_manager.open_pdf(pdf_path)
        
        # Test page 1
        text1 = self.pdf_manager.get_page_text(1)
        self.assertIn("This is a test PDF for ReadFlow", text1)
        self.assertIn("Page 1 content", text1)
        
        # Test page 2
        text2 = self.pdf_manager.get_page_text(2)
        self.assertIn("This is page 2", text2)
        self.assertIn("More content here", text2)
        
        # Test invalid page
        text_invalid = self.pdf_manager.get_page_text(999)
        self.assertEqual(text_invalid, "")
    
    def test_render_page(self):
        """Test rendering pages as images."""
        pdf_path = self.create_dummy_pdf()
        self.pdf_manager.open_pdf(pdf_path)
        
        # Test rendering page 1
        image_data = self.pdf_manager.render_page(1)
        self.assertIsNotNone(image_data)
        self.assertIsInstance(image_data, bytes)
        self.assertTrue(len(image_data) > 0)
        
        # Test rendering with zoom
        zoomed_data = self.pdf_manager.render_page(1, zoom=2.0)
        self.assertIsNotNone(zoomed_data)
        self.assertTrue(len(zoomed_data) > len(image_data))  # Zoomed should be larger
        
        # Test invalid page
        invalid_data = self.pdf_manager.render_page(999)
        self.assertIsNone(invalid_data)
    
    def test_generate_thumbnail(self):
        """Test generating thumbnails."""
        pdf_path = self.create_dummy_pdf()
        self.pdf_manager.open_pdf(pdf_path)
        
        thumbnail_path = self.test_dir / "thumbnail.png"
        
        # Generate thumbnail
        success = self.pdf_manager.generate_thumbnail(thumbnail_path)
        self.assertTrue(success)
        self.assertTrue(thumbnail_path.exists())
        
        # Check thumbnail size (should be reasonable)
        self.assertGreater(thumbnail_path.stat().st_size, 1000)  # At least 1KB
    
    def test_search_text(self):
        """Test text search functionality."""
        pdf_path = self.create_dummy_pdf()
        self.pdf_manager.open_pdf(pdf_path)
        
        # Search for text that exists
        results = self.pdf_manager.search_text("test PDF")
        self.assertGreater(len(results), 0)
        
        # Check result format
        page_num, context = results[0]
        self.assertEqual(page_num, 1)
        self.assertIn("test pdf", context.lower())
        
        # Search for text that doesn't exist
        no_results = self.pdf_manager.search_text("nonexistent text")
        self.assertEqual(len(no_results), 0)
    
    def test_copy_pdf(self):
        """Test copying PDF files."""
        pdf_path = self.create_dummy_pdf()
        dest_path = self.test_dir / "copied.pdf"
        
        # Test successful copy
        success = self.pdf_manager.copy_pdf(pdf_path, dest_path)
        self.assertTrue(success)
        self.assertTrue(dest_path.exists())
        
        # Verify copied file is valid
        self.assertTrue(PDFManager.is_valid_pdf(dest_path))
    
    def test_close_pdf(self):
        """Test closing PDF."""
        pdf_path = self.create_dummy_pdf()
        self.pdf_manager.open_pdf(pdf_path)
        
        # Verify PDF is open
        self.assertIsNotNone(self.pdf_manager.current_doc)
        
        # Close PDF
        self.pdf_manager.close_pdf()
        
        # Verify PDF is closed
        self.assertIsNone(self.pdf_manager.current_doc)
        self.assertIsNone(self.pdf_manager.current_path)


if __name__ == '__main__':
    unittest.main()
