"""
Complete PDF Workflow Extraction using Nova 2 Lite with Batch Processing
Extracts workflows from PDF using overlapping page batches to maintain workflow continuity
Returns: workflow name, description, and all workflow steps
"""
import sys
import os
import json
import boto3
from botocore.config import Config
import base64
import fitz  # PyMuPDF
from prompt import prompt1, prompt2, prompt3, prompt4, prompt5, prompt6, prompt7, prompt8

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'workflow_inference_process_pdf_diagrams'))


def generate_batch_ranges(total_pages: int, batch_size: int = 15, overlap: int = 10) -> list:
    """
    Generate overlapping batch ranges to maintain workflow continuity.
    
    Args:
        total_pages: Total number of pages in PDF
        batch_size: Number of pages per batch (default: 15)
        overlap: Number of overlapping pages between batches (default: 10)
        
    Returns:
        List of tuples: [(start_page, end_page), ...]
        
    Example with 46 pages, batch_size=15, overlap=10:
        [(1, 15), (6, 20), (11, 25), (16, 30), (21, 35), (26, 40), (36, 46)]
    """
    batches = []
    start = 1
    
    while start <= total_pages:
        end = min(start + batch_size - 1, total_pages)
        batches.append((start, end))
        
        if end >= total_pages:
            break
        
        # Move start position: batch_size - overlap
        start = start + batch_size - overlap
    
    return batches


def create_workflow_key(workflow: dict) -> str:
    """
    Create unique key for workflow deduplication.
    Uses workflow name and first step name.
    
    Args:
        workflow: Workflow dict
        
    Returns:
        Unique key string
    """
    name = workflow.get("workflow_name", "unknown").lower().strip()
    steps = workflow.get("workflow_steps", [])
    first_step = steps[0].get("step_name", "unknown").lower().strip() if steps else "unknown"
    
    return f"{name}|{first_step}"


def merge_duplicate_workflows(all_workflows: list) -> list:
    """
    Merge and deduplicate workflows from multiple batches.
    Keeps the workflow with more complete data (more steps).
    
    Args:
        all_workflows: List of all workflows from all batches
        
    Returns:
        List of deduplicated workflows
    """
    workflow_map = {}
    
    for workflow in all_workflows:
        key = create_workflow_key(workflow)
        
        if key not in workflow_map:
            workflow_map[key] = workflow
        else:
            # Keep the version with more steps
            existing = workflow_map[key]
            if len(workflow.get("workflow_steps", [])) > len(existing.get("workflow_steps", [])):
                workflow_map[key] = workflow
    
    return list(workflow_map.values())


def calculate_cost(input_tokens: int, output_tokens: int) -> float:
    """
    Calculate cost for Nova 2 Lite API call.
    
    Pricing:
    - Input Tokens: $0.30 per 1 million tokens
    - Output Tokens: $2.50 per 1 million tokens
    
    Args:
        input_tokens: Number of input tokens used
        output_tokens: Number of output tokens generated
        
    Returns:
        Total cost in USD
    """
    input_cost = (input_tokens * 0.30) / 1_000_000
    output_cost = (output_tokens * 2.50) / 1_000_000
    total_cost = input_cost + output_cost
    
    return total_cost


def create_bedrock_client():
    """Create a Bedrock client for Nova 2 Lite."""
    # region_name = "us-west-2"
    region_name = "us-east-1"
    bedrock_client = boto3.client(
        "bedrock-runtime",
        region_name=region_name,
        config=Config(read_timeout=3600),
        verify=False  # Disable SSL verification (not recommended for production)
    )
    return bedrock_client


def extract_pdf_as_images(pdf_path: str, max_pages: int = None) -> list:
    """
    Extract all pages from PDF as image bytes.
    
    Args:
        pdf_path: Path to PDF file
        max_pages: Optional limit on number of pages to extract
        
    Returns:
        List of dicts with page_num and image_bytes
    """
    doc = fitz.open(pdf_path)
    zoom = 150 / 72  # 300 DPI
    mat = fitz.Matrix(zoom, zoom)
    
    pages_data = []
    total_pages = min(len(doc), max_pages) if max_pages else len(doc)
    
    print(f"Extracting {total_pages} pages from PDF...")
    
    for page_num in range(total_pages):
        page = doc[page_num]
        pix = page.get_pixmap(matrix=mat)
        
        # Convert pixmap to bytes
        img_bytes = pix.tobytes("png")
        
        pages_data.append({
            "page_num": page_num + 1,
            "image_bytes": img_bytes
        })
        
        pix = None
    
    doc.close()
    print(f"Extracted {len(pages_data)} pages\n")
    return pages_data


