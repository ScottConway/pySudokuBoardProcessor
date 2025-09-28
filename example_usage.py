#!/usr/bin/env python3
"""
Example usage script for Killer Sudoku Screenshot Processor

This script demonstrates how to use the KillerSudokuProcessor to analyze
screenshots and extract game state into JSON format.
"""

import os
import sys
import json
import logging
from pathlib import Path

# Add current directory to path for imports
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from killer_sudoku_processor import KillerSudokuProcessor
from advanced_shape_detector import AdvancedShapeDetector
from json_formatter import KillerSudokuJSONFormatter, JSONValidator

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def process_single_image(image_path: str, output_path: str = None, debug: bool = False):
    """
    Process a single Killer Sudoku screenshot
    
    Args:
        image_path: Path to the screenshot
        output_path: Optional output path for JSON file
        debug: Enable debug visualization
    """
    try:
        logger.info(f"Processing image: {image_path}")
        
        # Initialize processor
        processor = KillerSudokuProcessor(debug=debug)
        
        # Process the image
        result = processor.process_image(image_path)

        logger.info(f"Processed image result: {result}")
        # Format and validate output
        formatter = KillerSudokuJSONFormatter()
        
        # Extract cells and shapes from result
        cells = result.get("grid", {}).get("cells", [])
        shapes = result.get("shapes", [])
        
        # Format with additional metadata
        metadata = {
            "source_image": image_path,
            "processing_method": "opencv_tesseract",
            "debug_mode": debug
        }
        
        formatted_output = formatter.format_output(cells, shapes, metadata)
        
        # Save to file if output path specified
        if output_path:
            formatter.save_to_file(formatted_output, output_path)
            logger.info(f"Results saved to: {output_path}")
        
        # Print summary
        print("\n" + "="*50)
        print("PROCESSING SUMMARY")
        print("="*50)
        print(formatter.get_summary(formatted_output))
        
        # Print formatted JSON
        print("\n" + "="*50)
        print("JSON OUTPUT")
        print("="*50)
        print(formatter.pretty_print(formatted_output))
        
        return formatted_output
        
    except Exception as e:
        logger.error(f"Error processing image: {str(e)}")
        raise

def validate_json_file(json_path: str):
    """
    Validate a JSON file against the Killer Sudoku schema
    
    Args:
        json_path: Path to JSON file to validate
    """
    try:
        logger.info(f"Validating JSON file: {json_path}")
        
        formatter = KillerSudokuJSONFormatter()
        data = formatter.load_from_file(json_path)
        
        print(f"✅ JSON file {json_path} is valid!")
        print(formatter.get_summary(data))
        
    except Exception as e:
        logger.error(f"JSON validation failed: {str(e)}")
        print(f"❌ JSON file {json_path} is invalid: {str(e)}")

def batch_process_images(input_dir: str, output_dir: str = None, debug: bool = False):
    """
    Process multiple images in a directory
    
    Args:
        input_dir: Directory containing input images
        output_dir: Directory for output JSON files (optional)
        debug: Enable debug mode
    """
    input_path = Path(input_dir)
    if not input_path.exists():
        raise ValueError(f"Input directory does not exist: {input_dir}")
    
    if output_dir:
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
    
    # Supported image formats
    image_extensions = {'.jpg', '.jpeg', '.png', '.bmp', '.tiff'}
    
    # Find all image files
    image_files = []
    for ext in image_extensions:
        image_files.extend(input_path.glob(f"*{ext}"))
        image_files.extend(input_path.glob(f"*{ext.upper()}"))
    
    if not image_files:
        logger.warning(f"No image files found in {input_dir}")
        return
    
    logger.info(f"Found {len(image_files)} image files to process")
    
    results = []
    for image_file in image_files:
        try:
            # Determine output filename
            if output_dir:
                output_file = output_path / f"{image_file.stem}.json"
            else:
                output_file = None
            
            # Process image
            result = process_single_image(str(image_file), str(output_file) if output_file else None, debug)
            results.append({
                "input_file": str(image_file),
                "output_file": str(output_file) if output_file else None,
                "success": True,
                "cells_detected": len(result.get("grid", {}).get("cells", [])),
                "shapes_detected": len(result.get("shapes", []))
            })
            
        except Exception as e:
            logger.error(f"Failed to process {image_file}: {str(e)}")
            results.append({
                "input_file": str(image_file),
                "output_file": None,
                "success": False,
                "error": str(e)
            })
    
    # Print batch processing summary
    print("\n" + "="*60)
    print("BATCH PROCESSING SUMMARY")
    print("="*60)
    
    successful = sum(1 for r in results if r["success"])
    failed = len(results) - successful
    
    print(f"Total files: {len(results)}")
    print(f"Successful: {successful}")
    print(f"Failed: {failed}")
    
    if failed > 0:
        print("\nFailed files:")
        for result in results:
            if not result["success"]:
                print(f"  - {result['input_file']}: {result['error']}")
    
    return results

