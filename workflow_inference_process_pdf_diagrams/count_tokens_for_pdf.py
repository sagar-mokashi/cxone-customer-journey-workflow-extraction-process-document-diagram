"""
Real Token Counter for PDF Processing
Counts actual tokens for:
- Stage 1: Arrow extraction
- Stage 2: Mermaid generation
- Stage 3: Workflow name & description extraction
For one PDF (lost_and_found.pdf)
"""

import boto3
import json
import fitz
from pdf_image_conversion import enhance_workflow_image
from handle_process_doc_pdf_with_image import image_base64_encoder
from create_mermaid_from_image import extract_workflow_name_from_stage1
from two_stage_mermaid_extraction import stage1_extract_arrows
import re

bedrock_client = boto3.client("bedrock-runtime", region_name="us-west-2")

class TokenCounter:
    def __init__(self, model_name="Sonnet 4.5"):
        self.stages = {}
        self.model_name = model_name
    
    def add_tokens(self, stage_name, input_tokens, output_tokens):
        if stage_name not in self.stages:
            self.stages[stage_name] = {"input": 0, "output": 0, "calls": 0}
        self.stages[stage_name]["input"] += input_tokens
        self.stages[stage_name]["output"] += output_tokens
        self.stages[stage_name]["calls"] += 1
        print(f"  [OK] {stage_name}: {input_tokens} input + {output_tokens} output tokens")
    
    def get_total_tokens(self):
        total_input = sum(s["input"] for s in self.stages.values())
        total_output = sum(s["output"] for s in self.stages.values())
        return total_input, total_output
    
    def calculate_cost(self):
        """Calculate cost based on model and token counts"""
        pricing = {
            "Sonnet 4.5": {"input": 3.0, "output": 15.0},
            "Opus 4.5": {"input": 15.0, "output": 75.0}
        }
        
        # Handle Hybrid mode - calculate per stage
        if "Hybrid" in self.model_name:
            opus_pricing = pricing["Opus 4.5"]
            sonnet_pricing = pricing["Sonnet 4.5"]
            
            # Stage 1 uses Opus, Stage 2-3 use Sonnet
            stage1_input = self.stages.get("Stage 1: Arrow Extraction", {}).get("input", 0)
            stage1_output = self.stages.get("Stage 1: Arrow Extraction", {}).get("output", 0)
            
            stage2_input = self.stages.get("Stage 2: Mermaid Generation", {}).get("input", 0)
            stage2_output = self.stages.get("Stage 2: Mermaid Generation", {}).get("output", 0)
            
            stage3_input = self.stages.get("Stage 3: Name & Description (from Stage 1)", {}).get("input", 0)
            stage3_output = self.stages.get("Stage 3: Name & Description (from Stage 1)", {}).get("output", 0)
            
            # Calculate costs
            stage1_input_cost = (stage1_input / 1_000_000) * opus_pricing["input"]
            stage1_output_cost = (stage1_output / 1_000_000) * opus_pricing["output"]
            
            stage23_input_cost = ((stage2_input + stage3_input) / 1_000_000) * sonnet_pricing["input"]
            stage23_output_cost = ((stage2_output + stage3_output) / 1_000_000) * sonnet_pricing["output"]
            
            input_cost = stage1_input_cost + stage23_input_cost
            output_cost = stage1_output_cost + stage23_output_cost
            total_input = stage1_input + stage2_input + stage3_input
            total_output = stage1_output + stage2_output + stage3_output
        else:
            # Standard mode - use same pricing for all stages
            p = pricing.get(self.model_name, pricing["Sonnet 4.5"])
            total_input, total_output = self.get_total_tokens()
            input_cost = (total_input / 1_000_000) * p["input"]
            output_cost = (total_output / 1_000_000) * p["output"]
        
        return input_cost, output_cost, total_input, total_output
    
    def print_summary(self):
        print(f"\n{'='*80}")
        print(f"TOKEN COUNT SUMMARY - {self.model_name}")
        print(f"{'='*80}\n")
        
        for stage_name, data in self.stages.items():
            print(f"{stage_name} ({data['calls']} calls):")
            print(f"  Input:  {data['input']:>6} tokens")
            print(f"  Output: {data['output']:>6} tokens")
            print(f"  Total:  {data['input'] + data['output']:>6} tokens\n")
        
        total_input, total_output = self.get_total_tokens()
        input_cost, output_cost, _, _ = self.calculate_cost()
        
        print(f"{'='*80}")
        print(f"TOTAL TOKENS: {total_input} input + {total_output} output = {total_input + total_output} tokens")
        print(f"{'='*80}")
        print(f"\nCOST BREAKDOWN ({self.model_name}):")
        print(f"  Input cost:  ${input_cost:.4f} ({total_input} tokens)")
        print(f"  Output cost: ${output_cost:.4f} ({total_output} tokens)")
        print(f"  Total cost:  ${input_cost + output_cost:.4f}")
        print(f"{'='*80}\n")

