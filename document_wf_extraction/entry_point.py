"""
Entry Point for Two-Phase Workflow Extraction Pipeline

This script orchestrates a comprehensive workflow extraction process:

PHASE 1: Text-Level Workflow Extraction
    - Uses Nova 2 model to scan entire PDF and extract text-based workflows
    - Processes PDF in overlapping batches to maintain workflow continuity
    - Extracts workflow steps, descriptions, and relationships from text content
    - Source: extract_workflows_with_nova.py

PHASE 2: Diagram-Level Workflow Extraction (3-Stage Process)
    - Stage 1: Scan PDF for workflow diagram pages
    - Stage 2: Validate and extract diagram images
    - Stage 3: Convert diagrams to Mermaid code and structured workflows
    - Source: create_workflow_sections.py (diagram extraction only)

Output:
    - Combined JSON with both text and diagram-based workflows
    - Mermaid diagrams for visual workflows
    - Detailed extraction metadata and cost analysis

Usage:
    python entry_point.py
"""

import sys
import os
import json
from datetime import datetime
from typing import Dict, List, Tuple

# Import Phase 1: Text workflow extraction
from extract_workflows_with_nova import extract_workflows_from_pdf, save_workflows_to_json, calculate_cost as nova_calculate_cost

# Import Phase 2: Diagram workflow extraction functions
# Import directly from create_workflow_sections.py (already has all needed functions)
from create_workflow_sections import is_strict_workflow_page, extract_mermaid_from_image

# Import deduplication functions
from deduplicate_workflows import deduplicate_with_llm, calculate_deduplication_cost

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'workflow_inference_process_pdf_diagrams'))

try:
    from pdf_image_conversion import is_workflow_diagram_page
    from two_stage_mermaid_extraction import is_valid_workflow_page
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

try:
    from extract_worfklow_from_images import process_workflow_image, download_linked_images
    HAS_IMAGE_EXTRACTION = True
except ImportError as e:
    HAS_IMAGE_EXTRACTION = False
    print(f"[WARNING] Could not import process_workflow_image: {e}")

import fitz  # PyMuPDF


# ============================================================================
# CONFIGURATION
# ============================================================================

# PDF Configuration
PDF_PATH = "../process_docs/50_Business_Process_Narrative_and_Flowchart_Instructions_and_Examples.pdf"

# Output Configuration
OUTPUT_DIR = "./extracted_workflows"
IMAGE_OUTPUT_DIR = "./workflow_images"
MERMAID_OUTPUT_DIR = "./extracted_mermaid_diagrams"
DEDUPLICATION_REPORT_DIR = "./deduplication_reports"

# Phase 1 Configuration (Text Extraction)
BATCH_SIZE = 20
BATCH_OVERLAP = 5  # Pages overlap between batches
MAX_PAGES = None  # None = process all pages

# Phase 2 Configuration (Diagram Extraction)
ENABLE_DIAGRAM_EXTRACTION = True
ENABLE_LLM_IMAGE_VALIDATION = True  # Use LLM to validate images

# Deduplication Configuration
ENABLE_SEMANTIC_DEDUPLICATION = True  # Use embeddings to detect duplicate workflows
SIMILARITY_THRESHOLD = 0.65  # Cosine similarity threshold for duplicate detection (0.0-1.0)


# ============================================================================
# PHASE 1: TEXT CONTENT ANALYSIS
# ============================================================================

def has_sufficient_text_content(pdf_path: str, min_text_ratio: float = 0.3, min_chars_per_page: int = 200) -> bool:
    """
    Check if PDF has sufficient text content to warrant text-based extraction.
    
    This prevents Phase 1 from processing diagram-only PDFs where Nova would
    extract workflows from images (causing duplication with Phase 2).
    
    Args:
        pdf_path: Path to PDF file
        min_text_ratio: Minimum ratio of text pages to total pages (default: 0.3 = 30%)
        min_chars_per_page: Minimum characters per page to consider it a "text page"
        
    Returns:
        True if PDF has sufficient text content, False otherwise
    """
    try:
        doc = fitz.open(pdf_path)
        total_pages = len(doc)
        text_pages = 0
        total_text_length = 0
        
        for page_num in range(total_pages):
            page = doc[page_num]
            text = page.get_text().strip()
            text_length = len(text)
            total_text_length += text_length
            
            # Count as text page if it has sufficient characters
            if text_length >= min_chars_per_page:
                text_pages += 1
        
        doc.close()
        
        text_ratio = text_pages / total_pages if total_pages > 0 else 0
        avg_chars_per_page = total_text_length / total_pages if total_pages > 0 else 0
        
        print(f"\n[Text Content Analysis]")
        print(f"  Total pages: {total_pages}")
        print(f"  Pages with text (≥{min_chars_per_page} chars): {text_pages}")
        print(f"  Text page ratio: {text_ratio:.1%}")
        print(f"  Avg chars per page: {avg_chars_per_page:.0f}")
        
        has_text = text_ratio >= min_text_ratio and avg_chars_per_page >= min_chars_per_page
        
        if not has_text:
            print(f"  → Insufficient text content for text-based extraction")
            print(f"     (Need ≥{min_text_ratio:.0%} text pages or ≥{min_chars_per_page} avg chars/page)")
        else:
            print(f"  → Sufficient text content detected")
        
        return has_text
        
    except Exception as e:
        print(f"[WARNING] Could not analyze text content: {e}")
        return True  # Default to allowing Phase 1 if analysis fails


