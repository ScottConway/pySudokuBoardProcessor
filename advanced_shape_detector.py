"""
Advanced shape detection module for Killer Sudoku cages

This module provides sophisticated algorithms for detecting killer cage shapes
defined by dotted lines and extracting their associated sums.
"""

import cv2
import numpy as np
from typing import List, Tuple, Optional, Dict
import logging
from dataclasses import dataclass
from scipy import ndimage
from sklearn.cluster import DBSCAN

logger = logging.getLogger(__name__)

@dataclass
class DottedLine:
    """Represents a detected dotted line segment"""
    start: Tuple[int, int]
    end: Tuple[int, int]
    confidence: float
    length: float

@dataclass
class KillerCage:
    """Represents a detected killer cage"""
    shape_id: int
    sum_value: Optional[int]
    cells: List[Tuple[int, int]]
    boundary_lines: List[DottedLine]
    confidence: float

class AdvancedShapeDetector:
    """
    Advanced detector for killer cage shapes in Killer Sudoku
    """
    
    def __init__(self, debug: bool = False):
        self.debug = debug
        self.min_line_length = 20
        self.max_line_gap = 15
        self.dotted_line_threshold = 0.3
        
    def detect_killer_shapes(self, image: np.ndarray, grid_corners: np.ndarray) -> List[KillerCage]:
        """
        Detect all killer cage shapes in the image
        
        Args:
            image: Preprocessed binary image
            grid_corners: Corners of the detected Sudoku grid
            
        Returns:
            List of detected killer cages
        """
        try:
            # Step 1: Detect dotted lines
            dotted_lines = self._detect_dotted_lines(image)
            logger.info(f"Detected {len(dotted_lines)} dotted line segments")
            
            # Step 2: Connect line segments into continuous lines
            connected_lines = self._connect_line_segments(dotted_lines)
            logger.info(f"Connected into {len(connected_lines)} continuous lines")
            
            # Step 3: Find closed shapes
            shapes = self._find_closed_shapes(connected_lines, grid_corners)
            logger.info(f"Found {len(shapes)} closed shapes")
            
            # Step 4: Extract sums from shapes
            cages = self._extract_sums_from_shapes(shapes, image)
            logger.info(f"Created {len(cages)} killer cages")
            
            # Step 5: Map shapes to grid cells
            final_cages = self._map_shapes_to_cells(cages, grid_corners)
            
            if self.debug:
                self._visualize_detection(image, dotted_lines, final_cages)
            
            return final_cages
            
        except Exception as e:
            logger.error(f"Shape detection failed: {str(e)}")
            return []
    
    def _detect_dotted_lines(self, image: np.ndarray) -> List[DottedLine]:
        """Detect dotted line segments using advanced computer vision techniques"""
        dotted_lines = []
        
        # Method 1: Morphological operations for dotted line detection
        kernel_horizontal = np.array([[1, 1, 1, 1, 1]], dtype=np.uint8)
        kernel_vertical = np.array([[1], [1], [1], [1], [1]], dtype=np.uint8)
        
        # Detect horizontal dotted lines
        horizontal_lines = cv2.morphologyEx(image, cv2.MORPH_OPEN, kernel_horizontal)
        h_contours, _ = cv2.findContours(horizontal_lines, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        for contour in h_contours:
            if cv2.contourArea(contour) > self.min_line_length:
                line = self._contour_to_line(contour, 'horizontal')
                if line:
                    dotted_lines.append(line)
        
        # Detect vertical dotted lines
        vertical_lines = cv2.morphologyEx(image, cv2.MORPH_OPEN, kernel_vertical)
        v_contours, _ = cv2.findContours(vertical_lines, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        for contour in v_contours:
            if cv2.contourArea(contour) > self.min_line_length:
                line = self._contour_to_line(contour, 'vertical')
                if line:
                    dotted_lines.append(line)
        
        # Method 2: Hough line detection with filtering
        lines = cv2.HoughLinesP(
            image, 1, np.pi/180, threshold=50,
            minLineLength=self.min_line_length, maxLineGap=self.max_line_gap
        )
        
        if lines is not None:
            for line in lines:
                x1, y1, x2, y2 = line[0]
                
                # Check if this looks like a dotted line
                if self._is_dotted_line_segment(image, x1, y1, x2, y2):
                    dotted_line = DottedLine(
                        start=(x1, y1),
                        end=(x2, y2),
                        confidence=self._calculate_line_confidence(image, x1, y1, x2, y2),
                        length=np.sqrt((x2-x1)**2 + (y2-y1)**2)
                    )
                    dotted_lines.append(dotted_line)
        
        return dotted_lines
    
    def _contour_to_line(self, contour: np.ndarray, orientation: str) -> Optional[DottedLine]:
        """Convert contour to dotted line representation"""
        # Fit a line to the contour
        if len(contour) < 2:
            return None
        
        # Get bounding rectangle
        rect = cv2.minAreaRect(contour)
        box = cv2.boxPoints(rect)
        box = np.int0(box)
        
        # Find the two extreme points
        if orientation == 'horizontal':
            # Find leftmost and rightmost points
            leftmost = tuple(box[box[:, 0].argmin()])
            rightmost = tuple(box[box[:, 0].argmax()])
            start, end = leftmost, rightmost
        else:
            # Find topmost and bottommost points
            topmost = tuple(box[box[:, 1].argmin()])
            bottommost = tuple(box[box[:, 1].argmax()])
            start, end = topmost, bottommost
        
        length = np.sqrt((end[0] - start[0])**2 + (end[1] - start[1])**2)
        
        return DottedLine(
            start=start,
            end=end,
            confidence=0.8,  # Could be calculated more precisely
            length=length
        )
    
    def _is_dotted_line_segment(self, image: np.ndarray, x1: int, y1: int, x2: int, y2: int) -> bool:
        """Check if a line segment appears to be dotted"""
        # Sample points along the line
        num_samples = max(10, int(np.sqrt((x2-x1)**2 + (y2-y1)**2) / 5))
        x_samples = np.linspace(x1, x2, num_samples, dtype=int)
        y_samples = np.linspace(y1, y2, num_samples, dtype=int)
        
        # Count how many pixels are actually white (indicating gaps in dotted line)
        white_count = 0
        for x, y in zip(x_samples, y_samples):
            if 0 <= x < image.shape[1] and 0 <= y < image.shape[0]:
                if image[y, x] > 128:  # White pixel
                    white_count += 1
        
        # If more than threshold are white, it's likely a dotted line
        return (white_count / num_samples) > self.dotted_line_threshold
    
    def _calculate_line_confidence(self, image: np.ndarray, x1: int, y1: int, x2: int, y2: int) -> float:
        """Calculate confidence score for a detected line"""
        # This is a simplified confidence calculation
        # In practice, you might consider factors like:
        # - Line straightness
        # - Consistency of gaps
        # - Length relative to expected cell size
        length = np.sqrt((x2-x1)**2 + (y2-y1)**2)
        return min(1.0, length / 50.0)  # Normalize by expected cell size
    
    def _connect_line_segments(self, dotted_lines: List[DottedLine]) -> List[DottedLine]:
        """Connect nearby line segments into continuous lines"""
        if not dotted_lines:
            return []
        
        connected_lines = []
        used_lines = set()
        
        for i, line1 in enumerate(dotted_lines):
            if i in used_lines:
                continue
            
            # Start with this line
            current_line = line1
            used_lines.add(i)
            
            # Look for connected lines
            while True:
                best_connection = None
                best_distance = float('inf')
                
                for j, line2 in enumerate(dotted_lines):
                    if j in used_lines:
                        continue
                    
                    # Check if lines are approximately parallel and close
                    if self._are_lines_connectable(current_line, line2):
                        distance = self._line_distance(current_line, line2)
                        if distance < best_distance and distance < self.max_line_gap:
                            best_distance = distance
                            best_connection = (j, line2)
                
                if best_connection:
                    j, line2 = best_connection
                    current_line = self._merge_lines(current_line, line2)
                    used_lines.add(j)
                else:
                    break
            
            connected_lines.append(current_line)
        
        return connected_lines
    
    def _are_lines_connectable(self, line1: DottedLine, line2: DottedLine) -> bool:
        """Check if two lines can be connected"""
        # Calculate angles
        angle1 = np.arctan2(line1.end[1] - line1.start[1], line1.end[0] - line1.start[0])
        angle2 = np.arctan2(line2.end[1] - line2.start[1], line2.end[0] - line2.start[0])
        
        # Check if angles are similar (within 30 degrees)
        angle_diff = abs(angle1 - angle2)
        angle_diff = min(angle_diff, 2*np.pi - angle_diff)
        
        return angle_diff < np.pi/6  # 30 degrees
    
    def _line_distance(self, line1: DottedLine, line2: DottedLine) -> float:
        """Calculate minimum distance between two lines"""
        # Calculate distance between line endpoints
        distances = [
            np.sqrt((line1.start[0] - line2.start[0])**2 + (line1.start[1] - line2.start[1])**2),
            np.sqrt((line1.start[0] - line2.end[0])**2 + (line1.start[1] - line2.end[1])**2),
            np.sqrt((line1.end[0] - line2.start[0])**2 + (line1.end[1] - line2.start[1])**2),
            np.sqrt((line1.end[0] - line2.end[0])**2 + (line1.end[1] - line2.end[1])**2)
        ]
        
        return min(distances)
    
    def _merge_lines(self, line1: DottedLine, line2: DottedLine) -> DottedLine:
        """Merge two lines into one"""
        # Find the two most distant endpoints
        all_points = [line1.start, line1.end, line2.start, line2.end]
        max_distance = 0
        best_pair = None
        
        for i in range(len(all_points)):
            for j in range(i+1, len(all_points)):
                distance = np.sqrt((all_points[i][0] - all_points[j][0])**2 + 
                                 (all_points[i][1] - all_points[j][1])**2)
                if distance > max_distance:
                    max_distance = distance
                    best_pair = (all_points[i], all_points[j])
        
        return DottedLine(
            start=best_pair[0],
            end=best_pair[1],
            confidence=(line1.confidence + line2.confidence) / 2,
            length=max_distance
        )
    
    def _find_closed_shapes(self, lines: List[DottedLine], grid_corners: np.ndarray) -> List[List[DottedLine]]:
        """Find closed shapes formed by connected lines"""
        shapes = []
        
        # This is a simplified approach - in practice, you'd need more sophisticated
        # algorithms to find closed shapes from line segments
        
        # Group lines that form closed shapes
        used_lines = set()
        
        for i, line1 in enumerate(lines):
            if i in used_lines:
                continue
            
            shape_lines = [line1]
            used_lines.add(i)
            
            # Try to find connected lines that form a closed shape
            # This is a complex graph problem that would need proper implementation
            
            if len(shape_lines) >= 3:  # Minimum for a closed shape
                shapes.append(shape_lines)
        
        return shapes
    
    def _extract_sums_from_shapes(self, shapes: List[List[DottedLine]], image: np.ndarray) -> List[KillerCage]:
        """Extract sum values from killer cage shapes"""
        cages = []
        
        for i, shape_lines in enumerate(shapes):
            # Find the region inside the shape
            shape_region = self._get_shape_region(shape_lines, image.shape)
            
            # Look for sum numbers near the shape
            sum_value = self._find_sum_near_shape(shape_region, image)
            
            cage = KillerCage(
                shape_id=i,
                sum_value=sum_value,
                cells=[],  # Will be filled later
                boundary_lines=shape_lines,
                confidence=0.8
            )
            
            cages.append(cage)
        
        return cages
    
    def _get_shape_region(self, shape_lines: List[DottedLine], image_shape: Tuple[int, int]) -> np.ndarray:
        """Get the region enclosed by shape lines"""
        # Create a mask for the shape region
        mask = np.zeros(image_shape, dtype=np.uint8)
        
        # Draw the shape boundary
        for line in shape_lines:
            cv2.line(mask, line.start, line.end, 255, 2)
        
        # Fill the shape
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if contours:
            cv2.fillPoly(mask, contours, 255)
        
        return mask
    
    def _find_sum_near_shape(self, shape_region: np.ndarray, image: np.ndarray) -> Optional[int]:
        """Find the sum value associated with a shape"""
        # This is a placeholder - actual implementation would use OCR
        # to find numbers near the shape boundary
        
        # For now, return None - this would need OCR integration
        return None
    
    def _map_shapes_to_cells(self, cages: List[KillerCage], grid_corners: np.ndarray) -> List[KillerCage]:
        """Map killer cage shapes to grid cell coordinates"""
        # Calculate cell dimensions
        cell_width = (grid_corners[1][0] - grid_corners[0][0]) // 9
        cell_height = (grid_corners[3][1] - grid_corners[0][1]) // 9
        
        for cage in cages:
            cage.cells = []
            
            # For each shape, determine which grid cells it contains
            # This is a simplified approach - you'd need more sophisticated
            # point-in-polygon testing
            
            for x in range(9):
                for y in range(9):
                    cell_center_x = grid_corners[0][0] + x * cell_width + cell_width // 2
                    cell_center_y = grid_corners[0][1] + y * cell_height + cell_height // 2
                    
                    # Check if cell center is inside the cage shape
                    if self._point_in_cage((cell_center_x, cell_center_y), cage):
                        cage.cells.append((x, y))
        
        return cages
    
    def _point_in_cage(self, point: Tuple[int, int], cage: KillerCage) -> bool:
        """Check if a point is inside a killer cage"""
        # Simplified point-in-polygon test
        # In practice, you'd use proper ray casting or winding number algorithms
        
        # For now, return True for demonstration
        # This would need proper implementation based on the cage boundary
        return True
    
    def _visualize_detection(self, image: np.ndarray, lines: List[DottedLine], cages: List[KillerCage]):
        """Visualize detection results for debugging"""
        if not self.debug:
            return
        
        # Create visualization image
        vis_image = cv2.cvtColor(image, cv2.COLOR_GRAY2BGR)
        
        # Draw detected lines
        for line in lines:
            cv2.line(vis_image, line.start, line.end, (0, 255, 0), 2)
        
        # Draw cages
        for cage in cages:
            for line in cage.boundary_lines:
                cv2.line(vis_image, line.start, line.end, (255, 0, 0), 3)
        
        cv2.imshow("Shape Detection Results", vis_image)
        cv2.waitKey(0)
        cv2.destroyAllWindows()