# ============================================================================
# STAGE 1: ARROW EXTRACTION (AWS Bedrock)
# ============================================================================

def count_tokens_stage1(file_type, image_base64, model_id):
    """Call Stage 1 and count tokens"""
    
    stage1_prompt = """You are analyzing a workflow diagram. Your task is to describe what you see in structured natural language.

IMPORTANT: ONLY extract nodes that are part of the workflow (connected by arrows). Ignore:
- Text annotations or comments that are not in shapes
- Legend boxes or reference information
- Decorative elements
- Standalone text not connected to the flow

TASK 1: LIST ALL WORKFLOW NODES
For each shape (box, diamond, circle) that has arrows connecting it to other shapes, output one line:
NODE_N: [TYPE] "exact text inside"

Where TYPE is: RECTANGLE, DIAMOND, CIRCLE, OVAL, or PARALLELOGRAM

RULE: Only list nodes that have at least one arrow connecting to or from them.

Example:
NODE_1: CIRCLE "Start"
NODE_2: RECTANGLE "Enter customer details"
NODE_3: DIAMOND "Is data valid?"
NODE_4: RECTANGLE "Save to database"

TASK 2: LIST ALL ARROWS
For each arrow/line connecting nodes, output one line:
ARROW_N: FROM [node description] TO [node description] DIRECTION: [up/down/left/right/diagonal-up/diagonal-down] LABEL: [text on arrow or NONE]

CRITICAL - BACKWARD ARROWS:
Workflows often have retry/loop/error-handling arrows that point BACKWARD (upward or leftward) to earlier steps.
These backward arrows are JUST AS IMPORTANT as forward arrows - do NOT skip them.

How to identify backward arrows:
1. Look for arrows pointing from bottom nodes to top nodes (upward ↑)
2. Look for arrows pointing from right nodes to left nodes (leftward ←)
3. Look for curved arrows that loop back (⤴)
4. Common text on backward arrows: "Retry", "Error", "Failed", "Repeat", "Loop back"

SCAN THE IMAGE TWICE:
- First pass: Find all forward arrows (top-to-bottom, left-to-right)
- Second pass: Find all backward arrows (bottom-to-top, right-to-left)

Rules for arrows:
- Describe FROM and TO using the node's text (not IDs yet)
- LABEL is the text written ON or BESIDE the arrow line
- If arrow has NO visible text, write: LABEL: NONE
- Include ALL arrows, even if they go backward, upward, or curve around
- DO NOT add "Yes", "No", "True", "False" or any other label unless you see those exact words on the arrow
- DO NOT infer labels based on logic or typical patterns
- DO NOT skip arrows - include every single one you see

Example:
ARROW_1: FROM "Start" TO "Enter customer details" DIRECTION: down LABEL: NONE
ARROW_2: FROM "Is data valid?" TO "Save to database" DIRECTION: down LABEL: Yes
ARROW_3: FROM "Is data valid?" TO "Enter customer details" DIRECTION: left LABEL: NONE
ARROW_4: FROM "Save to database" TO "Start" DIRECTION: up LABEL: Reset (backward arrow)
ARROW_5: FROM "Validation failed" TO "Enter customer details" DIRECTION: up LABEL: Retry (backward loop)
ARROW_6: FROM "Error occurred" TO "Select option" DIRECTION: diagonal-up LABEL: NONE (backward diagonal)

CRITICAL RULES:
1. BACKWARD ARROWS ARE MANDATORY - Scan for upward/leftward arrows separately
2. DIRECTION IS REQUIRED - Every arrow must have: DIRECTION: up/down/left/right/diagonal-up/diagonal-down
3. NO LABEL = "LABEL: NONE" - Never skip the label field
4. NO ASSUMPTIONS - Don't add Yes/No/True/False unless visible on the arrow
5. CONNECTED NODES ONLY - Ignore comment boxes and annotations
6. VERIFY TWICE - After listing all arrows, scan image again for missed backward arrows

SWIMLANES - CRITICAL INSTRUCTION:
    Swimlanes are horizontal or vertical lane containers/groupings in the diagram.
    IGNORE swimlanes completely - do NOT:
    - Include swimlane names/labels as nodes (e.g., "Sales", "Approval", "IT Department")
    - Include swimlane dividers/boundaries as connections or nodes
    - Create arrows between swimlane headers
    - Extract swimlane structural elements

    ONLY extract nodes and arrows that represent actual workflow steps and decisions.
    Swimlanes are visual organization only - extract the logical flow within and across them.

    Example: If a diagram has "Sales Department" and "IT Department" swimlanes:
    - IGNORE: "Sales Department" and "IT Department" as nodes
    - DO EXTRACT: All the actual process steps (boxes, diamonds) and their connections
    - DO EXTRACT: Arrows connecting steps across swimlanes

    If a swimlane contains steps like:
    [Sales]: "Create Order" → "Process Payment" → [IT]: "Fulfill Order" → "Ship Item"
    Extract only the actual steps and their connections, not the swimlane names.

BEFORE YOU OUTPUT - VERIFICATION CHECKLIST:
Scan the image one final time and verify:
□ Did I document ALL arrows pointing upward? (backward arrows)
□ Did I document ALL arrows pointing leftward? (backward arrows)
□ Did I document ALL curved/looped arrows? (backward arrows)
□ Did I include the DIRECTION for each arrow?
□ Did I avoid adding Yes/No labels unless they're actually visible?
□ Did I write "LABEL: NONE" for blank arrows?

If you missed any backward arrows, add them now before outputting.

Now analyze the image and output:

Now analyze the image and output:
1. All NODE_N lines (only connected nodes)
2. Then all ARROW_N lines"""

    try:
        response = bedrock_client.invoke_model(
            modelId=model_id,
            contentType="application/json",
            accept="application/json",
            body=json.dumps({
                "anthropic_version": "bedrock-2023-05-31",
                "max_tokens": 20000,
                "system": """You are a workflow diagram analyzer. Your job is to see what's actually in the image, not what makes logical sense.

Rules:
1. Extract EVERY box/shape you see that are connected through arrows
2. Extract EVERY arrow/line connecting boxes
3. Its your job to trace backward and upward arrows correctly. Validate all connections.
4. If swimlanes are present, ignore them for now - focus on nodes and arrows only
5. Never skip or assume connections
6. Never add boxes or arrows that aren't visible
7. When uncertain, ask for clarification rather than guess""",
                "messages": [
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "image",
                                "source": {
                                    "type": "base64",
                                    "media_type": file_type,
                                    "data": image_base64
                                }
                            },
                            {
                                "type": "text",
                                "text": stage1_prompt
                            }
                        ]
                    }
                ]
            })
        )
        
        result = json.loads(response["body"].read())
        
        # Extract token usage
        input_tokens = result.get("usage", {}).get("input_tokens", 0)
        output_tokens = result.get("usage", {}).get("output_tokens", 0)
        stage1_output = result["content"][0]["text"]
        
        return input_tokens, output_tokens, stage1_output
    
    except Exception as e:
        print(f"  [ERROR] Stage 1 error: {str(e)}")
        return 0, 0, None

