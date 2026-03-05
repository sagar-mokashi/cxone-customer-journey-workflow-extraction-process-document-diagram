"""
Two-Stage Mermaid Code Extraction from Workflow Diagrams
Stage 1: Extract arrow descriptions in natural language
Stage 2: Convert descriptions to mermaid code
"""

from handle_process_doc_pdf_with_image import image_base64_encoder
import json
import boto3
import re

bedrock_client = boto3.client("bedrock-runtime", region_name="us-west-2")

def stage1_extract_arrows(file_type, image_base64):
    """
    Stage 1: Extract all nodes and arrows as natural language descriptions.
    This separates vision from code generation to reduce hallucination.
    """
    
    stage1_prompt = """You are analyzing a workflow diagram (including BPMN-style diagrams).
Your task is to describe what you see in structured natural language.

IMPORTANT: ONLY extract nodes that are part of the workflow (connected by arrows).
Ignore:
- Text annotations or comments that are not in shapes
- Legend boxes or reference information
- Decorative elements
- Standalone text not connected to the flow
- Document/record/reference artifacts or markers (e.g., document icons, folders, archives)



MANDATORY SHAPE IDENTIFICATION PROCEDURE (CRITICAL):
Step 1: Identify the OUTER boundary of each connected node.
        Ignore any inner symbols, icons, markers, or glyphs.
Step 2: Observe the geometry of the OUTER boundary only
        (corners, edges, orientation).
Step 3: Assign the node TYPE strictly based on the OUTER boundary geometry.
Inner symbols MUST NOT influence node TYPE.


TASK 1: LIST ALL WORKFLOW NODES

For each connected workflow node:
- First determine the OUTER boundary shape
- Then assign the node TYPE based ONLY on that outer boundary

Output exactly one line per node:
NODE_N: [TYPE] "exact text inside or associated with".

YOU MUST NOT create/add nodes that are not visibly present in the image.

Where TYPE is: RECTANGLE, DIAMOND, CIRCLE, OVAL, or PARALLELOGRAM

NODE TYPE DEFINITIONS (Visual Guide):
    SHAPE CLASSIFICATION PRIORITY (CRITICAL):
    - ALWAYS classify a node based on its OUTERMOST boundary shape.
    - IGNORE any shapes, icons, circles, plus signs, or crosses drawn INSIDE another shape.

    BPMN GATEWAY OVERRIDE (CRITICAL):
    - In BPMN diagrams, diamonds may contain inner symbols (circle, plus, X).
    - These inner symbols indicate gateway type (inclusive, parallel, exclusive).
    - FOR THIS TASK: ALL BPMN gateways MUST be classified as DIAMOND.
    - Inner BPMN symbols MUST be ignored for TYPE classification.

    1. RECTANGLE:
    Rectangular outer boundary (four right-angle corners).
    Represents a process/activity/task.

    2. DIAMOND:
    Diamond/rhombus-shaped outer boundary (four pointed corners).
    Represents a decision or gateway.
    NOTE:
    - Even if the diamond contains a circle, plus, X, or any other BPMN symbol,
        IF the OUTER boundary has four pointed corners,
        it MUST be classified as DIAMOND and NEVER as CIRCLE or OVAL.

    3. CIRCLE:
    Standalone circular OUTER boundary ONLY (no corners).
    Represents start/end/event nodes.
    BPMN gateway symbols inside diamonds are NOT circles.
    If a node has more than one outgoing arrow, it CANNOT be a CIRCLE.

    4. OVAL:
    Elongated elliptical outer boundary.
    Represents an alternative process or subprocess.

    5. PARALLELOGRAM:
    Slanted/tilted rectangular outer boundary.
    Represents input/output or data operations.

RULE:
Only list nodes that have at least one arrow connecting to or from them.

Example with BPMN styling:
NODE_1: CIRCLE "Start"
NODE_2: RECTANGLE "Review Travel Request"
NODE_3: DIAMOND "Approved?"
NODE_4: DIAMOND "Proceed with Travel Arrangements"
NODE_5: RECTANGLE "Provide Travel Advance"

POST-CHECK (MANDATORY):
- If any node classified as CIRCLE has two or more outgoing arrows,
  re-evaluate its OUTER boundary.
- If the boundary has corners, reclassify it as DIAMOND.

TASK 2: LIST ALL ARROWS

For each arrow/line connecting nodes, output one line:
ARROW_N: FROM [node text] TO [node text]
         DIRECTION: [up/down/left/right/diagonal-up/diagonal-down]
         LABEL: [text on arrow or NONE]


CRITICAL - BACKWARD ARROWS:
Workflows often contain retry, loop, or error-handling arrows that point backward
(upward or leftward). These are JUST AS IMPORTANT as forward arrows.

How to identify backward arrows:
1. Arrows pointing upward (bottom → top)
2. Arrows pointing leftward (right → left)
3. Curved arrows that loop back


SCAN THE IMAGE TWICE:
- First pass: Forward arrows (top-to-bottom, left-to-right)
- Second pass: Backward arrows (bottom-to-top, right-to-left)

Rules for arrows:
- Use the node’s exact visible text
- If no visible label, write: LABEL: NONE
- Do NOT infer labels
- Include ALL arrows, including curved or backward arrows

SWIMLANES - CRITICAL INSTRUCTION:
Swimlanes are visual groupings only.
IGNORE:
- Swimlane names
- Swimlane boundaries
- Swimlane dividers

ONLY extract actual workflow nodes and arrows.

FINAL VERIFICATION BEFORE OUTPUT:
□ Did I classify all nodes using OUTER boundary only?
□ Did I ignore BPMN inner gateway symbols?
□ Did I classify all BPMN gateways as DIAMOND?
□ Did I include all backward arrows?
□ Did every arrow include DIRECTION and LABEL?

Now analyze the image and output:
1. All NODE_N lines
2. Then all ARROW_N lines
"""

    body = {
        "anthropic_version": "bedrock-2023-05-31",
        "max_tokens": 20000,
        "temperature": 0,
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
    }
    
    try:
        # INFERENCE_PROFILE = f"arn:aws:bedrock:us-west-2:934137132601:inference-profile/us.anthropic.claude-opus-4-1-20250805-v1:0"
        INFERENCE_PROFILE = f"arn:aws:bedrock:us-west-2:934137132601:inference-profile/us.anthropic.claude-opus-4-5-20251101-v1:0"

        # INFERENCE_PROFILE = "arn:aws:bedrock:us-west-2:934137132601:inference-profile/us.anthropic.claude-haiku-4-5-20251001-v1:0"

        # INFERENCE_PROFILE = "arn:aws:bedrock:us-west-2:934137132601:inference-profile/us.anthropic.claude-sonnet-4-5-20250929-v1:0"
        
        response = bedrock_client.invoke_model(
            body=json.dumps(body),
            modelId=INFERENCE_PROFILE,
            accept="application/json",
            contentType="application/json"
        )
        
        response_body = json.loads(response['body'].read())
        description = response_body['content'][0]['text'].strip()
        
        return description
        
    except Exception as e:
        print(f"Stage 1 Error: {e}")
        return None