# ============================================================================
# MERMAID PARSING - Convert Mermaid diagrams to workflow steps
# ============================================================================

def parse_mermaid_to_steps(mermaid_code: str) -> List[Dict]:
    """
    Convert Mermaid flowchart to workflow_steps array.
    Extracts node definitions, arrow connections, AND conditions/labels on arrows.
    
    Args:
        mermaid_code: Mermaid diagram code
        
    Returns:
        List of workflow step dictionaries with proper next_steps handling
    """
    import re
    
    steps = []
    nodes = {}  # Map node_id -> step info
    connections = {}  # Map node_id -> [(to_id, condition), ...]
    
    # Extract node definitions: ID["text"] or ID("text") or ID{text}
    node_pattern = r'(\w+)\s*[\[\(\{]+"?([^"\]\)\}]+)"?[\]\)\}]'
    for match in re.finditer(node_pattern, mermaid_code):
        node_id, node_text = match.groups()
        node_text = node_text.strip()
        
        # Skip start/end markers
        if node_text.lower() in ['start', 'end']:
            continue
            
        # Extract step number from text (e.g., "1. Do something" -> 1)
        step_num_match = re.match(r'^(\d+)\.?\s*(.+)', node_text)
        if step_num_match:
            step_num = int(step_num_match.group(1))
            step_name = step_num_match.group(2).strip()
        else:
            step_num = len(nodes) + 1
            step_name = node_text
        
        nodes[node_id] = {
            "step_number": step_num,
            "step_name": step_name[:100],  # Limit length
            "step_type": "general",
            "description": node_text,
            "page_reference": "Diagram"
        }
    
    # Extract arrow connections: A --> B or A -->|condition| B
    # Pattern captures: from_id, optional condition, to_id
    arrow_pattern = r'(\w+)\s*-->\s*(?:\|([^|]+)\|)?\s*(\w+)'
    for match in re.finditer(arrow_pattern, mermaid_code):
        from_id, condition, to_id = match.groups()
        condition = condition.strip() if condition else None
        
        if from_id not in connections:
            connections[from_id] = []
        connections[from_id].append((to_id, condition))
    
    # Build steps with next_steps and conditions
    for node_id, step_info in nodes.items():
        edges = connections.get(node_id, [])
        
        if len(edges) == 0:
            step_info["next_steps"] = None
        elif len(edges) == 1:
            to_id, condition = edges[0]
            if to_id in nodes:
                step_info["next_steps"] = nodes[to_id]["step_number"]
                # Add condition if it exists
                if condition:
                    step_info["condition"] = condition
        else:
            # Multiple outgoing edges - store as object with condition labels
            next_steps_dict = {}
            for to_id, condition in edges:
                if to_id in nodes:
                    condition_label = condition if condition else f"Branch {len(next_steps_dict) + 1}"
                    next_steps_dict[condition_label] = nodes[to_id]["step_number"]
            
            if next_steps_dict:
                step_info["next_steps"] = next_steps_dict
                step_info["step_type"] = "decision"
        
        steps.append(step_info)
    
    # Sort by step_number
    steps.sort(key=lambda x: x["step_number"])
    
    return steps


# ============================================================================
# PHASE 2: DIAGRAM WORKFLOW EXTRACTION FUNCTIONS
# ============================================================================
# Note: is_strict_workflow_page and extract_mermaid_from_image are imported
# from create_workflow_sections.py to avoid duplication

