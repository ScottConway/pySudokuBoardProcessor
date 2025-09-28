# pySudokuBoardProcessor
Process a screenshot of a killer sudoku game and translate it into a json object. 

The initial files of this project was created using Cursor AI.   This was my first attempt and while at the time
I am creating this I have ran this to verify the result I was impressed by how much it was able to achieve. 

## Features

- Detects 9x9 grid from screenshots
- Recognizes filled numbers and pencil marks
- Identifies killer cage shapes with sums
- Outputs structured JSON with cell coordinates and values

## Installation

1. Install Python dependencies:
```bash
pip install -r requirements.txt
```

2. Install Tesseract OCR:
- **macOS**: `brew install tesseract`
- **Ubuntu**: `sudo apt install tesseract-ocr`
- **Windows**: Download from GitHub releases

## Usage

```python
from killer_sudoku_processor import KillerSudokuProcessor

processor = KillerSudokuProcessor()
result = processor.process_image('screenshot.jpg')
print(result)
```

## Output Format

The processor returns a JSON structure containing:
- Grid cells with coordinates, values, and pencil marks
- Killer cage shapes with sums and cell coordinates