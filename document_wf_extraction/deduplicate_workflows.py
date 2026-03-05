"""
Workflow Deduplication Module

This module provides functions to detect and remove duplicate workflows using:
1. LLM-based batch deduplication (primary method - using Nova Lite)
2. Embedding-based semantic similarity (fallback method - using Titan v2)

The LLM approach is preferred for accuracy and explainability, while embeddings
serve as a fast fallback if LLM fails.
"""

import json
import boto3
from typing import Dict, List, Tuple
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np

from create_embeddings import create_titan_embedding


# ============================================================================
# CONFIGURATION
# ============================================================================

BEDROCK_REGION = "us-east-1"
NOVA_LITE_MODEL = "us.amazon.nova-lite-v1:0"


# ============================================================================
# COST CALCULATION FOR DEDUPLICATION
# ============================================================================

def calculate_deduplication_cost(input_tokens: int, output_tokens: int) -> float:
    """
    Calculate cost for Nova Lite API call (deduplication).
    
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


# ============================================================================
# LLM-BASED DEDUPLICATION (PRIMARY METHOD)
# ============================================================================

def create_batch_deduplication_prompt(workflows: List[Dict]) -> str:
    """
    Create a prompt for batch workflow deduplication using Nova Lite.
    
    Args:
        workflows: List of workflow dictionaries
        
    Returns:
        Formatted prompt string
    """
    prompt = """You are a workflow deduplication expert. Analyze these workflows and identify duplicates.

TASK: Group workflows that represent the same business process, even if worded differently or extracted from different pages.

DUPLICATE CRITERIA:
- Same workflow name (allowing for minor variations like "Procedure" vs "Process")
- Same or very similar sequence of steps (order may vary slightly)
- Same business purpose/outcome
- One may be more detailed than the other, but they describe the same process
- If one workflow appears to be a partial extraction (e.g., missing ending steps due to page boundary), and another contains the full sequence including those steps, treat them as duplicates and prefer the more complete version

NOT DUPLICATES:
- Subprocesses vs main workflows (unless subprocess is extracted as standalone and also part of larger workflow)
- Different workflows that happen to share some common steps
- Workflows with completely different purposes

WORKFLOWS TO ANALYZE:

"""
    
    for idx, workflow in enumerate(workflows):
        prompt += f"\n{'='*80}\n"
        prompt += f"WORKFLOW #{idx}\n"
        prompt += f"{'='*80}\n"
        prompt += f"Name: {workflow.get('workflow_name', 'Unknown')}\n"
        prompt += f"Description: {workflow.get('description', 'N/A')}\n"
        prompt += f"Source: {workflow.get('source', 'unknown')}\n"
        prompt += f"Page Range: {workflow.get('pdf_page_range', 'N/A')}\n"
        
        steps = workflow.get('workflow_steps', [])
        if steps:
            prompt += f"Number of Steps: {len(steps)}\n"
            prompt += "Steps:\n"
            for step in steps[:15]:
                prompt += f"  {step.get('step_number', '?')}. {step.get('step_name', 'Unknown')}\n"
            if len(steps) > 10:
                prompt += f"  ... and {len(steps) - 10} more steps\n"
        else:
            prompt += "Number of Steps: 0 (diagram-based workflow)\n"
        
        prompt += "\n"
    
    prompt += f"""
{'='*80}

INSTRUCTIONS - SELECTION PRIORITY (RANKED BY IMPORTANCE):

STEP 1 - TEXT PRIORITY CHECK (DO THIS FIRST):
   If the duplicate group contains BOTH text-based AND diagram-based workflows:
   - Extract all text workflows and all diagram workflows separately
   - Calculate step count difference: ((diagram_steps - text_steps) / text_steps) * 100
   - IF step difference < 20%: SELECT TEXT WORKFLOW (text always wins when similar)
   - IF step difference >= 20% BUT < 30%: SELECT TEXT WORKFLOW (close enough to favor text)
   - IF step difference >= 30%: Compare quality and detail, may select diagram only if significantly better
   
   Example: Text=14 steps, Diagram=16 steps → (16-14)/14 = 14% difference → SELECT TEXT
   Example: Text=13 steps, Diagram=20 steps → (20-13)/13 = 54% difference → Can select diagram
   
