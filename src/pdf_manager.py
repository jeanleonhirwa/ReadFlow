"""
PDF Manager for ReadFlow
Handles PDF rendering, text extraction, and thumbnail generation using PyMuPDF.
"""

import fitz  # PyMuPDF
from pathlib import Path
from PIL import Image
import io
from typing import Optional, Tuple, List


class PDFManager:
    """Manages PDF operations like rendering, text extraction, and thumbnails."""
    
    def __init__(self):
        """Initialize PDF manager."""
        self.current_doc = None
        self.current_path = None
    
    def open_pdf(self, pdf_path: Path) -> bool:
        """Open a PDF file and return True if successful."""
        try:
            if self.current_doc:
                self.current_doc.close()
            
            self.current_doc = fitz.open(str(pdf_path))
            self.current_path = pdf_path
            return True
            
        except Exception as e:
            print(f"ReadFlow: Error opening PDF {pdf_path}: {e}")
            return False
    
    def close_pdf(self):
        """Close the currently open PDF."""
        if self.current_doc:
            self.current_doc.close()
            self.current_doc = None
            self.current_path = None
    
    def get_page_count(self) -> int:
        """Get the number of pages in the current PDF."""
        if not self.current_doc:
            return 0
        return self.current_doc.page_count
    
    def get_metadata(self) -> Tuple[str, str]:
        """Get title and author from PDF metadata."""
        if not self.current_doc:
            return "", ""
        
        metadata = self.current_doc.metadata
        title = metadata.get('title', '').strip()
        author = metadata.get('author', '').strip()
        
        # If no title in metadata, use filename
        if not title and self.current_path:
            title = self.current_path.stem
        
        return title, author
    
    def render_page(self, page_num: int, zoom: float = 1.0, quality_level: str = "high") -> Optional[bytes]:
        """Render a page as PNG image bytes with configurable quality.
        
        Args:
            page_num: Page number (1-indexed)
            zoom: Zoom level multiplier
            quality_level: 'ultra', 'high', or 'standard'
        """
        if not self.current_doc or page_num < 1 or page_num > self.current_doc.page_count:
            return None
        
        try:
            # Get page (0-indexed)
            page = self.current_doc[page_num - 1]
            
            # Create transformation matrix with quality settings
            if quality_level == "ultra":
                # Ultra quality: 3.0x base resolution (216 DPI) - more manageable
                base_dpi = 3.0
            elif quality_level == "high":
                # High quality: 2.5x base resolution (180 DPI)
                base_dpi = 2.5
            else:
                # Standard quality: 1.5x base resolution (108 DPI)
                base_dpi = 1.5
            
            final_zoom = base_dpi * zoom
            mat = fitz.Matrix(final_zoom, final_zoom)
            
            # Render page to pixmap with ultra-high quality settings
            pix = page.get_pixmap(
                matrix=mat,
                alpha=False,  # No transparency for better performance
                annots=True,  # Include annotations and forms
                clip=None,    # Render full page
                colorspace=fitz.csRGB,  # Ensure RGB colorspace
                textpage=None  # Don't create text page for better performance
            )
            
            # Convert to PNG bytes
            png_data = pix.tobytes("png")
            pix = None  # Free memory
            
            return png_data
            
        except Exception as e:
            print(f"ReadFlow: Error rendering page {page_num} at {quality_level} quality: {e}")
            # Try fallback with standard quality
            if quality_level != "standard":
                print(f"ReadFlow: Attempting fallback to standard quality for page {page_num}")
                return self.render_page(page_num, zoom, "standard")
            return None
    
    def get_page_text(self, page_num: int) -> str:
        """Extract text from a page."""
        if not self.current_doc or page_num < 1 or page_num > self.current_doc.page_count:
            return ""
        
        try:
            page = self.current_doc[page_num - 1]
            return page.get_text()
        except Exception as e:
            print(f"ReadFlow: Error extracting text from page {page_num}: {e}")
            return ""
    
    def generate_thumbnail(self, output_path: Path, size: Tuple[int, int] = (100, 140)) -> bool:
        """Generate a thumbnail from the first page."""
        if not self.current_doc:
            return False
        
        try:
            # Render first page at higher resolution for better quality
            page = self.current_doc[0]
            mat = fitz.Matrix(3.0, 3.0)  # 3x zoom for crisp thumbnails
            pix = page.get_pixmap(
                matrix=mat,
                alpha=False,  # No transparency
                annots=True,  # Include annotations
                clip=None     # Full page
            )
            
            # Convert to PIL Image
            img_data = pix.tobytes("png")
            img = Image.open(io.BytesIO(img_data))
            
            # Resize to thumbnail size maintaining aspect ratio
            img.thumbnail(size, Image.Resampling.LANCZOS)
            
            # Create a new image with the exact size and paste the thumbnail centered
            thumb = Image.new('RGB', size, (255, 255, 255))  # White background
            
            # Calculate position to center the image
            x = (size[0] - img.size[0]) // 2
            y = (size[1] - img.size[1]) // 2
            thumb.paste(img, (x, y))
            
            # Save thumbnail
            thumb.save(output_path, "PNG")
            
            # Clean up
            pix = None
            img.close()
            thumb.close()
            
            return True
            
        except Exception as e:
            print(f"ReadFlow: Error generating thumbnail: {e}")
            return False
    
    def search_text(self, query: str, page_num: int = None) -> List[Tuple[int, str]]:
        """Search for text in the PDF. Returns list of (page_num, context) tuples."""
        if not self.current_doc or not query.strip():
            return []
        
        results = []
        query = query.lower()
        
        # Search specific page or all pages
        start_page = page_num - 1 if page_num else 0
        end_page = page_num if page_num else self.current_doc.page_count
        
        try:
            for page_idx in range(start_page, end_page):
                page = self.current_doc[page_idx]
                text = page.get_text().lower()
                
                if query in text:
                    # Find context around the match
                    lines = text.split('\n')
                    for line in lines:
                        if query in line:
                            # Get some context (up to 100 chars)
                            context = line.strip()
                            if len(context) > 100:
                                start_idx = max(0, line.find(query) - 30)
                                context = "..." + line[start_idx:start_idx + 100] + "..."
                            
                            results.append((page_idx + 1, context))
                            break  # Only one result per page for now
                            
        except Exception as e:
            print(f"ReadFlow: Error searching text: {e}")
        
        return results
    
    def copy_pdf(self, source_path: Path, dest_path: Path) -> bool:
        """Copy a PDF file to the destination."""
        try:
            # Use shutil for efficient file copying
            import shutil
            shutil.copy2(source_path, dest_path)
            return True
        except Exception as e:
            print(f"ReadFlow: Error copying PDF: {e}")
            return False
    
    @staticmethod
    def is_valid_pdf(file_path: Path) -> bool:
        """Check if a file is a valid PDF."""
        try:
            doc = fitz.open(str(file_path))
            is_valid = doc.page_count > 0
            doc.close()
            return is_valid
        except:
            return False
