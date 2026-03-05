import sys
import os
import json
import glob
import requests
import hashlib
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'workflow_inference_process_pdf_diagrams'))

from create_mermaid_from_image import extract_workflow_name_from_stage1
from pdf_image_conversion import enhance_workflow_image
from handle_process_doc_pdf_with_image import image_base64_encoder
from two_stage_mermaid_extraction import extract_mermaid_two_stage, is_valid_workflow_page

# Configuration
WORKFLOW_IMAGES_DIR = "../process_docs/workflow_images"
OUTPUT_DIR = "../process_docs/extracted_mermaid"
REQUEST_TIMEOUT = 5  # Seconds for downloading linked images

# ============================================================================
# EXTERNAL IMAGE LINK HANDLING
# ============================================================================

def download_linked_images(page, page_num, save_dir):
    """
    Download external images linked in a PDF page.
    Extracts URI links from page and downloads image files.
    
    Args:
        page: PyMuPDF page object
        page_num: Page number (1-indexed) for naming
        save_dir: Directory to save downloaded images
        
    Returns:
        List of successfully downloaded image file paths, or empty list if none
    """
    downloaded_images = []
    downloaded_urls = set()  # Track downloaded URLs to avoid duplicates
    
    try:
        # Get all links from the page
        links = page.get_links()
        if not links:
            return downloaded_images
        
        for idx, link in enumerate(links):
            try:
                # Extract URI from link (type can be None or "uri")
                uri = link.get("uri")
                if not uri:
                    continue
                
                # Skip if URL already downloaded (deduplication)
                url_hash = hashlib.md5(uri.encode()).hexdigest()
                if url_hash in downloaded_urls:
                    continue
                
                # Check if it's an image URL
                image_extensions = [".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp"]
                if not any(ext in uri.lower() for ext in image_extensions):
                    continue
                
                # Download the image
                print(f"      [DOWNLOADING] Page {page_num}: {uri}")
                response = requests.get(uri, timeout=REQUEST_TIMEOUT, allow_redirects=True)
                response.raise_for_status()
                
                # Determine file extension from URL or content-type
                file_ext = os.path.splitext(uri.split('?')[0])[1] or ".png"
                if not file_ext.startswith('.'):
                    file_ext = ".png"
                
                # Save the image
                filename = f"linked_page{page_num}_img{idx}{file_ext}"
                filepath = os.path.join(save_dir, filename)
                
                with open(filepath, "wb") as f:
                    f.write(response.content)
                
                downloaded_images.append(filepath)
                downloaded_urls.add(url_hash)
                print(f"      [OK] Saved: {filename}")
                
            except requests.exceptions.Timeout:
                print(f"      [TIMEOUT] Failed to download image (timeout): {uri}")
            except requests.exceptions.RequestException as e:
                print(f"      [ERROR] Failed to download image: {e}")
            except Exception as e:
                print(f"      [ERROR] Failed to save image: {e}")
    
    except Exception as e:
        print(f"    [ERROR] Could not extract links from page {page_num}: {e}")
    
    return downloaded_images


# ============================================================================
# BATCH PROCESSING MODE: Process all workflow images
# ============================================================================