STEP 2 - IF ALL SAME SOURCE TYPE (all text or all diagram):
   - Select based on COMPLETENESS (more steps = better)
   - Then CLARITY (better descriptions)
   - Then confidence score

STEP 3 - For each duplicate group:
   - Explain which workflows are text vs diagram in the reason field
   - Explain the step count calculation and why you chose that version

OUTPUT FORMAT (JSON only, no markdown):
{{
    "duplicate_groups": [
        {{
            "workflow_indices": [0, 3, 5],
            "reason": "All three describe the International Procurement Procedures workflow. Workflows #0 and #3 are text-based (16 and 14 steps), #5 is diagram (17 steps). Text workflows have 14% and 17% less steps than diagram. Since difference is <20%, selecting TEXT version #0 (more detailed text).",
            "best_version_index": 0,
            "confidence": 0.95
        }}
    ],
    "unique_workflows": [1, 2, 4],
    "total_original": {len(workflows)},
    "total_after_dedup": 0,
    "summary": "Brief summary of deduplication results"
}}

CRITICAL: 
- workflow_indices and unique_workflows must use the WORKFLOW # numbers shown above (0-indexed)
- Every workflow must appear in either a duplicate_group OR unique_workflows, not both
- best_version_index must be one of the indices in workflow_indices
- When outputting reason, ALWAYS mention source type (text vs diagram) and step counts
- Return ONLY valid JSON, no explanatory text before or after
"""
    
    return prompt


def call_nova_lite_for_deduplication(prompt: str) -> Dict:
    """
    Call Nova Lite model for batch workflow deduplication.
    
    Args:
        prompt: Formatted deduplication prompt
        
    Returns:
        Dict with deduplication results from LLM
    """
    try:
        client = boto3.client("bedrock-runtime", region_name=BEDROCK_REGION)
        
        request_body = {
            "messages": [
                {
                    "role": "user",
                    "content": [{"text": prompt}]
                }
            ],
            "inferenceConfig": {
                "temperature": 0.1,  # Low temperature for consistent results
                "maxTokens": 4096
            }
        }
        
        response = client.converse(
            modelId=NOVA_LITE_MODEL,
            messages=request_body["messages"],
            inferenceConfig=request_body["inferenceConfig"]
        )
        
        # Extract response text
        response_text = response["output"]["message"]["content"][0]["text"]
        
        # Parse JSON response
        # Remove markdown code blocks if present
        if "```json" in response_text:
            response_text = response_text.split("```json")[1].split("```")[0].strip()
        elif "```" in response_text:
            response_text = response_text.split("```")[1].split("```")[0].strip()
        
        result = json.loads(response_text)
        
        # Add token usage info
        result["_llm_metadata"] = {
            "model": NOVA_LITE_MODEL,
            "input_tokens": response["usage"]["inputTokens"],
            "output_tokens": response["usage"]["outputTokens"]
        }
        
        return result
        
    except Exception as e:
        print(f"[ERROR] Nova Lite call failed: {e}")
        return {"error": str(e)}


def filter_workflows_by_steps(workflows: List[Dict], min_steps: int = 3) -> Tuple[List[Dict], Dict]:
    """
    Filter out workflows with insufficient steps (minimum 3 steps required).
    
    Args:
        workflows: List of workflow dictionaries
        min_steps: Minimum number of steps required (default: 3, means workflows with ≤2 steps are removed)
        
    Returns:
        Tuple of (filtered_workflows, filter_stats)
    """
    if not workflows:
        return workflows, {
            "original_count": 0,
            "filtered_out": 0,
            "final_count": 0,
            "reason": "min_steps requirement"
        }
    
    print(f"\n{'='*80}")
    print("STEP-COUNT FILTERING")
    print(f"{'='*80}")
    print(f"Total workflows: {len(workflows)}")
    print(f"Minimum steps required: {min_steps}")
    print(f"Removing workflows with ≤ {min_steps-1} steps\n")
    
    filtered_workflows = []
    filtered_out = []
    
    for idx, workflow in enumerate(workflows):
        steps = workflow.get("workflow_steps", [])
        step_count = len(steps)
        
        if step_count >= min_steps:
            filtered_workflows.append(workflow)
        else:
            filtered_out.append({
                "index": idx,
                "name": workflow.get("workflow_name", "Unknown"),
                "step_count": step_count
            })
    
    # Print filtered out workflows
    if filtered_out:
        print(f"Workflows removed ({len(filtered_out)}):")
        for item in filtered_out:
            print(f"  ✗ #{item['index']}: '{item['name']}' ({item['step_count']} steps)")
    
    print(f"\n{'─'*80}")
    print(f"✓ Filtering complete")
    print(f"  Original workflows: {len(workflows)}")
    print(f"  Removed (≤{min_steps-1} steps): {len(filtered_out)}")
    print(f"  Remaining workflows: {len(filtered_workflows)}")
    print(f"{'='*80}\n")
    
    stats = {
        "original_count": len(workflows),
        "filtered_out": len(filtered_out),
        "final_count": len(filtered_workflows),
        "reason": f"min_steps={min_steps}",
        "removed_details": filtered_out
    }
    
    return filtered_workflows, stats


def deduplicate_with_llm(workflows: List[Dict]) -> Tuple[List[Dict], Dict]:
    """
    Remove duplicate workflows using Nova Lite LLM (batch approach).
    
    Args:
        workflows: List of workflow dictionaries
        
    Returns:
        Tuple of (deduplicated_workflows, deduplication_stats)
    """
    if not workflows:
        return workflows, {"duplicates_removed": 0, "original_count": 0, "final_count": 0, "method": "none"}
    
    # STEP 0: Filter workflows by step count (minimum 3 steps)
    print(f"\n{'='*80}")
    print("DEDUPLICATION PIPELINE")
    print(f"{'='*80}")
    workflows_after_filter, filter_stats = filter_workflows_by_steps(workflows, min_steps=3)
    
    if not workflows_after_filter:
        print("[WARNING] All workflows filtered out due to insufficient steps (< 3)")
        return workflows_after_filter, {
            "method": "filter_only",
            "filter_stats": filter_stats,
            "duplicates_removed": 0,
            "original_count": len(workflows),
            "final_count": 0
        }
    
    if len(workflows_after_filter) == 1:
        return workflows_after_filter, {
            "method": "filter_only",
            "filter_stats": filter_stats,
            "duplicates_removed": 0,
            "original_count": len(workflows),
            "final_count": 1
        }
    
    print(f"\n{'='*80}")
    print("LLM-BASED BATCH DEDUPLICATION")
    print(f"{'='*80}")
    print(f"Total workflows: {len(workflows_after_filter)}")
    print(f"Model: {NOVA_LITE_MODEL}")
    print(f"Method: Single batch call\n")
    
    # Step 1: Create prompt
    print("[Step 1/3] Creating batch deduplication prompt...")
    prompt = create_batch_deduplication_prompt(workflows_after_filter)
    print(f"  ✓ Prompt created ({len(prompt)} chars)\n")
    
    # Step 2: Call Nova Lite
    print("[Step 2/3] Calling Nova Lite for deduplication analysis...")
    llm_result = call_nova_lite_for_deduplication(prompt)
    
    if "error" in llm_result:
        print(f"  ✗ LLM call failed: {llm_result['error']}")
        print("  → Returning filtered workflows without LLM deduplication.\n")
        # Return workflows after filter but without LLM dedup
        return workflows_after_filter, {
            "method": "llm_failed_after_filter",
            "filter_stats": filter_stats,
            "duplicates_removed": 0,
            "original_count": len(workflows),
            "final_count": len(workflows_after_filter),
            "error": llm_result['error']
        }
    
    metadata = llm_result.get("_llm_metadata", {})
    print(f"  ✓ LLM response received")
    print(f"    Tokens: {metadata.get('input_tokens', 0)} input, {metadata.get('output_tokens', 0)} output\n")
    
    # Step 3: Process LLM results
    print("[Step 3/3] Processing deduplication results...")
    
    duplicate_groups = llm_result.get("duplicate_groups", [])
    unique_indices = set(llm_result.get("unique_workflows", []))
    
    print(f"  Duplicate groups found: {len(duplicate_groups)}")
    
    # Collect all indices that appear in duplicate groups
    all_duplicate_indices = set()
    for group in duplicate_groups:
        indices = group.get("workflow_indices", [])
        all_duplicate_indices.update(indices)
    
    # Show duplicate groups and build final indices set
    for group in duplicate_groups:
        indices = group.get("workflow_indices", [])
        best_idx = group.get("best_version_index", indices[0] if indices else 0)
        reason = group.get("reason", "No reason provided")
        
        # COMMENTED OUT: Diagram preference logic for future reference
        # To re-enable diagram preference, uncomment the code below:
        # ===================================================================
        # diagram_indices = [idx for idx in indices if idx < len(workflows_after_filter) and workflows_after_filter[idx].get("source") == "diagram"]
        # text_indices = [idx for idx in indices if idx < len(workflows_after_filter) and workflows_after_filter[idx].get("source") == "text"]
        # 
        # if diagram_indices and best_idx in text_indices:
        #     # LLM chose text but diagram exists - override to prefer diagram
        #     best_idx = diagram_indices[0]
        #     print(f"\n  Group: {len(indices)} workflows [DIAGRAM PREFERENCE ENFORCED]")
        # else:
        #     print(f"\n  Group: {len(indices)} workflows")
        # ===================================================================
        
        print(f"\n  Group: {len(indices)} workflows")
        print(f"    Reason: {reason}")
        print(f"    Workflows:")
        for idx in indices:
            marker = "[KEEP]" if idx == best_idx else "[REMOVE]"
            if idx < len(workflows_after_filter):  # Safety check
                wf = workflows_after_filter[idx]
                source_marker = f" ({wf.get('source', 'unknown')})"
                print(f"      {marker} #{idx}: {wf.get('workflow_name', 'Unknown')}{source_marker}")
            else:
                print(f"      [ERROR] #{idx}: Index out of range")
        
        # Add best version to unique indices
        if best_idx < len(workflows_after_filter):
            unique_indices.add(best_idx)
    
    # Ensure all workflows are accounted for
    # If a workflow index is not in duplicate_groups or unique_workflows, add it to unique
    for i in range(len(workflows_after_filter)):
        if i not in all_duplicate_indices and i not in unique_indices:
            print(f"\n  [WARNING] Workflow #{i} not mentioned by LLM, keeping it as unique")
            unique_indices.add(i)
    
    # Create deduplicated list (only valid indices from filtered workflows)
    valid_unique_indices = [i for i in sorted(unique_indices) if i < len(workflows_after_filter)]
    deduplicated_workflows = [workflows_after_filter[i] for i in valid_unique_indices]
    
    duplicates_removed_by_llm = len(workflows_after_filter) - len(deduplicated_workflows)
    total_duplicates_removed = len(workflows) - len(deduplicated_workflows)  # Include filtered workflows
    
    stats = {
        "method": "llm_batch_with_filter",
        "model": NOVA_LITE_MODEL,
        "original_count": len(workflows),
        "filtered_count": filter_stats.get("filtered_out", 0),
        "duplicates_removed_by_filter": filter_stats.get("filtered_out", 0),
        "duplicates_removed_by_llm": duplicates_removed_by_llm,
        "duplicates_removed": total_duplicates_removed,
        "final_count": len(deduplicated_workflows),
        "duplicate_groups": len(duplicate_groups),
        "llm_summary": llm_result.get("summary", ""),
        "filter_stats": filter_stats,
        "tokens": {
            "input": metadata.get("input_tokens", 0),
            "output": metadata.get("output_tokens", 0)
        },
        "duplicate_groups_detail": duplicate_groups,  # Store for report
        "llm_raw_response": llm_result  # Store full LLM response
    }
    
    print(f"\n{'─'*80}")
    print(f"✓ Full deduplication pipeline complete")
    print(f"  Original workflows: {stats['original_count']}")
    print(f"  Filtered out (≤2 steps): {stats['duplicates_removed_by_filter']}")
    print(f"  LLM duplicates removed: {stats['duplicates_removed_by_llm']}")
    print(f"  Total removed: {stats['duplicates_removed']}")
    print(f"  Final workflows: {stats['final_count']}")
    print(f"  Summary: {stats['llm_summary']}")
    print(f"{'='*80}\n")
    
    return deduplicated_workflows, stats


# ============================================================================
# EMBEDDING-BASED DEDUPLICATION (FALLBACK METHOD - COMMENTED OUT)
# ============================================================================
# Uncomment the functions below to enable embedding-based fallback deduplication
# if LLM-based deduplication is not producing good results

# def calculate_workflow_quality_score(workflow: Dict) -> float:
#     """
#     Calculate quality score for a workflow to select the best version when duplicates are found.
#     
#     Scoring factors:
#     - Number of steps (more steps = more detailed)
#     - Description length (longer = more detailed)
#     - Confidence score (if available from metadata)
#     - Source type (text vs diagram preference)
#     
#     Args:
#         workflow: Workflow dictionary
#         
#     Returns:
#         Quality score (higher is better)
#     """
#     score = 0.0
#     
#     # Factor 1: Number of steps (weight: 0.4)
#     steps = workflow.get("workflow_steps", [])
#     if steps:
#         score += len(steps) * 0.4
#     
#     # Factor 2: Description length (weight: 0.2)
#     description = workflow.get("description", "")
#     if description:
#         # Normalize to 0-10 range (assume max 500 chars)
#         desc_score = min(len(description) / 50, 10)
#         score += desc_score * 0.2
#     
#     # Factor 3: Confidence score from metadata (weight: 0.3)
#     confidence = workflow.get("confidence_score", 0.7)  # Default to 0.7 if not present
#     score += confidence * 10 * 0.3
#     
#     # Factor 4: Source type preference (weight: 0.1)
#     # Prefer text-based workflows as they tend to be more detailed
#     source = workflow.get("source", "text")
#     if source == "text":
#         score += 1.0 * 0.1
#     else:
#         score += 0.5 * 0.1
#     
#     return score