# ============================================================================
# STAGE 2: MERMAID CODE GENERATION (AWS Bedrock)
# ============================================================================

def count_tokens_stage2(file_type, image_base64, stage1_output, model_id):
    """Call Stage 2 and count tokens"""
    
    stage2_prompt = f"""Convert the following workflow description to mermaid flowchart code.

WORKFLOW DESCRIPTION:
{stage1_output}

CONVERSION RULES:
1. Assign IDs (A, B, C, D...) to nodes in the order they first appear
2. Node type mapping:
   - TASK → [text]
   - GATEWAY → {{text}}
   - EVENT → ((text))
   - INTERMEDIATE_EVENT → ([text])

3. Arrow conversion:
   - "LABEL: NONE" → use plain arrow: A --> B
   - "LABEL: text" → use labeled arrow: A -->|text| B
   - Do NOT add any labels not specified in the description
   - Preserve backward arrows (upward/leftward arrows are valid)

4. Match arrows to node IDs by matching the node text descriptions exactly

IMPORTANT RULES FOR MERMAID:
- Each arrow is ONE connection (A→B is different from B→C)
- Do NOT create shortcut arrows (e.g., do NOT create A→C unless explicitly stated)
- Backward/upward arrows are valid in mermaid (use --> syntax)
- Text on arrows becomes: A -->|text| B (with pipe symbols, no spaces before first pipe)

OUTPUT FORMAT:
flowchart TD
    A[node text]
    B[node text]
    
    A --> B
    B -->|label| C
    D -->|Retry| A

CRITICAL:
- Output ONLY valid mermaid code
- NO explanations or comments
- NO backticks or markdown formatting
- Match node IDs consistently
- If a node or arrow is unclear, skip it rather than guess
- Preserve the exact flow shown in the diagram

Generate the mermaid code now:"""

    try:
        response = bedrock_client.invoke_model(
            modelId=model_id,
            contentType="application/json",
            accept="application/json",
            body=json.dumps({
                "anthropic_version": "bedrock-2023-05-31",
                "max_tokens": 10000,
                "messages": [
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "image",
                                "source": {
                                    "type": "base64",
                                    "media_type": file_type,
                                    "data": image_base64
                                }
                            },
                            {
                                "type": "text",
                                "text": stage2_prompt
                            }
                        ]
                    }
                ]
            })
        )
        
        result = json.loads(response["body"].read())
        input_tokens = result.get("usage", {}).get("input_tokens", 0)
        output_tokens = result.get("usage", {}).get("output_tokens", 0)
        mermaid_code = result["content"][0]["text"]
        
        return input_tokens, output_tokens, mermaid_code
    
    except Exception as e:
        print(f"  [ERROR] Stage 2 error: {str(e)}")
        return 0, 0, None