def extract_workflows_from_pdf(pdf_path: str, max_pages: int = None) -> dict:
    """
    Extract all workflows from complete PDF using Nova 2 Lite with overlapping batches.
    
    Uses smart batching with page overlap to maintain workflow continuity across batches.
    Default: 15 pages per batch with 5-page overlap.
    
    Args:
        pdf_path: Path to PDF file
        max_pages: Optional limit on number of pages to process
        
    Returns:
        dict: {
            "workflows": [list of deduplicated workflows],
            "total_workflows_found": int,
            "total_pages": int,
            "batches_processed": int,
            "model_used": str,
            "cost_estimate": float,
            "tokens": dict,
            "batch_details": [list of batch info]
        }
    """
    try:
        # MODEL_ID = "us.amazon.nova-2-lite-v1:0"
        MODEL_ID = "us.amazon.nova-2-omni-v1:0"
        bedrock_client = create_bedrock_client()
        
        # Extract all pages as images
        pages_data = extract_pdf_as_images(pdf_path, max_pages)
        total_pages = len(pages_data)
        
        # Generate non-overlapping batch ranges (no overlap to avoid context variance)
        batch_ranges = generate_batch_ranges(total_pages, batch_size=20, overlap=0)
        print(f"Generated {len(batch_ranges)} batches with NO overlap")
        print(f"Batch ranges: {batch_ranges}\n")
        
        all_workflows = []
        total_cost = 0
        total_input_tokens = 0
        total_output_tokens = 0
        batch_details = []
        
        # Process each batch
        for batch_idx, (batch_start, batch_end) in enumerate(batch_ranges, 1):
            print(f"\n{'='*80}")
            print(f"Processing Batch {batch_idx}/{len(batch_ranges)}: Pages {batch_start}-{batch_end}")
            print(f"{'='*80}")
            
            # Get pages for this batch
            batch_pages = [p for p in pages_data if batch_start <= p["page_num"] <= batch_end]
            
            # Build content
            content = []
            
            extraction_prompt = prompt7
            content.append({"text": extraction_prompt})
            
            # Add batch pages
            for page_data in batch_pages:
                content.append({
                    "image": {
                        "format": "png",
                        "source": {
                            "bytes": page_data["image_bytes"]
                        }
                    }
                })
                content.append({
                    "text": f"--- Page {page_data['page_num']} ---"
                })
            
            # Make LLM call
            print(f"Sending batch to {MODEL_ID}...")
            messages = [{"role": "user", "content": content}]
            
            response = bedrock_client.converse(
                modelId=MODEL_ID,
                messages=messages,
                inferenceConfig={"maxTokens": 20000, "temperature": 0.1}
            )
            
            # Parse response
            response_content = response["output"]["message"]["content"]
            response_text = ""
            for content_block in response_content:
                if "text" in content_block:
                    response_text = content_block["text"]
                    break
            
            # Check if response is empty
            if not response_text or not response_text.strip():
                print(f"  [WARNING] Empty response from model")
                continue
            
            # Extract JSON from response
            json_content = None
            
            # Try to extract from code blocks first
            if "```json" in response_text:
                json_start = response_text.find("```json") + 7
                json_end = response_text.find("```", json_start)
                if json_end > json_start:
                    json_content = response_text[json_start:json_end].strip()
            elif "```" in response_text:
                json_start = response_text.find("```") + 3
                json_end = response_text.find("```", json_start)
                if json_end > json_start:
                    json_content = response_text[json_start:json_end].strip()
            
            # If no code block, try to parse the whole response as JSON
            if not json_content:
                # Look for JSON object (starts with {)
                json_start = response_text.find("{")
                if json_start >= 0:
                    json_end = response_text.rfind("}")
                    if json_end > json_start:
                        json_content = response_text[json_start:json_end+1].strip()
            
            # Final check before parsing
            if not json_content or not json_content.strip():
                print(f"  [WARNING] No JSON content found in response")
                continue
            
            response_text = json_content
            
            # Parse and collect workflows
            try:
                batch_result = json.loads(response_text)
            except json.JSONDecodeError as e:
                print(f"  [WARNING] JSON parse error: {e}")
                print(f"  Response preview: {response_text[:200]}...")
                continue
                
            batch_workflows = batch_result.get("workflows", [])
            all_workflows.extend(batch_workflows)
            
            # Calculate cost
            usage = response.get("usage", {})
            input_tokens = usage.get("inputTokens", 0)
            output_tokens = usage.get("outputTokens", 0)
            batch_cost = calculate_cost(input_tokens, output_tokens)
            
            total_cost += batch_cost
            total_input_tokens += input_tokens
            total_output_tokens += output_tokens
            
            batch_details.append({
                "batch_number": batch_idx,
                "pages": f"{batch_start}-{batch_end}",
                "workflows_found": len(batch_workflows),
                "cost": batch_cost,
                "tokens": {"input": input_tokens, "output": output_tokens}
            })
            
            print(f"[OK] Found {len(batch_workflows)} workflows in batch {batch_idx}")
            print(f"     Cost: ${batch_cost:.6f} | Tokens: {input_tokens} in, {output_tokens} out")
        
        # Build final result (deduplication handled in entry_point.py)
        result = {
            "workflows": all_workflows,
            "total_workflows_found": len(all_workflows),
            "total_pages": total_pages,
            "batches_processed": len(batch_ranges),
            "model_used": MODEL_ID,
            "pdf_path": os.path.basename(pdf_path),
            "cost_estimate": total_cost,
            "tokens": {"input": total_input_tokens, "output": total_output_tokens},
            "batch_details": batch_details
        }
        
        return result
        
    except Exception as e:
        print(f"Error in workflow extraction: {e}")
        import traceback
        traceback.print_exc()
        return {
            "workflows": [],
            "total_workflows_found": 0,
            "error": str(e),
            "model_used": MODEL_ID,
            "total_pages": 0
        }