# def deduplicate_with_embeddings(workflows: List[Dict], similarity_threshold: float = 0.85) -> Tuple[List[Dict], Dict]:
#     """
#     Remove duplicate workflows using semantic similarity of descriptions (fallback method).
#     
#     Uses Amazon Titan embeddings to compare workflow descriptions and identify duplicates.
#     When duplicates are found, keeps the workflow with the highest quality score.
#     
#     Args:
#         workflows: List of workflow dictionaries
#         similarity_threshold: Cosine similarity threshold for duplicate detection (0.85 = 85% similar)
#         
#     Returns:
#         Tuple of (deduplicated_workflows, deduplication_stats)
#     """
#     if not workflows:
#         return workflows, {"duplicates_removed": 0, "original_count": 0, "final_count": 0, "method": "none"}
#     
#     print(f"\n{'='*80}")
#     print("EMBEDDING-BASED SEMANTIC DEDUPLICATION (FALLBACK)")
#     print(f"{'='*80}")
#     print(f"Total workflows before deduplication: {len(workflows)}")
#     print(f"Similarity threshold: {similarity_threshold:.2f}")
#     print(f"Using: Amazon Titan Embed Text v2\n")
#     
#     # Step 1: Create embeddings for all workflow descriptions
#     print("[Step 1/3] Creating embeddings for workflow descriptions...")
#     workflow_embeddings = []
#     
#     for idx, workflow in enumerate(workflows, 1):
#         workflow_name = workflow.get("workflow_name", "Unknown")
#         description = workflow.get("description", "")
#         
#         # Combine name and description for better matching
#         text_to_embed = f"{workflow_name}. {description}"
#         
#         print(f"  [{idx}/{len(workflows)}] Embedding: {workflow_name[:50]}...", end="")
#         
#         try:
#             embedding = create_titan_embedding(text_to_embed)
#             workflow_embeddings.append(embedding)
#             print(" ✓")
#         except Exception as e:
#             print(f" ✗ Error: {e}")
#             workflow_embeddings.append(None)
#     
#     # Step 2: Find duplicate clusters
#     print(f"\n[Step 2/3] Detecting duplicate workflows...")
#     print(f"  Computing pairwise similarity matrix...\n")
#     duplicate_groups = []
#     processed = set()
#     
#     # Convert embeddings to numpy array for sklearn
#     embeddings_array = np.array([emb for emb in workflow_embeddings if emb is not None])
#     valid_indices = [i for i, emb in enumerate(workflow_embeddings) if emb is not None]
#     
#     # Compute full similarity matrix
#     similarity_matrix = cosine_similarity(embeddings_array, embeddings_array)
#     
#     # Print similarity scores for all pairs (for debugging)
#     print("  Similarity scores between all workflows:")
#     print(f"  {'─'*80}")
#     for i in range(len(valid_indices)):
#         for j in range(i + 1, len(valid_indices)):
#             idx_i = valid_indices[i]
#             idx_j = valid_indices[j]
#             sim_score = similarity_matrix[i][j]
#             
#             wf_i_name = workflows[idx_i].get('workflow_name', 'Unknown')[:40]
#             wf_j_name = workflows[idx_j].get('workflow_name', 'Unknown')[:40]
#             
#             # Highlight high similarities
#             marker = "⚠️  DUPLICATE" if sim_score >= similarity_threshold else "   "
#             print(f"  {marker} [{idx_i}] vs [{idx_j}]: {sim_score:.4f}")
#             print(f"         {wf_i_name}")
#             print(f"         {wf_j_name}")
#             print()
#     
#     print(f"  {'─'*80}\n")
#     
#     for i in range(len(workflows)):
#         if i in processed or workflow_embeddings[i] is None:
#             continue
#         
#         # Find all workflows similar to this one
#         similar_indices = [i]
#         
#         # Get index in embeddings_array
#         i_array_idx = valid_indices.index(i)
#         
#         for j in range(i + 1, len(workflows)):
#             if j in processed or workflow_embeddings[j] is None:
#                 continue
#             
#             # Get index in embeddings_array
#             j_array_idx = valid_indices.index(j)
#             
#             # Get similarity from precomputed matrix
#             similarity = similarity_matrix[i_array_idx][j_array_idx]
#             
#             if similarity >= similarity_threshold:
#                 similar_indices.append(j)
#                 processed.add(j)
#                 print(f"  ✓ Marking [{i}] and [{j}] as duplicates (similarity: {similarity:.4f})")
#         
#         if len(similar_indices) > 1:
#             duplicate_groups.append(similar_indices)
#             print(f"\n  Found duplicate group: {len(similar_indices)} workflows")
#             for idx in similar_indices:
#                 wf = workflows[idx]
#                 print(f"    - [{idx}] {wf.get('workflow_name', 'Unknown')} (source: {wf.get('source', 'unknown')})")
#             print()
#         
#         processed.add(i)
#     
#     print(f"\n  Total duplicate groups found: {len(duplicate_groups)}")
#     
#     # Step 3: Select best workflow from each duplicate group
#     print(f"\n[Step 3/3] Selecting best version from each duplicate group...")
#     indices_to_keep = set(range(len(workflows)))
#     duplicates_removed = 0
#     
#     for group in duplicate_groups:
#         # Calculate quality score for each workflow in the group
#         scores = [(idx, calculate_workflow_quality_score(workflows[idx])) for idx in group]
#         scores.sort(key=lambda x: x[1], reverse=True)
#         
#         best_idx = scores[0][0]
#         
#         print(f"\n  Duplicate group: {len(group)} workflows")
#         for idx, score in scores:
#             wf = workflows[idx]
#             marker = "[KEEP]" if idx == best_idx else "[REMOVE]"
#             print(f"    {marker} {wf.get('workflow_name', 'Unknown')} (score: {score:.2f}, steps: {len(wf.get('workflow_steps', []))})")
#         
#         # Remove all except the best one
#         for idx, _ in scores[1:]:
#             indices_to_keep.discard(idx)
#             duplicates_removed += 1
#     
#     # Create deduplicated list
#     deduplicated_workflows = [workflows[i] for i in sorted(indices_to_keep)]
#     
#     stats = {
#         "method": "embedding",
#         "duplicates_removed": duplicates_removed,
#         "original_count": len(workflows),
#         "final_count": len(deduplicated_workflows),
#         "duplicate_groups": len(duplicate_groups),
#         "similarity_threshold": similarity_threshold
#     }
#     
#     print(f"\n{'─'*80}")
#     print(f"✓ Deduplication complete")
#     print(f"  Original workflows: {stats['original_count']}")
#     print(f"  Duplicates removed: {stats['duplicates_removed']}")
#     print(f"  Final workflows: {stats['final_count']}")
#     print(f"{'='*80}\n")
#     
#     return deduplicated_workflows, stats
