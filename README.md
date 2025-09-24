# ReadFlow - Personal PDF Reading App

ReadFlow is an offline-first desktop application for focused PDF reading with built-in Pomodoro timer, progress tracking, and highlight management. Built with Python and PySide6/PyQt6.

## Features

- **📚 Library Management**: Add PDFs to your personal library with thumbnails and progress tracking
- **📖 Distraction-Free Reader**: Fullscreen reading mode with clean, cream-colored background
- **⏱️ Focus Timer**: Built-in Pomodoro timer (25 min focus + 5 min break) to maintain concentration
- **💡 Highlights & Notes**: Select and save text highlights with page numbers and timestamps
- **🎯 Motivation System**: Set a "why" for each book that appears before reading sessions
- **📊 Progress Tracking**: XP system and reading streaks to gamify your reading habit
- **🔍 Text Search**: Search within PDFs and extract text from any page
- **📤 Export**: Export all highlights and notes to text files
- **🖱️ Drag & Drop**: Simply drag PDF files into the app to add them to your library
- **⌨️ Keyboard Shortcuts**: Navigate efficiently with arrow keys, space bar, and more

## Installation

### Requirements

- Python 3.8 or higher
- Windows, macOS, or Linux

### Setup Instructions

1. **Clone or download** this repository to your computer

2. **Create a virtual environment** (recommended):
   ```bash
   python -m venv readflow_env
   
   # On Windows:
   readflow_env\Scripts\activate
   
   # On macOS/Linux:
   source readflow_env/bin/activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Run the application**:
   ```bash
   python main.py
   ```

## How to Use

### Getting Started

1. **Launch ReadFlow** by running `python main.py`
2. **Add your first book** by clicking "Add Book" or pressing Ctrl+O
3. **Enter why you want to read this book** - this motivation will appear before each session
4. **Start reading** by double-clicking a book or using "Read Now"

### Reading Features

- **Navigate pages**: Use arrow keys or toolbar buttons
- **Zoom**: Use zoom buttons or mouse wheel
- **Focus Timer**: Press Space bar to start/stop a 25-minute focus session
- **View page text**: Click "Page Text" to see extracted text and make highlights
- **Fullscreen**: Press F11 or click fullscreen button for distraction-free reading
- **Save highlights**: Select text in the page text panel and click "Save Highlight"

### Keyboard Shortcuts

- `Ctrl+O` - Add new book
- `Left/Right Arrow` - Previous/Next page
- `Space` - Start/Stop focus timer
- `Escape` - Exit fullscreen mode
- `Ctrl+Q` - Quit application

### Data Storage

ReadFlow stores all your data locally in your home directory:

- **Windows**: `C:\Users\<username>\.readflow\`
- **macOS**: `/Users/<username>/.readflow/`
- **Linux**: `/home/<username>/.readflow/`

This folder contains:
- `db.json` - Your reading progress, highlights, and settings
- `books/` - Copies of your PDF files and thumbnails

## Building Standalone App

To create a standalone executable that doesn't require Python installation:

### Using PyInstaller

1. **Install PyInstaller**:
   ```bash
   pip install pyinstaller
   ```

2. **Create executable**:
   ```bash
   pyinstaller --onefile --windowed --name ReadFlow main.py
   ```

3. **Find your app** in the `dist/` folder

### Advanced PyInstaller Options

For a more complete build with all dependencies:

```bash
pyinstaller --onefile --windowed --name ReadFlow \
    --add-data "src;src" \
    --hidden-import PySide6 \
    --hidden-import PyQt6 \
    main.py
```

## Testing

Run the included tests to verify everything works:

```bash
# Run all tests
python -m pytest tests/

# Run specific test file
python -m unittest tests.test_database_manager
python -m unittest tests.test_pdf_manager
```

## Troubleshooting

### GUI Framework Issues

If you get an error about missing GUI framework:

```bash
# Try installing PySide6 first
pip install PySide6

# If that doesn't work, try PyQt6
pip install PyQt6
```

### PDF Issues

If PDFs won't open or render:
- Make sure the PDF file isn't corrupted
- Try opening the PDF in another application first
- Check that you have enough disk space for thumbnails

### Performance

For large PDFs (100+ pages):
- Thumbnails are generated only once during import
- Page rendering is done on-demand
- Consider closing other applications during focus sessions

## File Structure

```
ReadFlow/
├── main.py                 # Application entry point
├── requirements.txt        # Python dependencies
├── README.md              # This file
├── src/                   # Source code
│   ├── __init__.py
│   ├── database_manager.py    # JSON database handling
│   ├── pdf_manager.py         # PDF operations with PyMuPDF
│   ├── main_window.py         # Library window and book management
│   ├── reader_window.py       # PDF reader and controls
│   └── focus_timer.py         # Pomodoro timer functionality
└── tests/                 # Unit tests
    ├── __init__.py
    ├── test_database_manager.py
    └── test_pdf_manager.py
```

## Contributing

ReadFlow is designed to be simple and focused. If you'd like to contribute:

1. Fork the repository
2. Create a feature branch
3. Add tests for new functionality
4. Submit a pull request

## License

This project is open source. Feel free to use, modify, and distribute as needed.

## Support

If you encounter issues:

1. Check the troubleshooting section above
2. Make sure all dependencies are installed correctly
3. Try running the tests to identify the problem
4. Check that your PDF files are valid and not corrupted

---

**Happy Reading! 📚✨**

*ReadFlow helps you build consistent reading habits through focused sessions and progress tracking. Set your "why," start your timer, and dive into your next great book.*