def extract_workflows_from_pdf_single_batch(pdf_path: str, max_pages: int = None) -> dict:
    """
    Extract all workflows from complete PDF using Nova 2 Lite in a single batch.
    Single batch ensures consistent results and full document context.
    
    Args:
        pdf_path: Path to PDF file
        max_pages: Optional limit on number of pages to process
        
    Returns:
        dict with workflows and metadata
    """
    try:
        MODEL_ID = "us.amazon.nova-2-lite-v1:0"
        bedrock_client = create_bedrock_client()
        
        # Extract all pages as images
        pages_data = extract_pdf_as_images(pdf_path, max_pages)
        total_pages = len(pages_data)
        
        # Build content array with all page images
        content = []
        
        # Use the enhanced prompt with high-level workflow focus
        content.append({"text": prompt3})
        
        # Add all page images
        print(f"Adding {total_pages} pages for single-batch extraction...")
        for page_data in pages_data:
            content.append({
                "image": {
                    "format": "png",
                    "source": {
                        "bytes": page_data["image_bytes"]
                    }
                }
            })
            content.append({
                "text": f"--- Page {page_data['page_num']} ---"
            })
        
        # Make LLM call
        print(f"Sending {total_pages} pages to {MODEL_ID}...")
        messages = [{"role": "user", "content": content}]
        
        response = bedrock_client.converse(
            modelId=MODEL_ID,
            messages=messages,
            inferenceConfig={"maxTokens": 20000, "temperature": 0.1}
        )
        
        # Extract response
        response_content = response["output"]["message"]["content"]
        response_text = ""
        for content_block in response_content:
            if "text" in content_block:
                response_text = content_block["text"]
                break
        
        # Check if response is empty
        if not response_text or not response_text.strip():
            print(f"[WARNING] Empty response from model")
            return {
                "workflows": [],
                "total_workflows_found": 0,
                "total_pages": total_pages,
                "model_used": MODEL_ID,
                "error": "Empty response"
            }
        
        # Extract JSON
        if "```json" in response_text:
            json_start = response_text.find("```json") + 7
            json_end = response_text.find("```", json_start)
            response_text = response_text[json_start:json_end].strip()
        elif "```" in response_text:
            json_start = response_text.find("```") + 3
            json_end = response_text.find("```", json_start)
            response_text = response_text[json_start:json_end].strip()
        
        # Parse JSON response
        try:
            workflows_data = json.loads(response_text)
        except json.JSONDecodeError as e:
            print(f"[ERROR] Failed to parse JSON: {e}")
            return {
                "workflows": [],
                "total_workflows_found": 0,
                "total_pages": total_pages,
                "model_used": MODEL_ID,
                "error": str(e)
            }
        
        # Add metadata
        result = {
            "workflows": workflows_data.get("workflows", []),
            "total_workflows_found": len(workflows_data.get("workflows", [])),
            "total_pages": total_pages,
            "model_used": MODEL_ID,
            "pdf_path": os.path.basename(pdf_path),
            "extraction_mode": "single_batch"
        }
        
        # Calculate cost using pricing function
        usage = response.get("usage", {})
        input_tokens = usage.get("inputTokens", 0)
        output_tokens = usage.get("outputTokens", 0)
        total_cost = calculate_cost(input_tokens, output_tokens)
        
        result["cost_estimate"] = total_cost
        result["tokens"] = {"input": input_tokens, "output": output_tokens}
        
        print(f"[OK] Single-batch extraction complete")
        print(f"     Workflows found: {result['total_workflows_found']}")
        print(f"     Cost: ${total_cost:.6f}")
        print(f"     Tokens: {input_tokens} in, {output_tokens} out")
        
        return result
        
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
        return {
            "workflows": [],
            "total_workflows_found": 0,
            "error": str(e),
            "total_pages": 0
        }