def extract_diagram_workflows(pdf_path: str, output_dir: str) -> List[Dict]:
    """
    Phase 2: Extract workflow diagrams from PDF using 3-stage process.
    
    Stages:
        1. Scan PDF pages for workflow diagrams
        2. Validate and extract diagram images
        3. Convert diagrams to Mermaid code and structured workflows
    
    Args:
        pdf_path: Path to PDF file
        output_dir: Directory to save extracted images
        
    Returns:
        List of workflow dictionaries with diagram-based workflows
    """
    print(f"\n{'='*80}")
    print("PHASE 2: DIAGRAM WORKFLOW EXTRACTION (3-STAGE PROCESS)")
    print(f"{'='*80}\n")
    
    if not HAS_WORKFLOW_VALIDATION:
        print("[ERROR] Workflow validation functions not available")
        print("        Please ensure workflow_inference_process_pdf_diagrams module is available")
        return []
    
    os.makedirs(output_dir, exist_ok=True)
    
    diagram_workflows = []
    all_workflow_images = []
    
    try:
        doc = fitz.open(pdf_path)
        total_pages = len(doc)
        
        # ====================================================================
        # STAGE 1: Scan PDF for workflow diagrams
        # ====================================================================
        print(f"[Stage 1/3] Scanning {total_pages} pages for workflow diagrams...")
        print("-" * 80)
        
        for page_num in range(total_pages):
            page = doc[page_num]
            
            print(f"  Checking page {page_num + 1}/{total_pages}...", end=" ")
            
            # Download external linked images from this page first
            linked_images = download_linked_images(page, page_num + 1, output_dir) if HAS_IMAGE_EXTRACTION else []
            if linked_images:
                print(f"[Found {len(linked_images)} linked images]")
                all_workflow_images.extend(linked_images)
                continue
            
            # Check if page is a workflow diagram
            if is_strict_workflow_page(page):
                print("[Potential workflow diagram]")
                
                # Extract this page as an image
                zoom = 300 / 72
                mat = fitz.Matrix(zoom, zoom)
                pix = page.get_pixmap(matrix=mat)
                image_path = os.path.join(output_dir, f"page_{page_num + 1}_diagram.png")
                pix.save(image_path)
                pix = None
                
                all_workflow_images.append(image_path)
            else:
                print("[Skip]")
        
        doc.close()
        
        print(f"\n✓ Stage 1 complete: Found {len(all_workflow_images)} potential workflow diagrams\n")
        
        if not all_workflow_images:
            print("[INFO] No workflow diagrams found in PDF")
            return []
        
        # ====================================================================
        # STAGE 2: Validate extracted images
        # ====================================================================
        print(f"[Stage 2/3] Validating extracted images...")
        print("-" * 80)
        
        validated_images = []
        
        for idx, image_path in enumerate(all_workflow_images, 1):
            image_name = os.path.basename(image_path)
            print(f"  [{idx}/{len(all_workflow_images)}] Validating {image_name}...", end=" ")
            
            # Basic validation
            if not is_valid_workflow_page(image_path):
                print("[REJECT - Not a workflow]")
                if os.path.exists(image_path):
                    os.remove(image_path)
                continue
            
            # LLM validation (if enabled)
            if ENABLE_LLM_IMAGE_VALIDATION and HAS_LLM_VALIDATION:
                llm_result = validate_workflow_image_with_nova_lite(image_path)
                if llm_result.get("is_workflow"):
                    print("[OK - Validated by LLM]")
                    validated_images.append(image_path)
                else:
                    print(f"[REJECT - LLM: {llm_result.get('reason', 'Not a workflow')}]")
                    if os.path.exists(image_path):
                        os.remove(image_path)
            else:
                print("[OK]")
                validated_images.append(image_path)
        
        print(f"\n✓ Stage 2 complete: {len(validated_images)} images validated\n")
        
        if not validated_images:
            print("[INFO] No validated workflow diagrams")
            return []
        
        # ====================================================================
        # STAGE 3: Extract Mermaid workflows from images
        # ====================================================================
        print(f"[Stage 3/3] Extracting workflows from validated images...")
        print("-" * 80)
        
        for idx, image_path in enumerate(validated_images, 1):
            image_name = os.path.basename(image_path)
            print(f"  [{idx}/{len(validated_images)}] Processing {image_name}...")
            
            mermaid_code, workflow_name, workflow_description = extract_mermaid_from_image(image_path)
            
            if mermaid_code:
                print(f"    ✓ Extracted: {workflow_name}")
                
                # Save Mermaid code to file
                os.makedirs(MERMAID_OUTPUT_DIR, exist_ok=True)
                page_num = image_name.replace("page_", "").replace("_diagram.png", "")
                mermaid_filename = f"page_{page_num}_diagram_mermaid.md"
                mermaid_path = os.path.join(MERMAID_OUTPUT_DIR, mermaid_filename)
                
                with open(mermaid_path, 'w', encoding='utf-8') as f:
                    f.write(f"# {workflow_name}\n\n")
                    f.write(f"{workflow_description}\n\n")
                    f.write("```mermaid\n")
                    f.write(mermaid_code)
                    f.write("\n```\n")
                
                print(f"    → Saved Mermaid: {mermaid_filename}")
                
                # Parse mermaid code to workflow_steps
                workflow_steps = parse_mermaid_to_steps(mermaid_code)
                
                # Create workflow structure compatible with Phase 1 output
                workflow = {
                    "workflow_name": workflow_name,
                    "description": workflow_description,
                    "source": "diagram",
                    "source_image": os.path.basename(image_path),
                    "mermaid_code": mermaid_code,
                    "mermaid_file": mermaid_filename,
                    "extraction_phase": "phase_2_diagram",
                    "workflow_steps": workflow_steps
                    # For now, we keep the mermaid representation
                }
                
                diagram_workflows.append(workflow)
            else:
                print(f"    ✗ Failed to extract workflow")
        
        print(f"\n✓ Stage 3 complete: {len(diagram_workflows)} workflows extracted from diagrams\n")
        
    except Exception as e:
        print(f"\n[ERROR] Diagram extraction failed: {e}")
        import traceback
        traceback.print_exc()
    
    return diagram_workflows