# ============================================================================
# STAGE 3: WORKFLOW NAME & DESCRIPTION EXTRACTION (Cost-Optimized using Stage 1)
# ============================================================================

def count_tokens_stage3(stage1_output, model_id):
    """Extract workflow name and description from Stage 1 text output (cost-effective)"""
    
    name_prompt = f"""Based on this workflow description extracted from a diagram, determine:
1. The main workflow name/title (3-5 words max) - infer from the process flow
2. A brief description of what this workflow does (1-2 sentences)

WORKFLOW DESCRIPTION:
{stage1_output}

OUTPUT JSON ONLY:
{{
  "workflow_name": "Name Here",
  "workflow_description": "Description here"
}}"""

    try:
        response = bedrock_client.invoke_model(
            modelId=model_id,
            contentType="application/json",
            accept="application/json",
            body=json.dumps({
                "anthropic_version": "bedrock-2023-05-31",
                "max_tokens": 1000,
                "messages": [
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "text",
                                "text": name_prompt
                            }
                        ]
                    }
                ]
            })
        )
        
        result = json.loads(response["body"].read())
        input_tokens = result.get("usage", {}).get("input_tokens", 0)
        output_tokens = result.get("usage", {}).get("output_tokens", 0)
        name_data = result["content"][0]["text"]
        
        # Parse JSON - Extract JSON from response
        try:
            # Try direct parsing first
            name_data = json.loads(name_data)
        except:
            # If that fails, extract JSON from the text
            try:
                json_start = name_data.find('{')
                json_end = name_data.rfind('}') + 1
                if json_start >= 0 and json_end > json_start:
                    json_str = name_data[json_start:json_end]
                    name_data = json.loads(json_str)
                else:
                    print(f"  [DEBUG] No JSON found in response: {name_data[:200]}")
                    name_data = {"workflow_name": "Unknown", "workflow_description": ""}
            except Exception as json_err:
                print(f"  [DEBUG] Failed to parse JSON: {str(json_err)}")
                print(f"  [DEBUG] Raw response: {name_data[:200]}")
                name_data = {"workflow_name": "Unknown", "workflow_description": ""}
        
        return input_tokens, output_tokens, name_data
    
    except Exception as e:
        print(f"  [ERROR] Stage 3 error: {str(e)}")
        return 0, 0, {}

