"""
JSON formatting and validation module for Killer Sudoku processor

This module handles the output formatting and validation of the processed
Killer Sudoku data into structured JSON format.
"""

import json
import logging
from typing import Dict, List, Any, Optional
from dataclasses import asdict
import jsonschema
from jsonschema import validate, ValidationError

logger = logging.getLogger(__name__)

class KillerSudokuJSONFormatter:
    """
    Handles formatting and validation of Killer Sudoku data to JSON
    """
    
    def __init__(self):
        self.schema = self._load_schema()
    
    def _load_schema(self) -> Dict[str, Any]:
        """Load JSON schema for validation"""
        return {
            "$schema": "http://json-schema.org/draft-07/schema#",
            "type": "object",
            "properties": {
                "grid": {
                    "type": "object",
                    "properties": {
                        "cells": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "x": {"type": "integer", "minimum": 0, "maximum": 8},
                                    "y": {"type": "integer", "minimum": 0, "maximum": 8},
                                    "value": {"type": ["integer", "null"], "minimum": 1, "maximum": 9},
                                    "is_filled": {"type": "boolean"},
                                    "pencil_marks": {
                                        "type": "array",
                                        "items": {"type": "integer", "minimum": 1, "maximum": 9}
                                    }
                                },
                                "required": ["x", "y", "is_filled"]
                            }
                        }
                    },
                    "required": ["cells"]
                },
                "shapes": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "sum": {"type": ["integer", "null"], "minimum": 1, "maximum": 45},
                            "cells": {
                                "type": "array",
                                "items": {
                                    "type": "array",
                                    "items": {"type": "integer"},
                                    "minItems": 2,
                                    "maxItems": 2
                                }
                            }
                        },
                        "required": ["cells"]
                    }
                },
                "metadata": {
                    "type": "object",
                    "properties": {
                        "processing_timestamp": {"type": "string", "format": "date-time"},
                        "confidence_score": {"type": "number", "minimum": 0, "maximum": 1},
                        "image_dimensions": {
                            "type": "object",
                            "properties": {
                                "width": {"type": "integer"},
                                "height": {"type": "integer"}
                            }
                        },
                        "detection_stats": {
                            "type": "object",
                            "properties": {
                                "total_cells_detected": {"type": "integer"},
                                "filled_cells_count": {"type": "integer"},
                                "pencil_mark_cells_count": {"type": "integer"},
                                "shapes_detected": {"type": "integer"}
                            }
                        }
                    }
                }
            },
            "required": ["grid", "shapes"]
        }
    
    def format_output(self, 
                     cells: List[Any], 
                     shapes: List[Any], 
                     metadata: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Format the processed data into structured JSON
        
        Args:
            cells: List of Cell objects
            shapes: List of KillerShape objects
            metadata: Optional metadata dictionary
            
        Returns:
            Formatted JSON data
        """
        try:
            # Convert cells to dictionary format
            formatted_cells = []
            for cell in cells:
                cell_dict = {
                    "x": cell.x,
                    "y": cell.y,
                    "value": cell.value,
                    "is_filled": cell.is_filled,
                    "pencil_marks": cell.pencil_marks if hasattr(cell, 'pencil_marks') else []
                }
                formatted_cells.append(cell_dict)
            
            # Convert shapes to dictionary format
            formatted_shapes = []
            for shape in shapes:
                shape_dict = {
                    "sum": shape.sum_value if hasattr(shape, 'sum_value') else shape.sum,
                    "cells": shape.cells
                }
                formatted_shapes.append(shape_dict)
            
            # Create base structure
            output = {
                "grid": {
                    "cells": formatted_cells
                },
                "shapes": formatted_shapes
            }
            
            # Add metadata if provided
            if metadata:
                output["metadata"] = metadata
            else:
                # Generate default metadata
                output["metadata"] = self._generate_metadata(cells, shapes)
            
            # Validate the output
            self.validate_output(output)
            
            logger.info("Successfully formatted output JSON")
            return output
            
        except Exception as e:
            logger.error(f"Error formatting output: {str(e)}")
            raise
    
    def _generate_metadata(self, cells: List[Any], shapes: List[Any]) -> Dict[str, Any]:
        """Generate metadata about the processing"""
        from datetime import datetime
        
        filled_cells = sum(1 for cell in cells if cell.is_filled and cell.value)
        pencil_mark_cells = sum(1 for cell in cells if cell.pencil_marks)
        
        return {
            "processing_timestamp": datetime.now().isoformat(),
            "confidence_score": self._calculate_confidence_score(cells, shapes),
            "detection_stats": {
                "total_cells_detected": len(cells),
                "filled_cells_count": filled_cells,
                "pencil_mark_cells_count": pencil_mark_cells,
                "shapes_detected": len(shapes)
            }
        }
    
    def _calculate_confidence_score(self, cells: List[Any], shapes: List[Any]) -> float:
        """Calculate overall confidence score for the detection"""
        if not cells:
            return 0.0
        
        # Base confidence on various factors
        total_cells = len(cells)
        detected_content = sum(1 for cell in cells if cell.is_filled or cell.pencil_marks)
        
        # Content detection rate
        content_score = detected_content / total_cells if total_cells > 0 else 0
        
        # Shape detection quality (simplified)
        shape_score = min(1.0, len(shapes) / 10.0) if shapes else 0.5
        
        # Overall confidence
        confidence = (content_score * 0.7) + (shape_score * 0.3)
        
        return round(confidence, 3)
    
    def validate_output(self, data: Dict[str, Any]) -> bool:
        """
        Validate the output JSON against the schema
        
        Args:
            data: The JSON data to validate
            
        Returns:
            True if valid, raises ValidationError if invalid
        """
        try:
            validate(instance=data, schema=self.schema)
            logger.info("JSON output validation successful")
            return True
            
        except ValidationError as e:
            logger.error(f"JSON validation failed: {e.message}")
            raise
    
    def save_to_file(self, data: Dict[str, Any], filename: str) -> None:
        """
        Save formatted JSON to file
        
        Args:
            data: The JSON data to save
            filename: Output filename
        """
        try:
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            
            logger.info(f"Successfully saved JSON to {filename}")
            
        except Exception as e:
            logger.error(f"Error saving JSON to file: {str(e)}")
            raise
    
    def load_from_file(self, filename: str) -> Dict[str, Any]:
        """
        Load and validate JSON from file
        
        Args:
            filename: Input filename
            
        Returns:
            Validated JSON data
        """
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Validate loaded data
            self.validate_output(data)
            
            logger.info(f"Successfully loaded and validated JSON from {filename}")
            return data
            
        except Exception as e:
            logger.error(f"Error loading JSON from file: {str(e)}")
            raise
    
    def pretty_print(self, data: Dict[str, Any]) -> str:
        """
        Return a pretty-printed JSON string
        
        Args:
            data: The JSON data to format
            
        Returns:
            Pretty-printed JSON string
        """
        return json.dumps(data, indent=2, ensure_ascii=False)
    
    def get_summary(self, data: Dict[str, Any]) -> str:
        """
        Generate a human-readable summary of the processed data
        
        Args:
            data: The JSON data to summarize
            
        Returns:
            Summary string
        """
        cells = data.get("grid", {}).get("cells", [])
        shapes = data.get("shapes", [])
        metadata = data.get("metadata", {})
        
        filled_cells = sum(1 for cell in cells if cell.get("is_filled") and cell.get("value"))
        pencil_cells = sum(1 for cell in cells if cell.get("pencil_marks"))
        empty_cells = len(cells) - filled_cells - pencil_cells
        
        confidence = metadata.get("confidence_score", 0)
        
        summary = f"""
Killer Sudoku Processing Summary
===============================
Total Cells: {len(cells)}
- Filled Cells: {filled_cells}
- Pencil Mark Cells: {pencil_cells}
- Empty Cells: {empty_cells}

Killer Shapes: {len(shapes)}
- Shapes with Sums: {sum(1 for shape in shapes if shape.get('sum'))}

Processing Confidence: {confidence:.1%}
        """.strip()
        
        return summary


class JSONValidator:
    """
    Standalone JSON validator for Killer Sudoku data
    """
    
    @staticmethod
    def validate_killer_sudoku_json(json_data: Dict[str, Any]) -> List[str]:
        """
        Validate Killer Sudoku JSON and return list of errors
        
        Args:
            json_data: JSON data to validate
            
        Returns:
            List of validation errors (empty if valid)
        """
        errors = []
        
        # Check required top-level keys
        if "grid" not in json_data:
            errors.append("Missing required 'grid' key")
        
        if "shapes" not in json_data:
            errors.append("Missing required 'shapes' key")
        
        if not json_data.get("grid", {}).get("cells"):
            errors.append("Grid must contain cells array")
        
        # Validate cells
        cells = json_data.get("grid", {}).get("cells", [])
        for i, cell in enumerate(cells):
            if not isinstance(cell, dict):
                errors.append(f"Cell {i} must be a dictionary")
                continue
            
            # Check required cell properties
            if "x" not in cell or "y" not in cell:
                errors.append(f"Cell {i} missing x,y coordinates")
            
            # Validate coordinates
            if "x" in cell and (cell["x"] < 0 or cell["x"] > 8):
                errors.append(f"Cell {i} has invalid x coordinate: {cell['x']}")
            
            if "y" in cell and (cell["y"] < 0 or cell["y"] > 8):
                errors.append(f"Cell {i} has invalid y coordinate: {cell['y']}")
            
            # Validate value
            if "value" in cell and cell["value"] is not None:
                if not isinstance(cell["value"], int) or cell["value"] < 1 or cell["value"] > 9:
                    errors.append(f"Cell {i} has invalid value: {cell['value']}")
            
            # Validate pencil marks
            if "pencil_marks" in cell:
                if not isinstance(cell["pencil_marks"], list):
                    errors.append(f"Cell {i} pencil_marks must be a list")
                else:
                    for mark in cell["pencil_marks"]:
                        if not isinstance(mark, int) or mark < 1 or mark > 9:
                            errors.append(f"Cell {i} has invalid pencil mark: {mark}")
        
        # Validate shapes
        shapes = json_data.get("shapes", [])
        for i, shape in enumerate(shapes):
            if not isinstance(shape, dict):
                errors.append(f"Shape {i} must be a dictionary")
                continue
            
            # Check required shape properties
            if "cells" not in shape:
                errors.append(f"Shape {i} missing cells array")
            
            # Validate cells in shape
            if "cells" in shape:
                if not isinstance(shape["cells"], list):
                    errors.append(f"Shape {i} cells must be a list")
                else:
                    for j, cell_coords in enumerate(shape["cells"]):
                        if not isinstance(cell_coords, list) or len(cell_coords) != 2:
                            errors.append(f"Shape {i} cell {j} must be [x, y] coordinates")
                        else:
                            x, y = cell_coords
                            if not isinstance(x, int) or not isinstance(y, int):
                                errors.append(f"Shape {i} cell {j} coordinates must be integers")
                            elif x < 0 or x > 8 or y < 0 or y > 8:
                                errors.append(f"Shape {i} cell {j} has invalid coordinates: [{x}, {y}]")
            
            # Validate sum
            if "sum" in shape and shape["sum"] is not None:
                if not isinstance(shape["sum"], int) or shape["sum"] < 1 or shape["sum"] > 45:
                    errors.append(f"Shape {i} has invalid sum: {shape['sum']}")
        
        return errors


def main():
    """Example usage of the JSON formatter"""
    formatter = KillerSudokuJSONFormatter()
    
    # Example data
    sample_cells = [
        {"x": 0, "y": 0, "value": 5, "is_filled": True, "pencil_marks": []},
        {"x": 1, "y": 0, "value": None, "is_filled": False, "pencil_marks": [2, 7]}
    ]
    
    sample_shapes = [
        {"sum": 15, "cells": [[0, 0], [1, 0]]},
        {"sum": None, "cells": [[2, 0], [3, 0]]}
    ]
    
    # Format output
    output = formatter.format_output(sample_cells, sample_shapes)
    
    # Print summary
    print(formatter.get_summary(output))
    print("\nFormatted JSON:")
    print(formatter.pretty_print(output))


if __name__ == "__main__":
    main()