# ============================================================================
# DEDUPLICATION REPORT GENERATION
# ============================================================================

def generate_deduplication_report(pdf_name: str, original_workflows: List[Dict], 
                                  deduplicated_workflows: List[Dict], dedup_stats: Dict,
                                  output_dir: str):
    """
    Generate a detailed deduplication report showing what was removed and why.
    
    Args:
        pdf_name: Name of the PDF
        original_workflows: List of workflows before deduplication
        deduplicated_workflows: List of workflows after deduplication
        dedup_stats: Deduplication statistics
        output_dir: Directory to save report
    """
    from datetime import datetime
    
    os.makedirs(output_dir, exist_ok=True)
    report_file = os.path.join(output_dir, f"{pdf_name}_deduplication_report.txt")
    
    # Create set of kept workflow indices
    kept_indices = set()
    for dedup_wf in deduplicated_workflows:
        for i, orig_wf in enumerate(original_workflows):
            if (dedup_wf.get('workflow_name') == orig_wf.get('workflow_name') and 
                dedup_wf.get('description') == orig_wf.get('description')):
                kept_indices.add(i)
                break
    
    with open(report_file, 'w', encoding='utf-8') as f:
        f.write("="*100 + "\n")
        f.write("WORKFLOW DEDUPLICATION REPORT\n")
        f.write("="*100 + "\n\n")
        
        f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"PDF: {pdf_name}\n")
        f.write(f"Method: {dedup_stats.get('method', 'unknown')}\n")
        f.write(f"Model: {dedup_stats.get('model', 'N/A')}\n\n")
        
        f.write("-"*100 + "\n")
        f.write("SUMMARY\n")
        f.write("-"*100 + "\n")
        f.write(f"Original workflows: {dedup_stats.get('original_count', len(original_workflows))}\n")
        f.write(f"Final workflows: {dedup_stats.get('final_count', len(deduplicated_workflows))}\n")
        f.write(f"Duplicates removed: {dedup_stats.get('duplicates_removed', 0)}\n")
        f.write(f"Duplicate groups: {dedup_stats.get('duplicate_groups', 0)}\n")
        f.write(f"LLM Summary: {dedup_stats.get('llm_summary', 'N/A')}\n\n")
        
        # Token usage
        tokens = dedup_stats.get('tokens', {})
        f.write(f"Tokens used: {tokens.get('input', 0)} input, {tokens.get('output', 0)} output\n\n")
        
        f.write("="*100 + "\n")
        f.write("DUPLICATE GROUPS ANALYSIS\n")
        f.write("="*100 + "\n\n")
        
        duplicate_groups_detail = dedup_stats.get('duplicate_groups_detail', [])
        
        if duplicate_groups_detail:
            for group_num, group in enumerate(duplicate_groups_detail, 1):
                indices = group.get('workflow_indices', [])
                best_idx = group.get('best_version_index', indices[0] if indices else 0)
                reason = group.get('reason', 'No reason provided')
                confidence = group.get('confidence', 'N/A')
                
                f.write(f"\n{'─'*100}\n")
                f.write(f"GROUP {group_num}: {len(indices)} workflows identified as duplicates\n")
                f.write(f"{'─'*100}\n")
                f.write(f"Confidence: {confidence}\n")
                f.write(f"Reason: {reason}\n\n")
                
                for idx in indices:
                    if idx < len(original_workflows):
                        wf = original_workflows[idx]
                        status = "✓ KEPT" if idx == best_idx else "✗ REMOVED"
                        
                        f.write(f"{status} - Workflow #{idx}\n")
                        f.write(f"  Name: {wf.get('workflow_name', 'Unknown')}\n")
                        f.write(f"  Source: {wf.get('source', 'unknown')}\n")
                        f.write(f"  Pages: {wf.get('pdf_page_range', 'N/A')}\n")
                        f.write(f"  Steps: {len(wf.get('workflow_steps', []))}\n")
                        f.write(f"  Description: {wf.get('description', 'N/A')[:150]}...\n")
                        f.write("\n")
        else:
            f.write("No duplicate groups found.\n")
        
        f.write("\n" + "="*100 + "\n")
        f.write("ALL WORKFLOWS - BEFORE DEDUPLICATION\n")
        f.write("="*100 + "\n\n")
        
        for idx, wf in enumerate(original_workflows):
            status = "✓ KEPT" if idx in kept_indices else "✗ REMOVED"
            f.write(f"\n{status} - Workflow #{idx}\n")
            f.write(f"{'─'*100}\n")
            f.write(f"Name: {wf.get('workflow_name', 'Unknown')}\n")
            f.write(f"Source: {wf.get('source', 'unknown')}\n")
            f.write(f"Pages: {wf.get('pdf_page_range', 'N/A')}\n")
            f.write(f"Steps: {len(wf.get('workflow_steps', []))}\n")
            f.write(f"Description: {wf.get('description', 'N/A')}\n")
            
            # Show first 3 steps
            steps = wf.get('workflow_steps', [])
            if steps:
                f.write(f"\nFirst {min(3, len(steps))} steps:\n")
                for step in steps[:3]:
                    f.write(f"  {step.get('step_number', '?')}. {step.get('step_name', 'Unknown')}\n")
                if len(steps) > 3:
                    f.write(f"  ... and {len(steps) - 3} more steps\n")
            f.write("\n")
        
        f.write("\n" + "="*100 + "\n")
        f.write("FINAL WORKFLOWS - AFTER DEDUPLICATION\n")
        f.write("="*100 + "\n\n")
        
        for idx, wf in enumerate(deduplicated_workflows, 1):
            f.write(f"\nWorkflow #{idx}\n")
            f.write(f"{'─'*100}\n")
            f.write(f"Name: {wf.get('workflow_name', 'Unknown')}\n")
            f.write(f"Source: {wf.get('source', 'unknown')}\n")
            f.write(f"Pages: {wf.get('pdf_page_range', 'N/A')}\n")
            f.write(f"Steps: {len(wf.get('workflow_steps', []))}\n")
            f.write(f"Description: {wf.get('description', 'N/A')}\n\n")
        
        f.write("\n" + "="*100 + "\n")
        f.write("END OF REPORT\n")
        f.write("="*100 + "\n")
    
    print(f"✓ Deduplication report saved to: {report_file}")