# ============================================================================
# MAIN: PROCESS ONE PDF
# ============================================================================

def process_pdf_with_token_counting(pdf_name, model_type="sonnet", stage1_model=None, stage2_model=None, stage3_model=None):
    """
    Process one PDF and count all tokens
    model_type: 'sonnet', 'opus', or 'hybrid'
    stage1_model, stage2_model, stage3_model: Override models for specific stages (for hybrid mode)
    """
    
    # Set model IDs based on mode
    if model_type.lower() == "hybrid":
        # Hybrid: Opus for Stage 1 (better understanding), Sonnet for Stages 2-3 (cost-effective)
        stage1_model_id = "arn:aws:bedrock:us-west-2:934137132601:inference-profile/us.anthropic.claude-opus-4-5-20251101-v1:0"
        stage2_model_id = "arn:aws:bedrock:us-west-2:934137132601:inference-profile/us.anthropic.claude-sonnet-4-5-20250929-v1:0"
        stage3_model_id = "arn:aws:bedrock:us-west-2:934137132601:inference-profile/us.anthropic.claude-sonnet-4-5-20250929-v1:0"
        model_name = "Hybrid (Opus Stage1 + Sonnet Stage2-3)"
    elif model_type.lower() == "opus":
        model_id = "arn:aws:bedrock:us-west-2:934137132601:inference-profile/us.anthropic.claude-opus-4-5-20251101-v1:0"
        stage1_model_id = stage2_model_id = stage3_model_id = model_id
        model_name = "Opus 4.5"
    else:  # sonnet
        model_id = "arn:aws:bedrock:us-west-2:934137132601:inference-profile/us.anthropic.claude-sonnet-4-5-20250929-v1:0"
        stage1_model_id = stage2_model_id = stage3_model_id = model_id
        model_name = "Sonnet 4.5"
    
    pdf_path = f"pdf_images/{pdf_name}"
    print(f"\n{'='*80}")
    print(f"PROCESSING: {pdf_name}")
    print(f"MODE: {model_name}")
    print(f"{'='*80}\n")
    print(f"{'='*80}\n")
    
    # Extract images from PDF
    print(f"[INFO] Extracting images from PDF...")
    doc = fitz.open(pdf_path)
    extracted_images = []
    zoom = 300 / 72
    mat = fitz.Matrix(zoom, zoom)
    
    for page_num in range(len(doc)):
        page = doc.load_page(page_num)
        pix = page.get_pixmap(matrix=mat)
        image_path = f"extracted_images/page_{page_num+1}_workflow.png"
        pix.save(image_path)
        extracted_images.append(image_path)
    
    doc.close()
    print(f"[INFO] Extracted {len(extracted_images)} pages\n")
    
    # Initialize token counter
    counter = TokenCounter(model_name)
    
    # Process each page
    for idx, image_path in enumerate(extracted_images):
        print(f"\n{'='*80}")
        print(f"PAGE {idx + 1} / {len(extracted_images)}")
        print(f"{'='*80}\n")
        
        # Enhance and encode image
        enhanced_image = enhance_workflow_image(image_path)
        file_type, image_base64 = image_base64_encoder(enhanced_image)
        print(f"[INFO] Image encoded: {file_type}")
        
        # STAGE 1: Arrow Extraction
        print(f"\n[STAGE 1] Extracting arrows...")
        input_tokens_s1, output_tokens_s1, stage1_output = count_tokens_stage1(file_type, image_base64, stage1_model_id)
        if stage1_output:
            counter.add_tokens("Stage 1: Arrow Extraction", input_tokens_s1, output_tokens_s1)
        else:
            print(f"  ✗ Stage 1 failed")
            continue
        
        # STAGE 2: Mermaid Generation
        print(f"\n[STAGE 2] Generating Mermaid code...")
        input_tokens_s2, output_tokens_s2, mermaid_code = count_tokens_stage2(file_type, image_base64, stage1_output, stage2_model_id)
        if mermaid_code:
            counter.add_tokens("Stage 2: Mermaid Generation", input_tokens_s2, output_tokens_s2)
            print(f"  Generated mermaid ({len(mermaid_code)} chars)")
        else:
            print(f"  ✗ Stage 2 failed")
            continue
        
        # STAGE 3: Name & Description (using Stage 1 output - cost-effective)
        print(f"\n[STAGE 3] Extracting workflow name & description from Stage 1...")
        input_tokens_s3, output_tokens_s3, name_data = count_tokens_stage3(stage1_output, stage3_model_id)
        counter.add_tokens("Stage 3: Name & Description (from Stage 1)", input_tokens_s3, output_tokens_s3)
        print(f"  Name: {name_data.get('workflow_name', 'Unknown')}")
        print(f"  Desc: {name_data.get('workflow_description', '')[:50]}...")
    
    return counter

