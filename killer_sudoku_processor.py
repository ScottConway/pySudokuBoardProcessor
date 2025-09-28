"""
Killer Sudoku Screenshot Processor

This module processes screenshots of Killer Sudoku games and extracts
the game state into a structured JSON format.
"""

import cv2
import numpy as np
import pytesseract
from PIL import Image
import json
import logging
from typing import Dict, List, Tuple, Optional, Union
from dataclasses import dataclass, asdict
from scipy import ndimage
import re

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class Cell:
    """Represents a single cell in the Sudoku grid"""
    x: int
    y: int
    value: Optional[int] = None
    is_filled: bool = False
    pencil_marks: List[int] = None
    
    def __post_init__(self):
        if self.pencil_marks is None:
            self.pencil_marks = []

@dataclass
class KillerShape:
    """Represents a killer cage shape with sum and cells"""
    sum: Optional[int]
    cells: List[Tuple[int, int]]

class KillerSudokuProcessor:
    """
    Main processor class for analyzing Killer Sudoku screenshots
    """
    
    def __init__(self, 
                 tesseract_path: Optional[str] = None,
                 debug: bool = False):
        """
        Initialize the processor
        
        Args:
            tesseract_path: Path to tesseract executable (if not in PATH)
            debug: Enable debug mode with visualization
        """
        self.debug = debug
        self.grid_size = 9
        
        # Configure Tesseract
        if tesseract_path:
            pytesseract.pytesseract.tesseract_cmd = tesseract_path
            
        # OCR configuration for digits only
        self.ocr_config = '--oem 3 --psm 8 -c tessedit_char_whitelist=0123456789'
        
        logger.info("KillerSudokuProcessor initialized")
    
    def process_image(self, image_path: str) -> Dict:
        """
        Process a Killer Sudoku screenshot and return structured data
        
        Args:
            image_path: Path to the screenshot image
            
        Returns:
            Dictionary containing grid cells and killer shapes
        """
        try:
            # Load and preprocess image
            image = self._load_and_preprocess(image_path)
            
            # Detect grid
            grid_corners = self._detect_grid(image)
            logger.info(f"Detected grid corners: {grid_corners}")
            if grid_corners is None:
                raise ValueError("Could not detect Sudoku grid")
            
            # Extract cells
            cells = self._extract_cells(image, grid_corners)
            logger.info(f"Detected cells: {cells}")
            
            # Detect killer shapes
            shapes = self._detect_killer_shapes(image, grid_corners)
            logger.info(f"Detected killer shapes: {shapes}")
            
            # Format output
            result = {
                "grid": {
                    "cells": [asdict(cell) for cell in cells]
                },
                "shapes": [asdict(shape) for shape in shapes]
            }
            
            if self.debug:
                self._visualize_results(image, cells, shapes)
            
            return result
            
        except Exception as e:
            logger.error(f"Error processing image: {str(e)}")
            raise
    
    def _load_and_preprocess(self, image_path: str) -> np.ndarray:
        """Load image and apply preprocessing"""
        logger.info(f"Loading image: {image_path}")
        # Load image
        image = cv2.imread(image_path)
        if image is None:
            raise ValueError(f"Could not load image: {image_path}")
        
        # Convert to grayscale
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        
        # Apply Gaussian blur to reduce noise
        blurred = cv2.GaussianBlur(gray, (5, 5), 0)
        
        # Apply adaptive thresholding for better digit recognition
        thresh = cv2.adaptiveThreshold(
            blurred, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 11, 2
        )
        
        # Morphological operations to clean up the image
        kernel = np.ones((2, 2), np.uint8)
        cleaned = cv2.morphologyEx(thresh, cv2.MORPH_CLOSE, kernel)
        
        if self.debug:
            cv2.imshow("Preprocessed", cleaned)
            cv2.waitKey(0)

        logger.info(f"Preprocessed image: {image_path}")

        return cleaned
    
    def _detect_grid(self, image: np.ndarray) -> Optional[np.ndarray]:
        """Detect the 9x9 Sudoku grid corners"""
        # Detect lines using Hough transform
        lines = cv2.HoughLinesP(
            image, 1, np.pi/180, threshold=100, 
            minLineLength=100, maxLineGap=10
        )
        
        if lines is None:
            return None
        
        # Filter and group lines
        horizontal_lines = []
        vertical_lines = []
        
        for line in lines:
            x1, y1, x2, y2 = line[0]
            
            # Determine if line is horizontal or vertical
            if abs(y2 - y1) < abs(x2 - x1):
                horizontal_lines.append(line[0])
            else:
                vertical_lines.append(line[0])
        
        # Find grid intersections
        intersections = self._find_line_intersections(horizontal_lines, vertical_lines)
        
        if len(intersections) < 4:
            return None
        
        # Find the largest rectangular region (the grid)
        corners = self._find_grid_corners(intersections)
        
        return corners
    
    def _find_line_intersections(self, h_lines: List, v_lines: List) -> List[Tuple[int, int]]:
        """Find intersections between horizontal and vertical lines"""
        intersections = []
        
        for h_line in h_lines:
            for v_line in v_lines:
                x1, y1, x2, y2 = h_line
                x3, y3, x4, y4 = v_line
                
                # Calculate intersection point
                denom = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
                if abs(denom) > 1e-6:  # Avoid division by zero
                    t = ((x1 - x3) * (y3 - y4) - (y1 - y3) * (x3 - x4)) / denom
                    u = -((x1 - x2) * (y1 - y3) - (y1 - y2) * (x1 - x3)) / denom
                    
                    if 0 <= t <= 1 and 0 <= u <= 1:
                        x = int(x1 + t * (x2 - x1))
                        y = int(y1 + t * (y2 - y1))
                        intersections.append((x, y))
        
        return intersections
    
    def _find_grid_corners(self, intersections: List[Tuple[int, int]]) -> np.ndarray:
        """Find the four corners of the Sudoku grid"""
        if len(intersections) < 4:
            return None
        
        # Convert to numpy array for easier manipulation
        points = np.array(intersections)
        
        # Find the bounding rectangle
        rect = cv2.minAreaRect(points)
        corners = cv2.boxPoints(rect)
        corners = np.int8(corners)
        
        # Order corners: top-left, top-right, bottom-right, bottom-left
        corners = self._order_points(corners)
        
        return corners
    
    def _order_points(self, pts: np.ndarray) -> np.ndarray:
        """Order points in the format: top-left, top-right, bottom-right, bottom-left"""
        rect = np.zeros((4, 2), dtype="float32")
        
        # Sum and difference of coordinates
        s = pts.sum(axis=1)
        diff = np.diff(pts, axis=1)
        
        # Top-left point has smallest sum
        rect[0] = pts[np.argmin(s)]
        
        # Bottom-right point has largest sum
        rect[2] = pts[np.argmax(s)]
        
        # Top-right point has smallest difference
        rect[1] = pts[np.argmin(diff)]
        
        # Bottom-left point has largest difference
        rect[3] = pts[np.argmax(diff)]
        
        return rect
    
    def _extract_cells(self, image: np.ndarray, grid_corners: np.ndarray) -> List[Cell]:
        """Extract individual cells from the grid and analyze their content"""
        cells = []
        
        # Calculate cell dimensions
        cell_width = (grid_corners[1][0] - grid_corners[0][0]) // self.grid_size
        cell_height = (grid_corners[3][1] - grid_corners[0][1]) // self.grid_size
        
        for y in range(self.grid_size):
            for x in range(self.grid_size):
                # Calculate cell boundaries
                x1 = int(grid_corners[0][0] + x * cell_width)
                y1 = int(grid_corners[0][1] + y * cell_height)
                x2 = int(x1 + cell_width)
                y2 = int(y1 + cell_height)
                logger.info(f"x1: {x1}, y1: {y1}, x2: {x2}, y2: {y2}")
                # Extract cell image
                cell_image = image[y1:y2, x1:x2]
                logger.info(f"cell image: {cell_image.shape}  x: {x}, y: {y}")
                
                # Analyze cell content
                cell = self._analyze_cell(cell_image, x, y)
                cells.append(cell)
        
        return cells
    
    def _analyze_cell(self, cell_image: np.ndarray, x: int, y: int) -> Cell:
        """Analyze a single cell for numbers and pencil marks"""
        cell = Cell(x=x, y=y)
        
        # Check if cell has content
        if np.sum(cell_image < 128) < 50:  # Threshold for empty cell
            return cell
        
        # Try OCR on the cell
        try:
            # Preprocess cell for OCR
            cell_processed = self._preprocess_cell_for_ocr(cell_image)
            
            # Use Tesseract to recognize text
            text = pytesseract.image_to_string(
                cell_processed, config=self.ocr_config
            ).strip()
            
            # Parse the recognized text
            if text:
                logger.info(f"cell text: {text}")
                self._parse_cell_text(text, cell)
            
        except Exception as e:
            logger.warning(f"OCR failed for cell ({x}, {y}): {str(e)}")
        
        return cell
    
    def _preprocess_cell_for_ocr(self, cell_image: np.ndarray) -> np.ndarray:
        """Preprocess cell image for better OCR results"""
        # Resize cell to larger size for better OCR
        height, width = cell_image.shape
        scale_factor = 4
        resized = cv2.resize(cell_image, (width * scale_factor, height * scale_factor))
        
        # Apply additional noise reduction
        denoised = cv2.medianBlur(resized, 3)
        
        return denoised
    
    def _parse_cell_text(self, text: str, cell: Cell):
        """Parse OCR text to determine if it's a filled number or pencil marks"""
        # Remove non-digit characters
        digits = re.findall(r'\d', text)
        
        if not digits:
            return
        
        if len(digits) == 1:
            # Single digit - likely a filled number
            cell.value = int(digits[0])
            cell.is_filled = True
        else:
            # Multiple digits - likely pencil marks
            cell.pencil_marks = [int(d) for d in digits]
            cell.is_filled = False
    
    def _detect_killer_shapes(self, image: np.ndarray, grid_corners: np.ndarray) -> List[KillerShape]:
        """Detect killer cage shapes defined by dotted lines"""
        shapes = []
        
        # Detect dotted lines (this is a simplified approach)
        # In practice, you'd need more sophisticated line detection
        dotted_lines = self._detect_dotted_lines(image)
        
        # Group lines into shapes and extract sums
        # This is a complex process that would need custom implementation
        # based on the specific visual patterns in your screenshots
        
        return shapes
    
    def _detect_dotted_lines(self, image: np.ndarray) -> List:
        """Detect dotted lines that define killer cages"""
        # This is a placeholder - actual implementation would be more complex
        # You might use contour detection, line detection, or machine learning
        return []
    
    def _visualize_results(self, image: np.ndarray, cells: List[Cell], shapes: List[KillerShape]):
        """Visualize detection results for debugging"""
        if not self.debug:
            return
        
        # Create a copy of the image for visualization
        vis_image = image.copy()
        
        # Draw grid
        for cell in cells:
            x, y = cell.x, cell.y
            # Draw cell boundary
            cv2.rectangle(vis_image, (x*50, y*50), ((x+1)*50, (y+1)*50), (0, 255, 0), 2)
            
            # Draw cell content
            if cell.is_filled and cell.value:
                cv2.putText(vis_image, str(cell.value), 
                           (x*50 + 20, y*50 + 30), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 0, 0), 2)
        
        cv2.imshow("Detection Results", vis_image)
        cv2.waitKey(0)
        cv2.destroyAllWindows()


def main():
    """Example usage"""
    processor = KillerSudokuProcessor(debug=True)
    
    try:
        result = processor.process_image('screenshot.jpg')
        print(json.dumps(result, indent=2))
    except Exception as e:
        logger.error(f"Processing failed: {str(e)}")


if __name__ == "__main__":
    main()