# ============================================================================
# MAIN ORCHESTRATION
# ============================================================================

def merge_workflow_results(phase1_result: Dict, phase2_workflows: List[Dict]) -> Dict:
    """
    Merge results from Phase 1 (text) and Phase 2 (diagrams) into unified output.
    
    Args:
        phase1_result: Result dict from Phase 1 text extraction
        phase2_workflows: List of workflow dicts from Phase 2 diagram extraction
        
    Returns:
        Merged result dict
    """
    merged = {
        "extraction_metadata": {
            "timestamp": datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            "pdf_path": phase1_result.get("pdf_path", "Unknown"),
            "total_pages": phase1_result.get("total_pages", 0),
            "extraction_phases": {
                "phase_1_text": {
                    "enabled": True,
                    "workflows_found": phase1_result.get("total_workflows_found", 0),
                    "batches_processed": phase1_result.get("batches_processed", 0),
                    "model_used": phase1_result.get("model_used", "Unknown"),
                    "cost": phase1_result.get("cost_estimate", 0),
                    "tokens": phase1_result.get("tokens", {})
                },
                "phase_2_diagram": {
                    "enabled": ENABLE_DIAGRAM_EXTRACTION,
                    "workflows_found": len(phase2_workflows),
                    "method": "3-stage diagram extraction"
                }
            }
        },
        "workflows": {
            "text_based": phase1_result.get("workflows", []),
            "diagram_based": phase2_workflows
        },
        "summary": {
            "total_workflows": phase1_result.get("total_workflows_found", 0) + len(phase2_workflows),
            "text_workflows": phase1_result.get("total_workflows_found", 0),
            "diagram_workflows": len(phase2_workflows),
            "total_cost": phase1_result.get("cost_estimate", 0)
        }
    }
    
    return merged


def save_merged_results(merged_result: Dict, output_dir: str, pdf_path: str) -> str:
    """
    Save merged workflow extraction results to JSON file.
    
    Args:
        merged_result: Merged result dict
        output_dir: Output directory
        pdf_path: Original PDF path
        
    Returns:
        Path to saved JSON file
    """
    os.makedirs(output_dir, exist_ok=True)
    
    pdf_name = os.path.splitext(os.path.basename(pdf_path))[0]
    output_file = os.path.join(output_dir, f"{pdf_name}_complete_workflows.json")
    
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(merged_result, f, indent=2, ensure_ascii=False)
    
    return output_file


