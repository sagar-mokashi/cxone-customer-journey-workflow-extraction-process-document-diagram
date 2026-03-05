import os
import json
import re
from typing import List, Dict
import fitz  # PyMuPDF
import boto3
import sys
from datetime import datetime

# Add workflow-inference module path for importing validation functions
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'workflow_inference_process_pdf_diagrams'))

try:
    from pdf_image_conversion import extract_pages_as_images, enhance_workflow_image, is_workflow_diagram_page
    from two_stage_mermaid_extraction import is_valid_workflow_page, extract_mermaid_two_stage
    HAS_WORKFLOW_VALIDATION = True
except ImportError as e:
    HAS_WORKFLOW_VALIDATION = False
    print(f"[WARNING] Could not import workflow validation functions: {e}")

try:
    from validate_workflow_images_with_llm import validate_workflow_image_with_nova_lite
    HAS_LLM_VALIDATION = True
except ImportError as e:
    HAS_LLM_VALIDATION = False
    print(f"[WARNING] Could not import LLM validation function: {e}")

# Import the existing download_linked_images functions from extract_worfklow_from_images
try:
    from extract_worfklow_from_images import download_linked_images, process_workflow_image
    HAS_IMAGE_EXTRACTION = True
except ImportError as e:
    HAS_IMAGE_EXTRACTION = False
    print(f"[WARNING] Could not import download_linked_images or process_workflow_image: {e}")



def is_strict_workflow_page(page):
    """
    Stricter validation for workflow diagram pages.
    Only extract pages that are genuinely workflow diagrams, not tables.
    Detects both vector diagrams AND embedded raster images (like PNG diagrams).
    Uses PyMuPDF's table detection to filter out pages with large tables.
    """
    drawings = page.get_drawings()
    text = page.get_text().strip()
    text_length = len(text)
    
    # Check for embedded images (raster diagrams added to PDF)
    has_images = False
    try:
        image_list = page.get_images()
        has_images = len(image_list) > 0
    except:
        pass
    
    # CASE 1: Vector drawing diagram (original behavior)
    if len(drawings) >= 20:
        # Allow diagrams with substantial text (loosened from 1900)
        if text_length > 6000:
            return False
        
        # Count rectangles and lines
        rect_count = sum(1 for d in drawings if 'rect' in d or 'fill' in d)
        line_count = sum(1 for d in drawings if 'lines' in d or 'items' in d)
        
        # Must have both shapes and lines
        if rect_count < 10 or line_count < 10:
            return False
        
        # Check drawing density
        page_area = page.rect.width * page.rect.height
        drawing_density = len(drawings) / (page_area / 10000) if page_area > 0 else 0
        
        # Require moderate density (lowered threshold to capture more workflow types)
        if drawing_density < 0.5:
            return False
        
        # Detect tables using PyMuPDF's find_tables()
        try:
            tables = page.find_tables()
            if tables and tables.tables:
                # Check if any table is too large (data table, not workflow diagram)
                for table in tables.tables:
                    if len(table.cells) > 20:  # Large table = likely a data table, not workflow
                        return False
        except:
            pass
        
        return True
    
    # CASE 2: Raster image diagram (PNG, JPG embedded in PDF)
    # If page has images but very little text, it's likely a workflow diagram image
    elif has_images and text_length < 500:
        return True
    
    return False



def extract_mermaid_from_image(image_path: str) -> tuple:
    """
    Extract Mermaid workflow from image using process_workflow_image function.
    
    Args:
        image_path: Path to workflow diagram image
        
    Returns:
        Tuple of (mermaid_code, workflow_name, workflow_description) or (None, None, None) if failed
    """
    if not HAS_IMAGE_EXTRACTION:
        return None, None, None
    
    try:
        # Call process_workflow_image which now returns the data directly
        mermaid_code, workflow_name, workflow_description = process_workflow_image(image_path)
        return mermaid_code, workflow_name, workflow_description
        
    except Exception as e:
        print(f"      [ERROR] Failed to extract from {os.path.basename(image_path)}: {e}")
        return None, None, None


