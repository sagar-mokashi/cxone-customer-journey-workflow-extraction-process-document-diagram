"""
Attach workflow diagram images to the end of a PDF file.
Creates a new PDF with original content + workflow images appended.
"""

import os
import sys
from pathlib import Path
import fitz  # PyMuPDF
from PIL import Image

def attach_images_to_pdf(pdf_path, image_files, output_path=None):
    """
    Attach images to the end of a PDF file.
    
    Args:
        pdf_path: Path to the original PDF file
        image_files: List of image file paths or single image file path (string)
        output_path: Path for the output PDF (default: original_name_with_diagrams.pdf)
        
    Returns:
        Path to the created PDF file
    """
    
    # Validate inputs
    if not os.path.exists(pdf_path):
        print(f"[ERROR] PDF file not found: {pdf_path}")
        return None
    
    # Convert single image file to list
    if isinstance(image_files, str):
        image_files = [image_files]
    
    # Validate image files
    validated_images = []
    for img_file in image_files:
        if not os.path.exists(img_file):
            print(f"[WARNING] Image file not found: {img_file}")
            continue
        validated_images.append(img_file)
    
    if not validated_images:
        print(f"[ERROR] No valid image files provided")
        return None
    
    image_files = validated_images
    print(f"[INFO] Found {len(image_files)} images to attach")
    
    # Set output path
    if output_path is None:
        pdf_name = os.path.splitext(os.path.basename(pdf_path))[0]
        pdf_dir = os.path.dirname(pdf_path)
        output_path = os.path.join(pdf_dir, f"{pdf_name}_with_diagrams.pdf")
    
    try:
        # Open the original PDF
        print(f"\n[Step 1] Opening PDF: {pdf_path}")
        doc = fitz.open(pdf_path)
        original_page_count = len(doc)
        print(f"[OK] PDF has {original_page_count} pages")
        
        # Process each image and add to PDF
        print(f"\n[Step 2] Attaching {len(image_files)} images...")
        for idx, image_path in enumerate(image_files, 1):
            try:
                # Open image to get dimensions
                img = Image.open(image_path)
                img_width, img_height = img.size
                print(f"  [{idx}/{len(image_files)}] Adding: {os.path.basename(image_path)} ({img_width}x{img_height})")
                
                # Use standard A4 page size (8.5 x 11 inches = 612 x 792 points)
                # Or Letter size: 8.5 x 11 inches
                A4_WIDTH = 612
                A4_HEIGHT = 792
                
                # Create a new blank page with A4 dimensions
                new_page = doc.new_page(width=A4_WIDTH, height=A4_HEIGHT)
                
                # Calculate scaling to fit image on page while maintaining aspect ratio
                # Leave small margins (20 points on each side)
                margin = 20
                available_width = A4_WIDTH - (2 * margin)
                available_height = A4_HEIGHT - (2 * margin)
                
                # Calculate scale factor to fit image
                scale_x = available_width / img_width
                scale_y = available_height / img_height
                scale = min(scale_x, scale_y)
                
                # Calculate final image dimensions
                final_width = img_width * scale
                final_height = img_height * scale
                
                # Center image on page
                x_offset = (A4_WIDTH - final_width) / 2
                y_offset = (A4_HEIGHT - final_height) / 2
                
                # Insert image in the center of the page
                new_page.insert_image(
                    fitz.Rect(x_offset, y_offset, x_offset + final_width, y_offset + final_height),
                    filename=str(image_path)
                )
                
            except Exception as e:
                print(f"  [ERROR] Failed to add {os.path.basename(image_path)}: {e}")
                continue
        
        # Save the combined PDF
        print(f"\n[Step 3] Saving combined PDF...")
        doc.save(output_path)
        doc.close()
        
        final_page_count = original_page_count + len(image_files)
        print(f"[OK] PDF saved: {output_path}")
        print(f"[OK] Original pages: {original_page_count} + New pages: {len(image_files)} = Total: {final_page_count}")
        
        return output_path
        
    except Exception as e:
        print(f"[ERROR] Failed to create combined PDF: {e}")
        return None


def main():
    """Main function with hardcoded variables."""
    
    # Configuration - Edit these variables
    pdf_path = "../process_docs/Service-Desk.pdf"
    image_files = [
        "../process_docs/wf.png",
        # Add more image file paths here as needed
        # "../process_docs/workflow_images/page_23_diagram_mermaid.png",
        # "../process_docs/workflow_images/page_25_diagram_mermaid.png",
    ]
    output_path = None  # If None, will auto-generate as 'original_name_with_diagrams.pdf'
    
    print(f"\n{'='*80}")
    print("ATTACH WORKFLOW IMAGES TO PDF")
    print(f"{'='*80}\n")
    
    result = attach_images_to_pdf(pdf_path, image_files, output_path)
    
    if result:
        print(f"\n{'='*80}")
        print("SUCCESS: Images attached to PDF")
        print(f"{'='*80}\n")
    else:
        print(f"\n{'='*80}")
        print("FAILED: Could not attach images")
        print(f"{'='*80}\n")


if __name__ == "__main__":
    main()