def process_workflow_image(image_path, output_dir=None):
    """
    Process a single workflow image and extract Mermaid code.
    
    Args:
        image_path: Path to workflow diagram image
        output_dir: Directory to save output markdown files (DEPRECATED - not used anymore)
        
    Returns:
        Tuple of (mermaid_code, workflow_name, workflow_description) if successful,
        (None, None, None) if failed
    """
    image_name = os.path.basename(image_path)
    print(f"\n{'='*80}")
    print(f"Processing: {image_name}")
    print(f"{'='*80}\n")
    
    try:
        # Step 1: Validate the image
        print(f"[1/3] Validating page content...")
        if not is_valid_workflow_page(image_path):
            print(f"[SKIP] Not a workflow diagram\n")
            return None, None, None
        print(f"[OK] Validated as workflow diagram\n")
        
        # Step 2: Enhance image for LLM processing
        print(f"[2/3] Enhancing image...")
        enhanced_image = enhance_workflow_image(image_path)
        file_type, image_base64 = image_base64_encoder(enhanced_image)
        print(f"[OK] Image enhanced\n")
        
        # Step 3: Extract Mermaid using two-stage extraction
        print(f"[3/3] Extracting workflow using two-stage Mermaid extraction...")
        mermaid_code, stage1_output = extract_mermaid_two_stage(enhanced_image)
        
        if mermaid_code is None:
            print(f"[ERROR] Could not extract workflow\n")
            return None, None, None
        
        # Check if valid mermaid was generated
        if not mermaid_code.strip().startswith("flowchart") and not mermaid_code.strip().startswith("graph"):
            print(f"[ERROR] No valid workflow detected\n")
            return None, None, None
        
        print(f"[OK] Mermaid code generated\n")
        
        # Extract workflow metadata
        name_data = extract_workflow_name_from_stage1(stage1_output)
        workflow_name = name_data.get("workflow_name", "Workflow")
        workflow_description = name_data.get("workflow_description", "")
        
        print(f"[SUCCESS] Workflow extracted\n")
        return mermaid_code, workflow_name, workflow_description
        
    except Exception as e:
        print(f"[ERROR] Failed to process {image_name}: {e}\n")
        return None, None, None


# Main execution
if __name__ == "__main__":
    print(f"\n{'='*80}")
    print(f"BATCH WORKFLOW EXTRACTION FROM IMAGES")
    print(f"{'='*80}\n")
    
    # Find all workflow diagram images
    image_pattern = os.path.join(WORKFLOW_IMAGES_DIR, "page_*_diagram.png")
    workflow_images = glob.glob(image_pattern)
    
    if not workflow_images:
        print(f"[ERROR] No workflow images found in {WORKFLOW_IMAGES_DIR}")
        print(f"Looking for pattern: page_*_diagram.png\n")
        sys.exit(1)
    
    print(f"Found {len(workflow_images)} workflow images\n")
    
    # Process each image
    successful = 0
    failed = 0
    
    # Create output directory for batch mode (if user wants to save later)
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    for image_path in sorted(workflow_images):
        mermaid_code, workflow_name, workflow_description = process_workflow_image(image_path)
        if mermaid_code:
            successful += 1
            
            # Save to markdown file in batch mode
            image_name = os.path.basename(image_path)
            base_name = os.path.splitext(image_name)[0]
            output_file = os.path.join(OUTPUT_DIR, f"{base_name}_mermaid.md")
            
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write(f"# {workflow_name}\n\n")
                if workflow_description:
                    f.write(f"**Description**: {workflow_description}\n\n")
                f.write(f"**Source**: {image_name}\n\n")
                f.write(f"## Workflow Diagram\n\n")
                f.write(f"```mermaid\n")
                f.write(mermaid_code)
                f.write(f"\n```\n")
            print(f"[SAVED] {output_file}\n")
        else:
            failed += 1
    
    # Summary
    print(f"\n{'='*80}")
    print(f"BATCH PROCESSING COMPLETE")
    print(f"{'='*80}\n")
    print(f"Total images: {len(workflow_images)}")
    print(f"Successful: {successful}")
    print(f"Failed: {failed}")
    print(f"\nOutput directory: {OUTPUT_DIR}\n")


# ============================================================================
# SINGLE IMAGE PROCESSING MODE (COMMENTED OUT)
# ============================================================================

# # Test with single image
# image_path = os.path.join(WORKFLOW_IMAGES_DIR, "page_6_diagram.png")

