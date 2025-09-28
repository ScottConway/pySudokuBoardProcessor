# Installation Guide for Killer Sudoku Screenshot Processor

This guide will help you set up the Killer Sudoku Screenshot Processor on your system.

## Prerequisites

- Python 3.8 or higher
- pip (Python package installer)

## System Dependencies

### Tesseract OCR

The processor requires Tesseract OCR for text recognition. Install it based on your operating system:

#### macOS
```bash
# Using Homebrew (recommended)
brew install tesseract

# Verify installation
tesseract --version
```

#### Ubuntu/Debian
```bash
# Install Tesseract
sudo apt update
sudo apt install tesseract-ocr

# Install additional language packs (optional)
sudo apt install tesseract-ocr-eng

# Verify installation
tesseract --version
```

#### Windows
1. Download the installer from: https://github.com/UB-Mannheim/tesseract/wiki
2. Run the installer and follow the setup wizard
3. Add Tesseract to your system PATH
4. Verify installation in Command Prompt:
   ```cmd
   tesseract --version
   ```

## Python Installation

### 1. Clone or Download the Project

If you have the project files, navigate to the project directory:
```bash
cd /path/to/killer-sudoku-processor
```

### 2. Create Virtual Environment (Recommended)

```bash
# Create virtual environment
python -m venv killer_sudoku_env

# Activate virtual environment
# On macOS/Linux:
source killer_sudoku_env/bin/activate

# On Windows:
killer_sudoku_env\Scripts\activate
```

### 3. Install Python Dependencies

```bash
# Install required packages
pip install -r requirements.txt

# Or install individually:
pip install opencv-python==4.8.1.78
pip install pytesseract==0.3.10
pip install Pillow==10.0.1
pip install numpy==1.24.3
pip install matplotlib==3.7.2
pip install scipy==1.11.2
pip install jsonschema
pip install scikit-learn
```

### 4. Verify Installation

Create a test script to verify everything is working:

```python
# test_installation.py
import cv2
import pytesseract
import numpy as np
from PIL import Image
import json

print("Testing installation...")

try:
    # Test OpenCV
    print("✅ OpenCV:", cv2.__version__)
    
    # Test Tesseract
    print("✅ Tesseract:", pytesseract.get_tesseract_version())
    
    # Test other imports
    print("✅ NumPy:", np.__version__)
    print("✅ PIL:", Image.__version__)
    print("✅ JSON module available")
    
    print("\n🎉 All dependencies installed successfully!")
    
except ImportError as e:
    print(f"❌ Import error: {e}")
except Exception as e:
    print(f"❌ Error: {e}")
```

Run the test:
```bash
python test_installation.py
```

## Configuration

### Tesseract Path Configuration

If Tesseract is not in your system PATH, you may need to specify the path:

```python
from killer_sudoku_processor import KillerSudokuProcessor

# Specify Tesseract path (Windows example)
processor = KillerSudokuProcessor(
    tesseract_path=r"C:\Program Files\Tesseract-OCR\tesseract.exe"
)

# Or set environment variable
import os
os.environ['TESSERACT_CMD'] = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
```

## Troubleshooting

### Common Issues

#### 1. Tesseract Not Found
**Error**: `TesseractNotFoundError`

**Solutions**:
- Verify Tesseract is installed: `tesseract --version`
- Add Tesseract to your system PATH
- Specify the full path to tesseract executable

#### 2. OpenCV Import Error
**Error**: `ImportError: No module named 'cv2'`

**Solutions**:
```bash
pip uninstall opencv-python
pip install opencv-python-headless
# OR
pip install opencv-python==4.8.1.78 --force-reinstall
```

#### 3. PIL/Pillow Issues
**Error**: `ImportError: No module named 'PIL'`

**Solutions**:
```bash
pip install --upgrade Pillow
```

#### 4. NumPy Compatibility Issues
**Error**: Various NumPy-related errors

**Solutions**:
```bash
pip install --upgrade numpy
```

### Performance Optimization

#### 1. OpenCV Optimization
For better performance, install OpenCV with optimizations:
```bash
pip uninstall opencv-python
pip install opencv-contrib-python
```

#### 2. Tesseract Optimization
Create a custom Tesseract config file for better digit recognition:

```bash
# Create config file: tesseract_config.txt
echo "tessedit_char_whitelist 0123456789" > tesseract_config.txt
echo "tessedit_pageseg_mode 8" >> tesseract_config.txt
```

## Testing the Installation

### Basic Test

```python
# basic_test.py
from killer_sudoku_processor import KillerSudokuProcessor

# Initialize processor
processor = KillerSudokuProcessor(debug=True)

# Test with a sample image (replace with your image path)
try:
    result = processor.process_image("sample_sudoku.jpg")
    print("✅ Processing successful!")
    print(f"Detected {len(result['grid']['cells'])} cells")
    print(f"Detected {len(result['shapes'])} shapes")
except Exception as e:
    print(f"❌ Processing failed: {e}")
```

### Advanced Test

```python
# advanced_test.py
from example_usage import process_single_image

# Test with debug visualization
result = process_single_image(
    "sample_sudoku.jpg", 
    "output.json", 
    debug=True
)

print("Processing completed successfully!")
```

## Next Steps

1. **Prepare Test Images**: Gather some Killer Sudoku screenshots for testing
2. **Run Example**: Use the `example_usage.py` script to test the processor
3. **Customize**: Modify the processor settings for your specific use case
4. **Optimize**: Adjust OCR parameters and image preprocessing for better accuracy

## Getting Help

If you encounter issues:

1. Check the troubleshooting section above
2. Verify all dependencies are correctly installed
3. Test with different image formats and qualities
4. Enable debug mode to see intermediate processing steps
5. Check the logs for detailed error messages

## Uninstallation

To remove the installation:

```bash
# Deactivate virtual environment
deactivate

# Remove virtual environment
rm -rf killer_sudoku_env

# Uninstall Python packages
pip uninstall opencv-python pytesseract Pillow numpy matplotlib scipy jsonschema scikit-learn

# Remove Tesseract (system-dependent)
# macOS: brew uninstall tesseract
# Ubuntu: sudo apt remove tesseract-ocr
# Windows: Use Add/Remove Programs
```