def create_workflow_sections(pdf_path: str, output_file: str = None, output_dir: str = None, s3_bucket: str = None) -> tuple:
    """
    Main function to extract workflows and create formatted sections.
    Saves to both local file AND S3 bucket.
    
    Args:
        pdf_path: Path to PDF document
        output_file: Optional custom output file path
        output_dir: Optional directory to save images
        s3_bucket: S3 bucket name for saving extracted sections
        
    Returns:
        Tuple of (local_file_path, s3_key)
    """
    
    if not os.path.exists(pdf_path):
        print(f"  PDF file not found: {pdf_path}")
        return None
    
    # Set defaults
    pdf_name = os.path.splitext(os.path.basename(pdf_path))[0]
    
    if output_dir is None:
        # Create subfolder for this PDF inside workflow_images
        base_images_dir = os.path.join(os.path.dirname(pdf_path), "workflow_images")
        output_dir = os.path.join(base_images_dir, pdf_name)
    
    if output_file is None:
        output_file = f"{pdf_name}.txt"
    
    os.makedirs(output_dir, exist_ok=True)
    
    print(f"\n{'='*80}")
    print("WORKFLOW SECTION CREATION")
    print(f"{'='*80}\n")
    
    # Step 1: Extract TOC
    print(f"[1/4] Extracting Table of Contents...")
    toc = extract_toc_from_pdf(pdf_path)
    print(f"  Found {len(toc)} TOC entries\n")
    
    # Step 2: Extract Workflows
    print(f"[2/4] Identifying workflows from TOC...")
    workflows = extract_workflows_from_toc(toc)
    print(f"  Identified {len(workflows)} workflows\n")
    
    if not workflows:
        print("  No text-level workflows found. Will still scan for workflow diagrams...")
        workflows = []  # Empty list, will skip text extraction but still scan for images
    
    # Step 3: Extract Content for Each Workflow
    print(f"[3/4] Extracting workflow content from PDF...")
    all_sections = []
    
    for idx, workflow in enumerate(workflows, 1):
        workflow_name = workflow.get('workflow_name', f'Workflow {idx}')
        start_page = workflow.get('start_page', 1)
        
        # Get TOC entries for boundary detection
        current_toc = find_workflow_toc_entry(workflow, toc)
        next_toc = find_next_toc_entry(workflow, toc, current_toc)
        
        current_toc_title = current_toc.get('title', '') if current_toc else ''
        next_toc_title = next_toc.get('title', '') if next_toc else None
        next_toc_page = next_toc.get('page', None) if next_toc else None
        
        # Calculate end page - INCLUDE the next TOC page so we can extract up to the next heading
        end_page = next_toc_page if next_toc_page else 999
        
        print(f"\n  Workflow {idx}/{len(workflows)}: {workflow_name}")
        print(f"  Pages: {start_page} - {end_page}")
        if next_toc_title:
            print(f"  Next section: '{next_toc_title}' at page {next_toc_page}")
        
        # Extract content with TOC-based boundary detection
        content = extract_workflow_content(
            pdf_path, 
            workflow_name, 
            start_page, 
            end_page,
            current_toc_title=current_toc_title,
            next_toc_title=next_toc_title,
            next_toc_page=next_toc_page
        )
        
        if not content.strip():
            print(f"  ⚠ No content extracted for {workflow_name}")
            continue
        
        print(f"    Extracted {len(content)} characters")
        
        # Note: Images are extracted in the full document scan below (step 3.5)
        # to avoid duplication
        
        # Format section
        section = format_workflow_section(workflow, content, [], pdf_path, extraction_type="text")
        all_sections.append(section)
    
    # Step 3.5: Scan entire document for workflow diagrams (always run, even if no text workflows)
    print(f"\n[3.5/4] Scanning entire document for workflow diagrams...")
    
    all_workflow_images = []
    
    try:
        # Open a fresh document instance for scanning
        doc = fitz.open(pdf_path)
        total_pages = len(doc)
        
        print(f"  Scanning all {total_pages} pages for workflow diagrams and external images...")
        
        for page_num in range(total_pages):
            page = doc[page_num]
            
            # Download external linked images from this page first
            print(f"\n  [Checking page {page_num + 1}/{total_pages}]")
            linked_images = download_linked_images(page, page_num + 1, output_dir)
            if linked_images:
                print(f"    Downloaded {len(linked_images)} external images")
                all_workflow_images.extend(linked_images)
            
            # Check if page is a workflow diagram
            if HAS_WORKFLOW_VALIDATION and is_strict_workflow_page(page):
                # Extract this page as an image
                zoom = 300 / 72
                mat = fitz.Matrix(zoom, zoom)
                pix = page.get_pixmap(matrix=mat)
                image_path = os.path.join(output_dir, f"page_{page_num + 1}_diagram.png")
                pix.save(image_path)
                pix = None
                
                # Validate the extracted image
                if is_valid_workflow_page(image_path):
                    # LLM validation
                    if HAS_LLM_VALIDATION:
                        llm_result = validate_workflow_image_with_nova_lite(image_path)
                        if llm_result.get("is_workflow"):
                            print(f"    Found embedded workflow diagram on page {page_num + 1}")
                            all_workflow_images.append(image_path)
                        else:
                            print(f"    [LLM-REJECT] Page {page_num + 1} not a workflow")
                            os.remove(image_path)
                    else:
                        print(f"    Found embedded workflow diagram on page {page_num + 1}")
                        all_workflow_images.append(image_path)
                else:
                    os.remove(image_path)  # Remove invalid image
        
        # Close document after scanning
        doc.close()
        
        if all_workflow_images:
            print(f"  Total workflow diagrams found: {len(all_workflow_images)}")
            
            # Extract Mermaid from images and add as sections
            print(f"\n[3.6/4] Extracting workflows from diagram images...")
            for idx, image_path in enumerate(all_workflow_images, 1):
                image_name = os.path.basename(image_path)
                print(f"\n  [{idx}/{len(all_workflow_images)}] Processing {image_name}...")
                
                mermaid_code, workflow_name, workflow_description = extract_mermaid_from_image(image_path)
                
                if mermaid_code:
                    print(f"    [OK] Extracted Mermaid workflow")
                    section = format_workflow_section(
                        extraction_type="image",
                        workflow_name=workflow_name,
                        workflow_description=workflow_description,
                        mermaid_code=mermaid_code,
                        image_path=image_path,
                        pdf_path=pdf_path
                    )
                    all_sections.append(section)
                else:
                    print(f"    [SKIP] Could not extract workflow from image")
            
            if not workflows:
                print(f"  Added {len(all_sections)} image-based workflow sections")
        else:
            print(f"  No workflow diagrams found in document")
    
    except Exception as e:
        print(f"  Error scanning for workflow diagrams: {e}")
        import traceback
        traceback.print_exc()
    
    # Step 4: Save to File and S3
    print(f"\n[4/4] Saving workflow sections...")
    
    # Prepare content
    file_content = f"# Extracted Workflow Sections\n"
    file_content += f"**Source Document**: {os.path.basename(pdf_path)}\n"
    file_content += f"**Extraction Date**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
    file_content += f"**Total Workflows**: {len(workflows)}\n"
    file_content += f"**Total Sections**: {len(all_sections)}\n"
    file_content += "\n" + "="*80 + "\n\n"
    
    for section in all_sections:
        file_content += section
        file_content += "\n" + "-"*80 + "\n\n"
    
    local_file = None
    s3_key = None
    
    # Save locally
    try:
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(file_content)
        
        print(f"  Sections saved to: {output_file}")
        print(f"  Images saved to: {output_dir}")
        local_file = output_file
    except Exception as e:
        print(f"  Error saving to local file: {e}")
        return (None, None)
    
    # Save to S3 (always if bucket provided)
    if s3_bucket:
        pdf_name = os.path.splitext(os.path.basename(pdf_path))[0]
        s3_key = f"workflow_data/{pdf_name}.txt"
        
        if save_to_s3(file_content, s3_key, s3_bucket):
            s3_key = s3_key
        else:
            s3_key = None
    
    return (local_file, s3_key)


if __name__ == "__main__":
    # pdf_path = "../process_docs/guide_to_procurement_for_projects_process_document.pdf"
    # pdf_path = "../process_docs/dr-guide.pdf"
    pdf_path = "../process_docs/fti_po_business_process_white_paper_2015-10-07.pdf"

    S3_BUCKET = "workflow-process-document1"  # Set your S3 bucket name here
    local_file, s3_key = create_workflow_sections(pdf_path, s3_bucket=S3_BUCKET)
    
    if local_file:
        print(f"\n{'='*80}")
        print("  SUCCESS: Workflow sections created")
        print(f"{'='*80}\n")
        print(f"Local file: {local_file}")
        if s3_key:
            print(f"S3 object: s3://{S3_BUCKET}/{s3_key}")
    else:
        print(f"\n{'='*80}")
        print("  FAILED: Could not create workflow sections")
        print(f"{'='*80}\n")