# if not os.path.exists(image_path):
#     print(f"[ERROR] Image not found: {image_path}")
#     print(f"Available images in {WORKFLOW_IMAGES_DIR}:")
#     if os.path.exists(WORKFLOW_IMAGES_DIR):
#         for img in os.listdir(WORKFLOW_IMAGES_DIR):
#             print(f"  - {img}")
#     sys.exit(1)

# print(f"\n{'='*80}")
# print(f"Processing: {image_path}")
# print(f"{'='*80}\n")

# # Step 1: Validate the image
# print(f"[Step 1] Validating page content...")
# if not is_valid_workflow_page(image_path):
#     print(f"[ERROR] Page does not contain a workflow diagram\n")
#     sys.exit(1)
# print(f"[OK] Page validated as workflow diagram\n")

# # Step 2: Enhance image for LLM processing
# print(f"[Step 2] Enhancing image...")
# enhanced_image = enhance_workflow_image(image_path)
# file_type, image_base64 = image_base64_encoder(enhanced_image)
# print(f"[OK] Image enhanced (type: {file_type})\n")

# # Step 3: Extract Mermaid using two-stage extraction
# print(f"[Step 3] Extracting workflow using two-stage Mermaid extraction...")
# mermaid_code, stage1_output = extract_mermaid_two_stage(enhanced_image)

# if mermaid_code is None:
#     print(f"[ERROR] Could not extract workflow from image\n")
#     sys.exit(1)

# # Check if valid mermaid was generated
# if not mermaid_code.strip().startswith("flowchart") and not mermaid_code.strip().startswith("graph"):
#     print(f"[ERROR] Stage 2 returned error - no valid workflow detected\n")
#     print(f"Output: {mermaid_code}\n")
#     sys.exit(1)

# print(f"[OK] Mermaid code generated\n")
# print("Generated Mermaid:")
# print(mermaid_code)
# print("\n" + "="*80 + "\n")

# # Step 4: Extract workflow metadata (name and description)
# print(f"[Step 4] Extracting workflow metadata...")
# name_data = extract_workflow_name_from_stage1(stage1_output)
# workflow_name = name_data.get("workflow_name", "Extracted Workflow")
# workflow_description = name_data.get("workflow_description", "")
# print(f"[OK] Workflow Name: {workflow_name}")
# print(f"[OK] Workflow Description: {workflow_description}\n")

# # Step 5: Extract workflow items from Mermaid and image
# print(f"[Step 5] Extracting workflow items...")
# workflow_data = extract_workflow_from_mermaid_and_image(mermaid_code, file_type, image_base64)

# if not workflow_data or "items" not in workflow_data:
#     print(f"[ERROR] Could not extract workflow items\n")
#     sys.exit(1)
# print(f"Workflow data: {json.dumps(workflow_data, indent=2)}\n")

# items = workflow_data["items"]
# print(f"[OK] Extracted {len(items)} workflow items\n")

# # Step 6: Convert to workflow JSON format
# print(f"[Step 6] Converting to workflow JSON...")
# workflow_json = convert_items_to_workflow_json_with_decisions(items, workflow_name, mermaid_code)

# if workflow_json:
#     workflow_json["description"] = workflow_description
#     print(f"[OK] Workflow JSON generated\n")
# else:
#     print(f"[ERROR] Could not generate workflow JSON\n")
#     sys.exit(1)

# # Step 7: Save to file
# os.makedirs(OUTPUT_DIR, exist_ok=True)
# output_file = os.path.join(OUTPUT_DIR, f"{workflow_name.replace(' ', '_')}_workflow.json")

# try:
#     with open(output_file, 'w', encoding='utf-8') as f:
#         json.dump(workflow_json, f, indent=2, ensure_ascii=False)
#     print(f"[OK] Workflow JSON saved to: {output_file}\n")
#     print(f"{'='*80}")
#     print("SUCCESS: Workflow extracted from single image")
#     print(f"{'='*80}\n")
# except Exception as e:
#     print(f"[ERROR] Could not save workflow JSON: {e}\n")
#     sys.exit(1)

