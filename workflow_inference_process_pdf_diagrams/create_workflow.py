from pdf_image_conversion import extract_pages_as_images, enhance_workflow_image
from handle_process_doc_pdf_with_image import image_base64_encoder
from create_mermaid_from_image import extract_workflow_from_mermaid_and_image #extract_workflow_name_from_image
from create_mermaid_from_image import convert_items_to_workflow_json_with_decisions, extract_workflow_name_from_stage1
from two_stage_mermaid_extraction import extract_mermaid_two_stage, is_valid_workflow_page
import json
import os

pdf_name = "password_reset_process.pdf" 
pdf_path = f"pdf_images/{pdf_name}"

extracted_images = extract_pages_as_images(pdf_path, output_dir="extracted_images", dpi=300)

valid_workflows_found = []
workflow_count = 0

for page_num, image in enumerate(extracted_images, 1):
    print(f"\n{'='*80}")
    print(f"Processing: {image} (Page {page_num})")
    print(f"{'='*80}")
    
    # Validate BEFORE enhancement
    print(f"\n Validating page content...")
    if not is_valid_workflow_page(image):
        print(f"[SKIPPED] Page does not contain a workflow diagram\n")
        continue
    
    # Now enhance the image for LLM processing
    image = enhance_workflow_image(image)
    file_type, image_base64 = image_base64_encoder(image)
    mermaid_code, stage1_output = extract_mermaid_two_stage(image)
    
    # Skip if page was filtered out (not a valid workflow)
    if mermaid_code is None:
        print(f"[SKIPPED] Could not extract workflow from page\n")
        continue
    
    # Check if Stage 2 actually generated valid mermaid or just returned an error message
    if not mermaid_code.strip().startswith("flowchart") and not mermaid_code.strip().startswith("graph"):
        print(f"[SKIPPED] Stage 2 returned error - no valid workflow detected in this page\n")
        continue
    
    workflow_count += 1
    valid_workflows_found.append(page_num)
    
    print("Generated Mermaid:")
    print(mermaid_code)
    print("\n" + "="*80 + "\n")

    # Extract workflow name and description from image (focused LLM call)
    name_data = extract_workflow_name_from_stage1(stage1_output)
    workflow_name = name_data.get("workflow_name", "Extracted Workflow")
    workflow_description = name_data.get("workflow_description", "")

    # # Parse Mermaid directly (NO second LLM call for parsing)
    workflow_data = extract_workflow_from_mermaid_and_image(mermaid_code, file_type, image_base64)

    if workflow_data and "items" in workflow_data:
        items = workflow_data["items"]
        
        print(f"Workflow Name: {workflow_name}")
        print(f"Workflow Description: {workflow_description}")
        print(f"Items extracted: {len(items)}")
        print("\n" + "="*80 + "\n")
        print("Converting to Workflow JSON Format (with Decision Nodes):")
        workflow_json = convert_items_to_workflow_json_with_decisions(items, workflow_name, mermaid_code)
        
        # Update the description in the final JSON
        if workflow_json:
            workflow_json["description"] = workflow_description
        
        # Save to file with page number if multiple workflows exist
        filename = pdf_name.split(".")[0]
        if workflow_count > 1 or len(extracted_images) > 1:
            # Multiple pages or multiple workflows: add page number to filename
            output_file = f"workflow_json/{filename}_page{page_num}_workflow.json"
        else:
            # Single workflow: use original filename
            output_file = f"workflow_json/{filename}_workflow.json"
        
        os.makedirs("workflow_json", exist_ok=True)
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(workflow_json, f, indent=2, ensure_ascii=False)
        print(f"\n[OK] Workflow JSON saved to {output_file}")
    else:
        print(f"[WARNING] Could not extract workflow data from page {page_num}")

if not valid_workflows_found:
    print(f"\n[ERROR] No valid workflow diagrams found in PDF")
else:
    print(f"\n[SUCCESS] Processing complete - {workflow_count} workflow(s) extracted from pages: {valid_workflows_found}")