if __name__ == "__main__":
    pdf_name = "travel_request.pdf"
    
    # Process with all three scenarios
    print("\n" + "="*80)
    print("TOKEN COUNTING FOR: " + pdf_name)
    print("="*80)
    
    # Scenario 1: Sonnet 4.5 (all stages)
    counter_sonnet = process_pdf_with_token_counting(pdf_name, model_type="sonnet")
    counter_sonnet.print_summary()
    
    # Scenario 2: Opus 4.5 (all stages)
    counter_opus = process_pdf_with_token_counting(pdf_name, model_type="opus")
    counter_opus.print_summary()
    
    # Scenario 3: Hybrid (Opus Stage1 + Sonnet Stage2-3)
    counter_hybrid = process_pdf_with_token_counting(pdf_name, model_type="hybrid")
    counter_hybrid.print_summary()
    
    # Comparison
    print("\n" + "="*80)
    print("COST COMPARISON - ALL SCENARIOS")
    print("="*80 + "\n")
    
    input_cost_s, output_cost_s, tokens_input_s, tokens_output_s = counter_sonnet.calculate_cost()
    input_cost_o, output_cost_o, tokens_input_o, tokens_output_o = counter_opus.calculate_cost()
    input_cost_h, output_cost_h, tokens_input_h, tokens_output_h = counter_hybrid.calculate_cost()
    
    total_cost_s = input_cost_s + output_cost_s
    total_cost_o = input_cost_o + output_cost_o
    total_cost_h = input_cost_h + output_cost_h
    
    print(f"Scenario 1: Sonnet 4.5 (all stages):           ${total_cost_s:.4f} ({tokens_input_s + tokens_output_s} tokens)")
    print(f"Scenario 2: Opus 4.5 (all stages):             ${total_cost_o:.4f} ({tokens_input_o + tokens_output_o} tokens)")
    print(f"Scenario 3: Hybrid (Opus S1 + Sonnet S2-3):    ${total_cost_h:.4f} ({tokens_input_h + tokens_output_h} tokens)")
    print(f"\n{'='*80}")
    # print(f"Savings (Hybrid vs Opus):                       ${total_cost_o - total_cost_h:.4f}")
    # print(f"Cost Increase (Hybrid vs Sonnet):              ${total_cost_h - total_cost_s:.4f}")
    # print(f"Quality Improvement (Hybrid: uses Opus for best understanding in Stage 1)")
    # print(f"{'='*80}\n")