def stage2_generate_mermaid(stage1_output):
    """
    Stage 2: Convert natural language descriptions to mermaid code.
    No vision involved - pure text transformation.
    """
    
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

    body = {
        "anthropic_version": "bedrock-2023-05-31",
        "max_tokens": 10000,
        "temperature": 0,
        "messages": [
            {
                "role": "user",
                "content": stage2_prompt
            }
        ]
    }
    
    try:
        INFERENCE_PROFILE = "arn:aws:bedrock:us-west-2:934137132601:inference-profile/us.anthropic.claude-sonnet-4-5-20250929-v1:0"
        
        response = bedrock_client.invoke_model(
            body=json.dumps(body),
            modelId=INFERENCE_PROFILE,
            accept="application/json",
            contentType="application/json"
        )
        
        response_body = json.loads(response['body'].read())
        mermaid_code = response_body['content'][0]['text'].strip()
        
        # Clean up any markdown formatting
        if mermaid_code.startswith('```'):
            mermaid_code = mermaid_code.split('```')[1]
            if mermaid_code.startswith('mermaid'):
                mermaid_code = mermaid_code[7:]
        
        return mermaid_code.strip()
        
    except Exception as e:
        print(f"Stage 2 Error: {e}")
        return None


def is_valid_workflow_page(image_path):
    """
    Quick validation to check if page contains an actual workflow diagram.
    Uses heuristics to distinguish real workflows from static/instructional content:
    1. Edge density: Must have sufficient structure
    2. Horizontal/vertical line presence: Indicates arrows/connections
    3. Shape variety: Real workflows have multiple different node shapes
    4. Content density: Must have substantial visual content, not just text
    Returns True if likely a workflow, False if it's just static content/noise.
    """
    try:
        from PIL import Image, ImageFilter
        import numpy as np
        
        img = Image.open(image_path)
        img_array = np.array(img.convert('L'))  # Convert to grayscale for analysis
        
        # Check 1: Image should have variation (not just blank/uniform)
        unique_values = len(np.unique(img_array))
        if unique_values < 5:
            print(f" Very low uniqueness ({unique_values} values) - likely blank page")
            return False
        
        # Check 2: Edge detection for structure
        edges = img.filter(ImageFilter.FIND_EDGES)
        edge_array = np.array(edges)
        edge_density = np.sum(edge_array > 30) / edge_array.size
        
        if edge_density < 0.0005:
            print(f" Very low edge density ({edge_density:.5f}) - likely blank or decorative page")
            return False
        
        # NEW Check 3: Content coverage - workflow diagrams have substantial visual content
        # Blank or text-only pages have very low pixel coverage
        gray = np.array(img.convert('L'))
        dark_pixels = np.sum(gray < 200)  # Count pixels that are not white/near-white
        total_pixels = gray.size
        content_coverage = dark_pixels / total_pixels
        
        # Relaxed threshold: 2% coverage (workflow diagrams can be sparse with lots of whitespace)
        if content_coverage < 0.02:  # Less than 2% coverage = blank or minimal text
            print(f" Low content coverage ({content_coverage:.3f}) - likely blank or text-only page")
            return False
        
        # High text density = many dark pixels clustered together (paragraphs, bullet points)
        text_density = dark_pixels / total_pixels
        
        # Allow workflow diagrams with substantial surrounding text (loosened from 0.15)
        # Presentation slides typically have 15-40% text coverage
        # Workflow diagrams typically have 3-10% coverage (just shapes and labels)
        if text_density > 0.5:  # More than 50% dark pixels = likely presentation slide
            print(f" High text density ({text_density:.3f}) - likely presentation slide with lots of text")
            return False
        
        # Check 4: Structural complexity - real diagrams have varied edge patterns
        # Text pages have uniform horizontal lines (text rows)
        # Count transitions in edge image (structural variety)
        # NOTE: This check can be too strict for simple workflow diagrams, so threshold is very low
        edge_transitions = 0
        for row in range(1, edge_array.shape[0]):
            transitions = np.sum(np.abs(np.diff(edge_array[row, :].astype(int))) > 20)
            edge_transitions += transitions
        
        avg_transitions_per_row = edge_transitions / edge_array.shape[0] if edge_array.shape[0] > 0 else 0
    
        
        # Detect strong horizontal lines (direction of flow)
        horizontal_lines = 0
        for row in range(0, gray.shape[0], 10):  # Sample every 10 rows
            if np.any(gray[row, :] < 100):  # Dark pixels
                horizontal_lines += 1
        
        # Detect strong vertical lines (connections)
        vertical_lines = 0
        for col in range(0, gray.shape[1], 10):  # Sample every 10 columns
            if np.any(gray[:, col] < 100):  # Dark pixels
                vertical_lines += 1
        
        # A real workflow should have both horizontal AND vertical flow indicators
        # Static content usually lacks directional line patterns
        total_line_patterns = horizontal_lines + vertical_lines
        
        if total_line_patterns < 20:  # Too few directional patterns
            print(f" Low directional patterns ({total_line_patterns}) - likely static/reference content")
            return False
        
        # Check 6: Arrow detection - look for triangular arrowheads
        # Tables have lines but no arrows; workflows must have directional arrows
        arrow_count = 0
        try:
            import cv2
            gray_cv = cv2.cvtColor(np.array(img), cv2.COLOR_RGB2GRAY)
            _, binary = cv2.threshold(gray_cv, 200, 255, cv2.THRESH_BINARY_INV)
            contours, _ = cv2.findContours(binary, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
            
            # Count triangular shapes (arrowheads) - 3 or 4 vertices with pointed shape
            for cnt in contours:
                area = cv2.contourArea(cnt)
                if 10 < area < 500:  # Arrowheads are small
                    approx = cv2.approxPolyDP(cnt, 0.04 * cv2.arcLength(cnt, True), True)
                    if len(approx) == 3:  # Triangle
                        arrow_count += 1
        except:
            pass  # If arrow detection fails, fall back to other checks
        
        # Check 7: Table grid detection - DISABLED
        # NOTE: Swimlane workflow diagrams have many horizontal/vertical lines
        # that look like tables but are actually valid workflows
        # The morphological detection was rejecting valid swimlane diagrams
        # Let the LLM decide if it's a table or workflow instead
        # 
        # is_table = False
        # try:
        #     import cv2
        #     horizontal_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (40, 1))
        #     vertical_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (1, 40))
        #     detect_h = cv2.morphologyEx(binary, cv2.MORPH_OPEN, horizontal_kernel, iterations=2)
        #     detect_v = cv2.morphologyEx(binary, cv2.MORPH_OPEN, vertical_kernel, iterations=2)
        #     h_lines = cv2.countNonZero(detect_h)
        #     v_lines = cv2.countNonZero(detect_v)
        #     if h_lines > 500000 and v_lines > 500000:
        #         is_table = True
        # except:
        #     pass
        # if is_table and arrow_count < 2:
        #     print(f" Table without arrows detected - likely reference table")
        #     return False
        
        print(f"(coverage={content_coverage:.3f}, edge_density={edge_density:.5f}, complexity={avg_transitions_per_row:.1f}, patterns={total_line_patterns}, arrows={arrow_count})")
        return True
        
    except Exception as e:
        print(f" Validation check error: {e}")
        # On error, default to False (reject questionable pages)
        return False


def extract_mermaid_two_stage(image_path):
    """
    Main function: Extract mermaid code using two-stage approach.
    
    Args:
        image_path: Path to workflow diagram image
        
    Returns:
        tuple: (mermaid_code, stage1_description) or (None, None) on error
    """
    
    print("=" * 60)
    print("TWO-STAGE MERMAID EXTRACTION")
    print("=" * 60)
    
    # Encode image
    print(f"\n Loading image: {image_path}")
    file_type, image_base64 = image_base64_encoder(image_path)
    
    if not image_base64:
        print(" Failed to encode image")
        return None, None
    
    # Stage 1: Extract descriptions
    print("\n STAGE 1: Extracting arrow descriptions...")
    stage1_output = stage1_extract_arrows(file_type, image_base64)
    
    if not stage1_output:
        print("Stage 1 failed")
        return None, None
    
    print("\n Stage 1 Output:")
    print("-" * 60)
    print(stage1_output)
    print("-" * 60)
    
    # Stage 2: Generate mermaid code
    print("\n STAGE 2: Converting to mermaid code...")
    mermaid_code = stage2_generate_mermaid(stage1_output)
    
    if not mermaid_code:
        print("Stage 2 failed")
        return None, stage1_output
    
    print("\n Mermaid Code Generated:")
    
    return mermaid_code, stage1_output