def save_workflows_to_json(result: dict, output_dir: str = ".") -> str:
    """
    Save extracted workflows to JSON file and save Mermaid diagrams for diagram-based workflows.
    
    Args:
        result: Extraction result dict
        output_dir: Directory to save JSON and Mermaid files
        
    Returns:
        Path to saved JSON file
    """
    pdf_name = os.path.splitext(result.get("pdf_path", "workflows"))[0]
    output_file = os.path.join(output_dir, f"{pdf_name}_extracted_workflows.json")
    
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
    
    print(f"\n✓ Workflows saved to: {output_file}")
    
    # Save Mermaid diagrams from LLM-generated code
    workflows = result.get("workflows", [])
    mermaid_dir = os.path.join(output_dir, "mermaid_diagrams")
    
    if workflows:
        os.makedirs(mermaid_dir, exist_ok=True)
        
        for idx, workflow in enumerate(workflows):
            # Extract Mermaid code from workflow (generated by LLM)
            mermaid_code = workflow.get("mermaid_code")
            
            if mermaid_code:  # Only save if Mermaid code exists
                workflow_name = workflow.get("workflow_name", f"workflow_{idx+1}")
                # Clean up filename
                safe_name = "".join(c for c in workflow_name if c.isalnum() or c in (' ', '-', '_')).rstrip()
                safe_name = safe_name.replace(" ", "_")
                
                mermaid_file = os.path.join(mermaid_dir, f"{safe_name}.mermaid")
                
                with open(mermaid_file, 'w') as f:
                    f.write(mermaid_code)
                
                print(f"✓ Mermaid diagram saved: {mermaid_file}")
    
    return output_file


if __name__ == "__main__":
    # Test with PDF
    pdf_path = "../process_docs/fti_po_business_process_white_paper_2015-10-07.pdf"
    
    if not os.path.exists(pdf_path):
        print(f"PDF not found: {pdf_path}")
        sys.exit(1)
    
    print("="*80)
    print("COMPLETE PDF WORKFLOW EXTRACTION - SINGLE BATCH MODE")
    print("="*80)
    print(f"PDF: {os.path.basename(pdf_path)}\n")
    
    # Extract workflows using single batch for consistency
    result = extract_workflows_from_pdf_single_batch(pdf_path, max_pages=None)
    
    print("\n" + "="*80)
    print("EXTRACTION RESULTS SUMMARY")
    print("="*80)
    print(f"✓ Total workflows found: {result.get('total_workflows_found', 0)}")
    print(f"✓ Total pages analyzed: {result.get('total_pages', 0)}")
    print(f"✓ Extraction mode: {result.get('extraction_mode', 'single_batch')}")
    print(f"✓ Cost: ${result.get('cost_estimate', 0):.6f}")
    print(f"✓ Tokens: {result['tokens']['input']} input, {result['tokens']['output']} output")
    
    # Show final workflows
    if "workflows" in result and result["workflows"]:
        print(f"\n{'='*80}")
        print("EXTRACTED WORKFLOWS")
        print(f"{'='*80}")
        for i, workflow in enumerate(result["workflows"], 1):
            print(f"\n{i}. {workflow.get('workflow_name', 'Unknown')}")
            print(f"   Description: {workflow.get('description', 'N/A')}")
            steps = workflow.get("workflow_steps", [])
            print(f"   Steps: {len(steps)} total")
            for step in steps:
                step_type = step.get('step_type', 'general')
                next_steps = step.get('next_steps', '-')
                print(f"     - [{step.get('step_number')}] {step.get('step_name')} ({step_type}) → {next_steps}")
    
    # Full JSON output
    print(f"\n{'='*80}")
    print("FULL JSON OUTPUT")
    print(f"{'='*80}")
    print(json.dumps(result, indent=2))
    
    # Save to JSON
    if result.get("workflows"):
        output_file = save_workflows_to_json(result, output_dir=".")