def interactive_mode():
    """
    Interactive mode for testing the processor
    """
    print("Killer Sudoku Screenshot Processor - Interactive Mode")
    print("="*55)
    
    while True:
        print("\nOptions:")
        print("1. Process single image")
        print("2. Batch process directory")
        print("3. Validate JSON file")
        print("4. Exit")
        
        choice = input("\nEnter your choice (1-4): ").strip()
        
        if choice == "1":
            image_path = input("Enter image path: ").strip()
            if not os.path.exists(image_path):
                print("❌ File does not exist!")
                continue
            
            debug = input("Enable debug mode? (y/n): ").strip().lower() == 'y'
            output_path = input("Output JSON path (optional): ").strip() or None
            
            try:
                process_single_image(image_path, output_path, debug)
            except Exception as e:
                print(f"❌ Error: {str(e)}")
        
        elif choice == "2":
            input_dir = input("Enter input directory: ").strip()
            if not os.path.exists(input_dir):
                print("❌ Directory does not exist!")
                continue
            
            output_dir = input("Output directory (optional): ").strip() or None
            debug = input("Enable debug mode? (y/n): ").strip().lower() == 'y'
            
            try:
                batch_process_images(input_dir, output_dir, debug)
            except Exception as e:
                print(f"❌ Error: {str(e)}")
        
        elif choice == "3":
            json_path = input("Enter JSON file path: ").strip()
            if not os.path.exists(json_path):
                print("❌ File does not exist!")
                continue
            
            try:
                validate_json_file(json_path)
            except Exception as e:
                print(f"❌ Error: {str(e)}")
        
        elif choice == "4":
            print("Goodbye!")
            break
        
        else:
            print("❌ Invalid choice. Please enter 1-4.")

def main():
    """
    Main function with command line argument parsing
    """
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Process Killer Sudoku screenshots into JSON format",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python example_usage.py image.jpg                    # Process single image
  python example_usage.py image.jpg -o output.json     # Process with output file
  python example_usage.py -d input_dir -o output_dir   # Batch process directory
  python example_usage.py --interactive                # Interactive mode
  python example_usage.py --validate file.json         # Validate JSON file
        """
    )
    
    parser.add_argument("input", nargs="?", help="Input image file or directory")
    parser.add_argument("-o", "--output", help="Output JSON file or directory")
    parser.add_argument("-d", "--debug", action="store_true", help="Enable debug mode")
    parser.add_argument("--interactive", action="store_true", help="Run in interactive mode")
    parser.add_argument("--validate", help="Validate a JSON file")
    parser.add_argument("-v", "--verbose", action="store_true", help="Verbose logging")
    
    args = parser.parse_args()
    
    # Set logging level
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    try:
        if args.interactive:
            interactive_mode()
        elif args.validate:
            validate_json_file(args.validate)
        elif args.input:
            if os.path.isfile(args.input):
                # Process single file
                process_single_image(args.input, args.output, args.debug)
            elif os.path.isdir(args.input):
                # Process directory
                batch_process_images(args.input, args.output, args.debug)
            else:
                print(f"❌ Input path does not exist: {args.input}")
                sys.exit(1)
        else:
            parser.print_help()
            sys.exit(1)
            
    except KeyboardInterrupt:
        print("\n\nOperation cancelled by user.")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}")
        print(f"❌ Error: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    main()