def print_extraction_summary(merged_result: Dict):
    """Print a formatted summary of the extraction results."""
    print(f"\n{'='*80}")
    print("WORKFLOW EXTRACTION COMPLETE - SUMMARY")
    print(f"{'='*80}")
    
    summary = merged_result.get("summary", {})
    metadata = merged_result.get("extraction_metadata", {})
    phase1 = metadata.get("extraction_phases", {}).get("phase_1_text", {})
    phase2 = metadata.get("extraction_phases", {}).get("phase_2_diagram", {})
    
    print(f"\nPDF: {metadata.get('pdf_path', 'Unknown')}")
    print(f"Total Pages: {metadata.get('total_pages', 0)}")
    print(f"Timestamp: {metadata.get('timestamp', 'Unknown')}")
    
    print(f"\n{'─'*80}")
    print("PHASE 1: TEXT-LEVEL WORKFLOW EXTRACTION")
    print(f"{'─'*80}")
    print(f"Workflows Found: {phase1.get('workflows_found', 0)}")
    print(f"Batches Processed: {phase1.get('batches_processed', 0)}")
    print(f"Model Used: {phase1.get('model_used', 'Unknown')}")
    print(f"Cost: ${phase1.get('cost', 0):.6f}")
    print(f"Tokens: {phase1.get('tokens', {}).get('input', 0)} input, {phase1.get('tokens', {}).get('output', 0)} output")
    
    print(f"\n{'─'*80}")
    print("PHASE 2: DIAGRAM-LEVEL WORKFLOW EXTRACTION")
    print(f"{'─'*80}")
    print(f"Workflows Found: {phase2.get('workflows_found', 0)}")
    print(f"Method: {phase2.get('method', 'Unknown')}")
    
    print(f"\n{'─'*80}")
    print("OVERALL SUMMARY")
    print(f"{'─'*80}")
    print(f"✓ Total Workflows Extracted: {summary.get('total_workflows', 0)}")
    print(f"  - Text-based: {summary.get('text_workflows', 0)}")
    print(f"  - Diagram-based: {summary.get('diagram_workflows', 0)}")
    print(f"✓ Total Cost: ${summary.get('total_cost', 0):.6f}")
    
    # List all workflows
    workflows = merged_result.get("workflows", {})
    text_workflows = workflows.get("text_based", [])
    diagram_workflows = workflows.get("diagram_based", [])
    
    if text_workflows:
        print(f"\n{'─'*80}")
        print("TEXT-BASED WORKFLOWS")
        print(f"{'─'*80}")
        for i, wf in enumerate(text_workflows, 1):
            steps = wf.get("workflow_steps", [])
            print(f"{i}. {wf.get('workflow_name', 'Unknown')}")
            print(f"   Description: {wf.get('description', 'N/A')[:80]}...")
            print(f"   Steps: {len(steps)}")
    
    if diagram_workflows:
        print(f"\n{'─'*80}")
        print("DIAGRAM-BASED WORKFLOWS")
        print(f"{'─'*80}")
        for i, wf in enumerate(diagram_workflows, 1):
            print(f"{i}. {wf.get('workflow_name', 'Unknown')}")
            print(f"   Description: {wf.get('description', 'N/A')[:80]}...")
            print(f"   Source: {wf.get('source_image', 'Unknown')}")


# ============================================================================
# COST CALCULATION AND SUMMARY
# ============================================================================

def calculate_and_display_total_cost(phase1_result: Dict, dedup_stats: Dict) -> Dict:
    """
    Calculate and display total cost for the entire pipeline.
    
    Args:
        phase1_result: Results from Phase 1 (text extraction with Nova)
        dedup_stats: Deduplication statistics
        
    Returns:
        Dict with complete cost breakdown
    """
    print(f"\n{'='*80}")
    print("COST ANALYSIS")
    print(f"{'='*80}\n")
    
    # Phase 1 (Nova 2) costs
    phase1_tokens = phase1_result.get("tokens", {})
    phase1_input_tokens = phase1_tokens.get("input", 0)
    phase1_output_tokens = phase1_tokens.get("output", 0)
    phase1_cost = nova_calculate_cost(phase1_input_tokens, phase1_output_tokens) if phase1_input_tokens > 0 else 0.0
    
    print("PHASE 1: Text-Level Workflow Extraction (Nova 2)")
    print(f"  Model: us.amazon.nova-2-omni-v1:0")
    print(f"  Input Tokens: {phase1_input_tokens:,}")
    print(f"  Output Tokens: {phase1_output_tokens:,}")
    print(f"  Total Tokens: {phase1_input_tokens + phase1_output_tokens:,}")
    print(f"  Pricing: $0.30 per 1M input, $2.50 per 1M output")
    print(f"  Cost: ${phase1_cost:.6f}\n")
    
    # Deduplication (Nova Lite) costs
    dedup_input_tokens = 0
    dedup_output_tokens = 0
    
    if dedup_stats:
        # Check if tokens are in nested "tokens" dict (from deduplicate_with_llm)
        if "tokens" in dedup_stats:
            dedup_input_tokens = dedup_stats.get("tokens", {}).get("input", 0)
            dedup_output_tokens = dedup_stats.get("tokens", {}).get("output", 0)
        # Fallback to llm_metadata if available
        elif "llm_metadata" in dedup_stats:
            dedup_input_tokens = dedup_stats.get("llm_metadata", {}).get("input_tokens", 0)
            dedup_output_tokens = dedup_stats.get("llm_metadata", {}).get("output_tokens", 0)
    
    dedup_cost = calculate_deduplication_cost(dedup_input_tokens, dedup_output_tokens) if dedup_input_tokens > 0 else 0.0
    
    print("DEDUPLICATION: LLM-Based Workflow Deduplication (Nova Lite)")
    print(f"  Model: us.amazon.nova-lite-v1:0")
    print(f"  Input Tokens: {dedup_input_tokens:,}")
    print(f"  Output Tokens: {dedup_output_tokens:,}")
    print(f"  Total Tokens: {dedup_input_tokens + dedup_output_tokens:,}")
    print(f"  Pricing: $0.30 per 1M input, $2.50 per 1M output")
    print(f"  Cost: ${dedup_cost:.6f}\n")
    
    # Total cost
    total_cost = phase1_cost + dedup_cost
    total_input_tokens = phase1_input_tokens + dedup_input_tokens
    total_output_tokens = phase1_output_tokens + dedup_output_tokens
    
    print(f"{'─'*80}")
    print("TOTAL PIPELINE COST")
    print(f"{'─'*80}")
    print(f"{'Component':<50} {'Cost':<15} {'% of Total':<15}")
    print(f"{'-'*80}")
    print(f"{'Phase 1 (Text Extraction)':<50} ${phase1_cost:>13.6f}  {(phase1_cost/total_cost)*100 if total_cost > 0 else 0:>13.1f}%")
    print(f"{'Deduplication':<50} ${dedup_cost:>13.6f}  {(dedup_cost/total_cost)*100 if total_cost > 0 else 0:>13.1f}%")
    print(f"{'-'*80}")
    print(f"{'TOTAL COST':<50} ${total_cost:>13.6f}  {'100.0%':>13}")
    print(f"\nTotal Tokens Used: {total_input_tokens + total_output_tokens:,}")
    print(f"{'='*80}\n")
    
    return {
        "phase1": {
            "input_tokens": phase1_input_tokens,
            "output_tokens": phase1_output_tokens,
            "total_tokens": phase1_input_tokens + phase1_output_tokens,
            "cost": phase1_cost
        },
        "deduplication": {
            "input_tokens": dedup_input_tokens,
            "output_tokens": dedup_output_tokens,
            "total_tokens": dedup_input_tokens + dedup_output_tokens,
            "cost": dedup_cost
        },
        "summary": {
            "total_input_tokens": total_input_tokens,
            "total_output_tokens": total_output_tokens,
            "total_tokens": total_input_tokens + total_output_tokens,
            "total_cost": total_cost
        }
    }


def main():
    """
    Main orchestration function for two-phase workflow extraction.
    """
    print("="*80)
    print("TWO-PHASE WORKFLOW EXTRACTION PIPELINE")
    print("="*80)
    print(f"PDF: {os.path.basename(PDF_PATH)}")
    print(f"Output: {OUTPUT_DIR}")
    print(f"Phase 1: Text extraction (batch size: {BATCH_SIZE})")
    print(f"Phase 2: Diagram extraction (enabled: {ENABLE_DIAGRAM_EXTRACTION})")
    print("="*80)
    
    # Validate PDF exists
    if not os.path.exists(PDF_PATH):
        print(f"\n[ERROR] PDF file not found: {PDF_PATH}")
        return
    
    # ========================================================================
    # PHASE 1: Text-Level Workflow Extraction
    # ========================================================================
    print(f"\n{'='*80}")
    print("PHASE 1: TEXT-LEVEL WORKFLOW EXTRACTION")
    print(f"{'='*80}\n")
    
    # Check if PDF has sufficient text content before running Phase 1
    # This prevents duplicate extraction from diagram-only PDFs
    if not has_sufficient_text_content(PDF_PATH):
        print(f"\n[INFO] Skipping Phase 1: PDF is primarily diagrams, not text-based workflows")
        print(f"       Phase 2 will handle diagram extraction\n")
        phase1_result = {
            "workflows": [],
            "total_workflows_found": 0,
            "total_pages": 0,
            "batches_processed": 0,
            "model_used": "Skipped (insufficient text content)",
            "pdf_path": os.path.basename(PDF_PATH),
            "cost_estimate": 0,
            "tokens": {"input": 0, "output": 0},
            "skipped_reason": "insufficient_text_content"
        }
    else:
        print("\nExtracting workflows from PDF using Nova model (Batch Mode - No Overlap)...")
        print(f"Processing PDF in non-overlapping batches for consistent results\n")
        
        phase1_result = extract_workflows_from_pdf(PDF_PATH, max_pages=MAX_PAGES)
        
        if phase1_result.get("error"):
            print(f"\n[ERROR] Phase 1 failed: {phase1_result.get('error')}")
            print("Continuing to Phase 2...")
            phase1_result = {
                "workflows": [],
                "total_workflows_found": 0,
                "total_pages": 0,
                "batches_processed": 0,
                "model_used": "Unknown",
                "pdf_path": os.path.basename(PDF_PATH),
                "cost_estimate": 0,
                "tokens": {"input": 0, "output": 0}
            }
        else:
            print(f"\n✓ Phase 1 complete: Found {phase1_result.get('total_workflows_found', 0)} text-based workflows")
            print(f"  Cost: ${phase1_result.get('cost_estimate', 0):.6f}")
    
    # ========================================================================
    # PHASE 2: Diagram-Level Workflow Extraction
    # ========================================================================
    phase2_workflows = []
    
    if ENABLE_DIAGRAM_EXTRACTION:
        pdf_name = os.path.splitext(os.path.basename(PDF_PATH))[0]
        image_output = os.path.join(IMAGE_OUTPUT_DIR, pdf_name)
        
        phase2_workflows = extract_diagram_workflows(PDF_PATH, image_output)
        
        print(f"✓ Phase 2 complete: Found {len(phase2_workflows)} diagram-based workflows")
    else:
        print(f"\n[INFO] Phase 2 (Diagram Extraction) is disabled")
    
    # ========================================================================
    # DEDUPLICATION (LLM-based with embedding fallback)
    # ========================================================================
    deduplication_stats = None
    
    if ENABLE_SEMANTIC_DEDUPLICATION:
        # Combine all workflows for deduplication
        all_workflows = phase1_result.get("workflows", []) + phase2_workflows
        
        if len(all_workflows) > 1:
            # Save original workflows before deduplication
            pdf_name = os.path.splitext(os.path.basename(PDF_PATH))[0]
            os.makedirs(DEDUPLICATION_REPORT_DIR, exist_ok=True)
            
            original_workflows_file = os.path.join(DEDUPLICATION_REPORT_DIR, f"{pdf_name}_original_workflows.json")
            with open(original_workflows_file, 'w', encoding='utf-8') as f:
                json.dump({
                    "pdf_name": pdf_name,
                    "total_workflows": len(all_workflows),
                    "workflows": all_workflows
                }, f, indent=2)
            print(f"\n✓ Saved original workflows to: {original_workflows_file}")
            
            # Try LLM-based deduplication first (primary method)
            deduplicated_workflows, deduplication_stats = deduplicate_with_llm(all_workflows)
            
            # Generate deduplication report
            generate_deduplication_report(
                pdf_name=pdf_name,
                original_workflows=all_workflows,
                deduplicated_workflows=deduplicated_workflows,
                dedup_stats=deduplication_stats,
                output_dir=DEDUPLICATION_REPORT_DIR
            )
            
            # If LLM failed, stats will have 'method': 'embedding' (fallback already applied)
            
            # Split back into text and diagram workflows based on source
            text_workflows_dedup = [wf for wf in deduplicated_workflows if wf.get("source") == "text"]
            diagram_workflows_dedup = [wf for wf in deduplicated_workflows if wf.get("source") == "diagram"]
            
            # Update results
            phase1_result["workflows"] = text_workflows_dedup
            phase1_result["total_workflows_found"] = len(text_workflows_dedup)
            phase2_workflows = diagram_workflows_dedup
        else:
            print(f"\n[INFO] Only {len(all_workflows)} workflow(s) found, skipping deduplication")
    
    # ========================================================================
    # MERGE AND SAVE RESULTS
    # ========================================================================
    print(f"\n{'='*80}")
    print("MERGING RESULTS AND SAVING OUTPUT")
    print(f"{'='*80}\n")
    
    merged_result = merge_workflow_results(phase1_result, phase2_workflows)
    
    # Add deduplication stats to metadata
    if deduplication_stats:
        merged_result["extraction_metadata"]["deduplication"] = deduplication_stats
    
    output_file = save_merged_results(merged_result, OUTPUT_DIR, PDF_PATH)
    
    print(f"✓ Results saved to: {output_file}")
    
    # ========================================================================
    # PRINT SUMMARY
    # ========================================================================
    print_extraction_summary(merged_result)
    
    # ========================================================================
    # COST ANALYSIS AND TOTAL CALCULATION
    # ========================================================================
    cost_analysis = calculate_and_display_total_cost(phase1_result, deduplication_stats if deduplication_stats else None)
    
    # Add cost analysis to merged results
    merged_result["cost_analysis"] = cost_analysis
    
    print(f"\n{'='*80}")
    print("PIPELINE COMPLETE")
    print(f"{'='*80}\n")


if __name__ == "__main__":
    main()
