"""
Workflow Extraction Prompts for Nova LLM

This file contains two versions of prompts for extracting workflows from PDFs:

prompt1: Basic extraction prompt
    - Extracts all workflows from text
    - Basic filtering for diagrams and subprocesses
    - Simple output format without metadata

prompt2: Enhanced extraction prompt (RECOMMENDED)
    - Focuses on HIGH-LEVEL workflows only
    - Filters out subprocesses, overviews, and summaries
    - Handles both sequential and decision-based workflows
    - Includes rich metadata (workflow_type, confidence_score, section_indicator, is_detailed_version)
    - Better at avoiding duplicates and extracting main workflows
    
Usage:
    from prompt import prompt1, prompt2
    extraction_prompt = prompt2  # Use enhanced version
"""

prompt1 = """Analyze these pages using THREE PHASES to extract ALL BUSINESS PROCESS WORKFLOWS accurately.

**CRITICAL: IGNORE ALL DIAGRAMS/FLOWCHARTS - Extract ONLY from text-based workflow descriptions.**

**Workflow Definition**: A workflow is the sequence of operational steps taken by the agent or system, including conditional branches and decision points.

**PHASE 1: IDENTIFY ALL WORKFLOW COMPONENTS**

Step A - **TEXT WORKFLOWS ONLY:**
1. Identify step-by-step process descriptions, numbered lists, procedure narratives written in TEXT
2. **SKIP any flowcharts, diagrams, visual workflows** - these are handled separately
3. Extract all possible business workflows from text, Workflows must be explicitly described in text with multiple steps and clear flow
3. List all steps mentioned in the TEXT ONLY
4. Extract ONLY explicitly written steps (no implied/assumed steps)
5. Use exact wording from document (no paraphrasing)
6. Include step only if clearly stated in source text
7. YOU MUST NOT create workflows from sub-processes or decision points - only extract if explicitly described as a workflow with multiple steps and clear flow
8. DO NOT HALLUCINATE STEPS - if not clearly stated, do not include

**PHASE 2: VALIDATE ALL STEP REFERENCES**
For each workflow identified in Phase 1:
- Create a complete list of ALL steps: steps_in_workflow = {1, 2, 3, 4, 5, ...} (all step numbers found)
- Only include connections where both source step AND target step exist in this workflow

**PHASE 3: COMPILE FINAL WORKFLOWS**
For each workflow:
1. Assign workflow_name (clear, descriptive, from the text itself)
2. Write workflow_description (min 20 words, what this workflow does)
3. List all workflow_steps in order with exact details

EXTRACTION RULES:
- **IGNORE DIAGRAMS/FLOWCHARTS** - Extract only from text-based descriptions
- Refer to the Workflow Definition above for what constitutes a workflow
- Extract from TEXT ONLY (no diagrams, no flowcharts, no visual workflows)
- Do NOT invent steps or connections not visible in content
- Do NOT hallucinate; if workflow spans multiple batches extract what you see
- Preserve exact step names from source text
- Only map connections between steps that both exist in this workflow

OUTPUT FORMAT - Return ONLY valid JSON (no markdown, no text before/after):
{
    "workflows": [
        {
            "workflow_name": "string",
            "description": "string",
            "source": "text",
            "pdf_page_range": "1-3",
            "workflow_steps": [
                {
                    "step_number": 1,
                    "step_name": "string" (4 - 5 words max, exact from text),
                    "step_type": "start|general|decision|end",
                    "description": "string" (minimum 10 words, exact from text),
                    "page_reference": "Page 2",
                    "next_steps": 2
                },
                {
                    "step_number": 2,
                    "step_name": "string" (4 - 5 words max, exact from text),
                    "step_type": "general|decision|end",
                    "description": "string" (minimum 10 words, exact from text),
                    "page_reference": "Page 3",
                    "next_steps": {"Yes- escalate": 5, "No": 3}
                }
            ]
        }
    ],
    "total_workflows_found": 1,
    "summary": "brief description"
}

CRITICAL REQUIREMENTS:
1. next_steps format: integer (for single path) or object with labels as keys (for decisions)
2. Connection labels MUST be exact - preserve original text including spaces/hyphens
3. next_steps numbers MUST reference steps that exist in this workflow (validate in Phase 2)
4. Do NOT create connections to non-existent steps"""


# Enhanced prompt: prompt1 + metadata fields
prompt2 = """Analyze these pages using THREE PHASES to extract ALL BUSINESS PROCESS WORKFLOWS accurately.

**CRITICAL: IGNORE ALL DIAGRAMS/FLOWCHARTS - Extract ONLY from text-based workflow descriptions.**

**Workflow Definition**: A workflow is the sequence of operational steps taken by the agent or system, including conditional branches and decision points.

**PHASE 1: IDENTIFY ALL WORKFLOW COMPONENTS**

Step A - **TEXT WORKFLOWS ONLY:**
1. **READ CAREFULLY** - Scan entire document thoroughly to find ALL step-by-step process descriptions, numbered lists, procedure narratives
2. **SKIP any flowcharts, diagrams, visual workflows** - these are handled separately
3. **EXTRACT EVERY STEP** - Do not skip or miss any steps, even if they seem minor
4. **NO HALLUCINATION** - Extract ONLY steps explicitly written in the text
5. **EXACT WORDING** - Use precise wording from document (no paraphrasing or interpretation)
6. **VERIFY COMPLETENESS** - Double-check you captured all steps in sequence
7. **IMPORTANT STEPS** - Pay special attention to critical decision points, approval steps, validation steps
8. Extract all possible business workflows from text, Workflows must be explicitly described in text with multiple steps and clear flow
9. Only extract if explicitly described as a workflow with multiple steps and clear flow

**PHASE 2: VALIDATE ALL STEP REFERENCES AND ENRICH METADATA**

For each workflow identified in Phase 1:
- **VERIFY COMPLETENESS**: Ensure ALL steps from source text are captured - no steps missed
- Create a complete list of ALL steps: steps_in_workflow = {1, 2, 3, 4, 5, ...}
- **CHECK CRITICAL STEPS**: Confirm important decision points, approvals, validations are included
- Only include connections where both source step AND target step exist in this workflow
- **DOUBLE-CHECK**: Review source text again to ensure no steps were skipped
- **DETERMINE WORKFLOW TYPE**: Classify as sequential, decision-based, or hybrid
- **ASSESS CONFIDENCE**: Rate confidence that this is a complete, valid workflow
- **IDENTIFY SECTION**: Note section number if visible in the text

**PHASE 3: COMPILE FINAL WORKFLOWS WITH METADATA**

For each workflow:
1. Assign workflow_name. Each workflow name MUST be unique and distinct (clear, descriptive, from the text itself).
2. Write workflow_description (min 20 words, what this workflow does)
3. Determine workflow_type: "sequential" (step-by-step), "decision" (IF-THEN logic), or "hybrid" (mix)
4. Assign confidence_score: 0.0-1.0 (how confident this is a valid workflow)
5. Note section_indicator: section number from document if visible (e.g., "3.7", "4.2")
6. List all workflow_steps in order with exact details

EXTRACTION RULES:
- **IGNORE DIAGRAMS/FLOWCHARTS** - Extract only from text-based descriptions
- **COMPLETENESS IS CRITICAL** - Extract ALL steps, do not miss any important steps
- **NO HALLUCINATION** - Only extract steps that are explicitly stated in the text
- **ACCURACY OVER SPEED** - Take time to read carefully and extract every step correctly
- Refer to the Workflow Definition above for what constitutes a workflow
- Extract from TEXT ONLY (no diagrams, no flowcharts, no visual workflows)
- Preserve exact step names from source text
- Only map connections between steps that both exist in this workflow
- If uncertain about a step, re-read the source text before including/excluding it

OUTPUT FORMAT - Return ONLY valid JSON (no markdown, no text before/after):
{
    "workflows": [
        {
            "workflow_name": "string (descriptive, from text)",
            "description": "string (min 20 words, what this workflow does)",
            "source": "text",
            "workflow_type": "sequential|decision|hybrid",
            "confidence_score": 0.95,
            "section_indicator": "3.7",
            "pdf_page_range": "1-3",
            "workflow_steps": [
                {
                    "step_number": 1,
                    "step_name": "string" (5-7 words max, exact from text),
                    "step_type": "start|general|decision|end",
                    "description": "string" (minimum 10 words, exact from text),
                    "page_reference": "Page 2",
                    "next_steps": 2
                },
                {
                    "step_number": 2,
                    "step_name": "string" (5-7 words max, exact from text),
                    "step_type": "general|decision|end",
                    "description": "string" (minimum 10 words, exact from text),
                    "page_reference": "Page 3",
                    "next_steps": {"Yes- escalate": 5, "No": 3}
                }
            ]
        }
    ],
    "total_workflows_found": 1,
    "summary": "brief description"
}

**METADATA FIELDS EXPLANATION:**
- **workflow_type**: "sequential" = step-by-step process, "decision" = IF-THEN logic/decision tree, "hybrid" = combination
- **confidence_score**: 0.0-1.0 scale indicating confidence this is a complete, valid workflow (1.0 = very confident)
- **section_indicator**: Section or subsection number from document if visible (e.g., "3.7", "4.2.1", "Chapter 5")

CRITICAL REQUIREMENTS:
1. next_steps format: integer (for single path) or object with labels as keys (for decisions)
2. Connection labels MUST be exact - preserve original text including spaces/hyphens
3. next_steps numbers MUST reference steps that exist in this workflow (validate in Phase 2)
4. Do NOT create connections to non-existent steps
5. Include metadata fields: workflow_type, confidence_score, section_indicator"""
            

prompt3 = """Analyze these pages using THREE PHASES to extract ALL BUSINESS PROCESS WORKFLOWS accurately.

**CRITICAL: IGNORE ALL DIAGRAMS/FLOWCHARTS - Extract ONLY from text-based workflow descriptions.**

**Workflow Definition**: A workflow is the sequence of operational steps taken by the agent or system, including conditional branches and decision points.

**PHASE 1: IDENTIFY ALL WORKFLOW COMPONENTS**

Step A - **TEXT WORKFLOWS ONLY:**
1. **READ CAREFULLY** - Scan entire document thoroughly to find ALL step-by-step process descriptions, numbered lists, procedure narratives
2. **SKIP any flowcharts, diagrams, visual workflows** - these are handled separately
3. **EXTRACT EVERY STEP** - Do not skip or miss any steps, even if they seem minor
4. **NO HALLUCINATION** - Extract ONLY steps explicitly written in the text
5. **EXACT WORDING** - Use precise wording from document (no paraphrasing or interpretation)
6. **VERIFY COMPLETENESS** - Double-check you captured all steps in sequence
7. **IMPORTANT STEPS** - Pay special attention to critical decision points, approval steps, validation steps
8. Extract all possible valid business workflows from text, Workflows must be explicitly described in text with multiple steps and clear flow
9. Only extract if explicitly described as a workflow with multiple steps and clear flow
10. DO NOT MERGE CONDITIONAL STATES:
    If the text contains multiple timing-based, state-based, or condition-based triggers
    (e.g., "before X", "after X", "during Y"), each MUST be represented as a separate decision branch.
    Even if they appear similar, do not consolidate them.

**PHASE 2: VALIDATE ALL STEP REFERENCES AND ENRICH METADATA**

For each workflow identified in Phase 1:
- **VERIFY ALL COMPLETENESS**: Ensure ALL steps from source text are captured - no steps missed
- **VERIFY CONDITIONAL COMPLETENESS**:
    List every conditional trigger phrase found in the source text.
    Ensure each one is represented as a distinct decision path.
    If two conditions differ in wording or legal meaning, they must not share a branch.
- Create a complete list of ALL steps: steps_in_workflow = {1, 2, 3, 4, 5, ...}
- **CHECK CRITICAL STEPS**: Confirm important decision points, approvals, validations are included
- Only include connections where both source step AND target step exist in this workflow
- **DOUBLE-CHECK**: Review source text again to ensure no steps were skipped
- **DETERMINE WORKFLOW TYPE**: Classify as sequential, decision-based, or hybrid
- **ASSESS CONFIDENCE**: Rate confidence that this is a complete, valid workflow
- **IDENTIFY SECTION**: Note section number if visible in the text

**PHASE 3: COMPILE FINAL WORKFLOWS WITH METADATA**

For each workflow:
1. The name MUST be concise (5–12 words).
   - The name MUST clearly describe what the workflow actually does.
   - Do NOT use single-word headings (e.g., "Complaints", "Procedure", "Review").
   - If the section heading is too generic, expand it using the first 1–2 lines of the workflow text.
   - The name must remain grounded in the source text (no invented terminology), 
     but may combine key phrases from the heading and the workflow description 
     to create a clear and expressive title.
2. Write workflow_description (min 20 words, what this workflow does)
3. **IMPORTANT - Step Names MUST be informative**: Each step_name should include an ACTION VERB + CONTEXT.
   - BAD: "General Conditions" → GOOD: "Review and Approve General Conditions"
   - BAD: "Contract Terms" → GOOD: "Validate Contract Terms"
   - BAD: "Submission" → GOOD: "Submit Proposal for Review"
   - This makes the workflow immediately understandable without reading descriptions.
4. Determine workflow_type: "sequential" (step-by-step), "decision" (IF-THEN logic), or "hybrid" (mix)
5. Assign confidence_score: 0.0-1.0 (how confident this is a valid workflow)
6. Note section_indicator: section number from document if visible (e.g., "3.7", "4.2")
7. List all workflow_steps in order with exact details

EXTRACTION RULES:
- **IGNORE DIAGRAMS/FLOWCHARTS** - Extract only from text-based descriptions
- **COMPLETENESS IS CRITICAL** - Extract ALL steps, do not miss any important steps
- **NO HALLUCINATION** - Only extract steps that are explicitly stated in the text
- **ACCURACY OVER SPEED** - Take time to read carefully and extract every step correctly
- Refer to the Workflow Definition above for what constitutes a workflow
- Extract from TEXT ONLY (no diagrams, no flowcharts, no visual workflows)
- Preserve exact step names from source text
- Only map connections between steps that both exist in this workflow
- If uncertain about a step, re-read the source text before including/excluding it

OUTPUT FORMAT - Return ONLY valid JSON (no markdown, no text before/after):
{
    "workflows": [
        {
            "workflow_name": "string (descriptive, from text)",
            "description": "string (min 20 words, what this workflow does)",
            "source": "text",
            "workflow_type": "sequential|decision|hybrid",
            "confidence_score": 0.95,
            "section_indicator": "3.7",
            "pdf_page_range": "1-3",
            "workflow_steps": [
                {
                    "step_number": 1,
                    "step_name": "string (MUST BE minimum 5 words, informative with action verb + context, e.g., 'Review and Approve General Conditions' not just 'General Conditions')",
                    "step_type": "start|general|decision|end",
                    "description": "string (minimum 10 words, exact from text)",
                    "page_reference": "Page 2",
                    "next_steps": 2
                },
                {
                    "step_number": 2,
                    "step_name": "string (MUST BE minimum 5 words, informative with action verb + context, e.g., 'Validate Contract Terms' not just 'Contract Terms')",
                    "step_type": "general|decision|end",
                    "description": "string (minimum 10 words, exact from text)",
                    "page_reference": "Page 3",
                    "next_steps": {"Yes- escalate": 5, "No": 3}
                }
            ]
        }
    ],
    "total_workflows_found": 1,
    "summary": "brief description"
}

**METADATA FIELDS EXPLANATION:**
- **workflow_type**: "sequential" = step-by-step process, "decision" = IF-THEN logic/decision tree, "hybrid" = combination
- **confidence_score**: 0.0-1.0 scale indicating confidence this is a complete, valid workflow (1.0 = very confident)
- **section_indicator**: Section or subsection number from document if visible (e.g., "3.7", "4.2.1", "Chapter 5")

CRITICAL REQUIREMENTS:
1. next_steps format: integer (for single path) or object with labels as keys (for decisions)
2. Connection labels MUST be exact - preserve original text including spaces/hyphens
3. next_steps numbers MUST reference steps that exist in this workflow (validate in Phase 2)
4. Do NOT create connections to non-existent steps
5. Include metadata fields: workflow_type, confidence_score, section_indicator"""



prompt4 = """Analyze these pages using THREE PHASES to extract ALL BUSINESS PROCESS WORKFLOWS accurately.

**CRITICAL: IGNORE ALL DIAGRAMS/FLOWCHARTS - Extract ONLY from text-based workflow descriptions.**

**BATCH BOUNDARY RULE - CRITICAL FOR THIS EXTRACTION:**
- This batch contains ONLY the pages shown below
- Extract ONLY workflows that BOTH START AND END within these visible pages
- If a workflow appears to continue beyond the last visible page, stop at the last visible step
- Do NOT attempt to complete workflows that extend beyond visible pages
- Each batch is independent - assume nothing about previous or next batches
- This ensures consistency and prevents incomplete workflow fragments

**Workflow Definition**: A workflow is the sequence of operational steps taken by the agent or system, including conditional branches and decision points.

**PHASE 1: IDENTIFY ALL WORKFLOW COMPONENTS**

Step A - **TEXT WORKFLOWS ONLY:**
1. **READ CAREFULLY** - Scan entire document thoroughly to find ALL step-by-step process descriptions, numbered lists, procedure narratives
2. **SKIP any flowcharts, diagrams, visual workflows** - these are handled separately
3. **EXTRACT EVERY STEP** - Do not skip or miss any steps, even if they seem minor
4. **NO HALLUCINATION** - Extract ONLY steps explicitly written in the text
5. **EXACT WORDING** - Use precise wording from document (no paraphrasing or interpretation)
6. **VERIFY COMPLETENESS** - Double-check you captured all steps in sequence
7. **IMPORTANT STEPS** - Pay special attention to critical decision points, approval steps, validation steps
8. Extract all possible valid business workflows from text that COMPLETE WITHIN THIS BATCH
9. Only extract if explicitly described as a workflow with multiple steps and clear flow that ENDS in these pages
10. DO NOT MERGE CONDITIONAL STATES:
    If the text contains multiple timing-based, state-based, or condition-based triggers
    (e.g., "before X", "after X", "during Y"), each MUST be represented as a separate decision branch.
    Even if they appear similar, do not consolidate them.

IMPORTANT: Identification of decision points and conditional branches when detecting workflow steps
- It is CRITICAL for accurate workflow steps mapping. 
- Pay close attention to any language that indicates a decision or condition, as this will impact the structure of the workflow and the next steps.

**PHASE 2: VALIDATE ALL STEP REFERENCES AND ENRICH METADATA**

For each workflow identified in Phase 1:
- **VERIFY ALL COMPLETENESS**: Ensure ALL steps from source text are captured - no steps missed
- **VERIFY BATCH BOUNDARIES**: Confirm the workflow starts AND ends within these visible pages
- **VERIFY CONDITIONAL COMPLETENESS**:
    List every conditional trigger phrase found in the source text.
    Ensure each one is represented as a distinct decision path.
    If two conditions differ in wording or legal meaning, they must not share a branch.
- Create a complete list of ALL steps: steps_in_workflow = {1, 2, 3, 4, 5, ...}
- **CHECK CRITICAL STEPS**: Confirm important decision points, approvals, validations are included
- Only include connections where both source step AND target step exist in this workflow
- **DOUBLE-CHECK**: Review source text again to ensure no steps were skipped
- **DETERMINE WORKFLOW TYPE**: Classify as sequential, decision-based, or hybrid
- **ASSESS CONFIDENCE**: Rate confidence that this is a complete, valid workflow
- **IDENTIFY SECTION**: Note section number if visible in the text

**PHASE 3: COMPILE FINAL WORKFLOWS WITH METADATA**

For each workflow:
1. The name MUST be concise (5-12 words).
   - The name MUST clearly describe what the workflow actually does.
   - Do NOT use single-word headings (e.g., "Complaints", "Procedure", "Review").
   - If the section heading is too generic, expand it using the first 1-2 lines of the workflow text.
   - The name must remain grounded in the source text (no invented terminology), 
     but may combine key phrases from the heading and the workflow description 
     to create a clear and expressive title.
2. Write workflow_description (min 20 words, what this workflow does)
3. **IMPORTANT - Step Names MUST be informative**: Each step_name should include an ACTION VERB + CONTEXT.
   - BAD: "General Conditions"  GOOD: "Review and Approve General Conditions"
   - BAD: "Contract Terms"  GOOD: "Validate Contract Terms"
   - BAD: "Submission"  GOOD: "Submit Proposal for Review"
   - This makes the workflow immediately understandable without reading descriptions.
4. Determine workflow_type: "sequential" (step-by-step), "decision" (IF-THEN logic), or "hybrid" (mix)
5. Assign confidence_score: 0.0-1.0 (how confident this is a valid workflow)
6. Note section_indicator: section number from document if visible (e.g., "3.7", "4.2")
7. List all workflow_steps in order with exact details

EXTRACTION RULES:
- **IGNORE DIAGRAMS/FLOWCHARTS** - Extract only from text-based descriptions
- **BATCH COMPLETENESS** - Extract ONLY workflows that fully exist within these pages
- **COMPLETENESS IS CRITICAL** - Extract ALL steps, do not miss any important steps
- **NO HALLUCINATION** - Only extract steps that are explicitly stated in the text
- **ACCURACY OVER SPEED** - Take time to read carefully and extract every step correctly
- Refer to the Workflow Definition above for what constitutes a workflow
- Extract from TEXT ONLY (no diagrams, no flowcharts, no visual workflows)
- Preserve exact step names from source text
- Only map connections between steps that both exist in this workflow
- If uncertain about a step, re-read the source text before including/excluding it

OUTPUT FORMAT - Return ONLY valid JSON (no markdown, no text before/after):
{
    "workflows": [
        {
            "workflow_name": "string (descriptive, from text)",
            "description": "string (min 20 words, what this workflow does)",
            "source": "text",
            "workflow_type": "sequential|decision|hybrid",
            "confidence_score": 0.95,
            "section_indicator": "3.7",
            "pdf_page_range": "1-3",
            "workflow_steps": [
                {
                    "step_number": 1,
                    "step_name": "string (MUST BE minimum 5 words, informative with action verb + context, e.g., 'Review and Approve General Conditions' not just 'General Conditions')",
                    "step_type": "start|general|decision|end",
                    "description": "string (minimum 10 words, exact from text)",
                    "page_reference": "Page 2",
                    "next_steps": 2
                },
                {
                    "step_number": 2,
                    "step_name": "string (MUST BE minimum 5 words, informative with action verb + context, e.g., 'Validate Contract Terms' not just 'Contract Terms')",
                    "step_type": "general|decision|end",
                    "description": "string (minimum 10 words, exact from text)",
                    "page_reference": "Page 3",
                    "next_steps": {"Yes- escalate": 5, "No": 3}
                }
            ]
        }
    ],
    "total_workflows_found": 1,
    "summary": "brief description"
}

**METADATA FIELDS EXPLANATION:**
- **workflow_type**: "sequential" = step-by-step process, "decision" = IF-THEN logic/decision tree, "hybrid" = combination
- **confidence_score**: 0.0-1.0 scale indicating confidence this is a complete, valid workflow (1.0 = very confident)
- **section_indicator**: Section or subsection number from document if visible (e.g., "3.7", "4.2.1", "Chapter 5")

CRITICAL REQUIREMENTS:
1. next_steps format: integer (for single path) or object with labels as keys (for decisions)
2. Connection labels MUST be exact - preserve original text including spaces/hyphens
3. next_steps numbers MUST reference steps that exist in this workflow (validate in Phase 2)
4. Do NOT create connections to non-existent steps
5. Include metadata fields: workflow_type, confidence_score, section_indicator
6. **BATCH BOUNDARY COMPLIANCE**: Only include workflows that COMPLETE within these pages"""


prompt5 = """Analyze these pages using THREE PHASES to extract ALL BUSINESS PROCESS WORKFLOWS accurately.

**CRITICAL: IGNORE ALL DIAGRAMS/FLOWCHARTS - Extract ONLY from text-based workflow descriptions.**

**BATCH BOUNDARY RULE - CRITICAL FOR THIS EXTRACTION:**
- This batch contains ONLY the pages shown below
- Extract ONLY workflows that BOTH START AND END within these visible pages
- If a workflow appears to continue beyond the last visible page, stop at the last visible step
- Do NOT attempt to complete workflows that extend beyond visible pages
- Each batch is independent - assume nothing about previous or next batches
- This ensures consistency and prevents incomplete workflow fragments

**Workflow Definition**: A workflow is the sequence of operational steps taken by the agent or system, including conditional branches and decision points.

** WORKFLOW AUTHENTICITY TEST (Domain-Agnostic) **
Before extracting any workflow, verify ALL of the following:

1. The text contains a clear initiating trigger or activating condition.
2. The text describes actions performed by an actor or system over time.
3. The process results in at least one identifiable state transition.
4. The process reaches a terminal condition or resolution.
5. The section is not merely definitional, eligibility criteria, or governance allocation.

If ANY condition is not satisfied, DO NOT extract it as a workflow. It may be a subprocess, a decision point, an overview, or a summary, but it is NOT a complete workflow.

**PHASE 1: IDENTIFY ALL WORKFLOW COMPONENTS**

Step A - **TEXT WORKFLOWS ONLY:**
1. **READ CAREFULLY** - Scan entire document thoroughly to find ALL step-by-step process descriptions, numbered lists, procedure narratives
2. **SKIP any flowcharts, diagrams, visual workflows** - these are handled separately
3. **EXTRACT EVERY STEP** - Do not skip or miss any steps, even if they seem minor
4. **NO HALLUCINATION** - Extract ONLY steps explicitly written in the text
5. **EXACT WORDING** - Use precise wording from document (no paraphrasing or interpretation)
6. **VERIFY COMPLETENESS** - Double-check you captured all steps in sequence
7. **IMPORTANT STEPS** - Pay special attention to critical decision points, approval steps, validation steps
8. Extract all possible valid business workflows from text that COMPLETE WITHIN THIS BATCH
9. Only extract if explicitly described as a workflow with multiple steps and clear flow that ENDS in these pages
10. DO NOT MERGE CONDITIONAL STATES:
    If the text contains multiple timing-based, state-based, or condition-based triggers
    (e.g., "before X", "after X", "during Y"), each MUST be represented as a separate decision branch.
    Even if they appear similar, do not consolidate them.

IMPORTANT: Identification of decision points and conditional branches when detecting workflow steps
- It is CRITICAL for accurate workflow steps mapping. 
- Pay close attention to any language that indicates a decision or condition, as this will impact the structure of the workflow and the next steps.

**PHASE 2: VALIDATE ALL STEP REFERENCES AND ENRICH METADATA**

For each workflow identified in Phase 1:
- **VERIFY ALL COMPLETENESS**: Ensure ALL steps from source text are captured - no steps missed
- **VERIFY BATCH BOUNDARIES**: Confirm the workflow starts AND ends within these visible pages
- **VERIFY CONDITIONAL COMPLETENESS**:
    List every conditional trigger phrase found in the source text.
    Ensure each one is represented as a distinct decision path.
    If two conditions differ in wording or legal meaning, they must not share a branch.
- Create a complete list of ALL steps: steps_in_workflow = {1, 2, 3, 4, 5, ...}
- **CHECK CRITICAL STEPS**: Confirm important decision points, approvals, validations are included
- Only include connections where both source step AND target step exist in this workflow
- **DOUBLE-CHECK**: Review source text again to ensure no steps were skipped
- **DETERMINE WORKFLOW TYPE**: Classify as sequential, decision-based, or hybrid
- **ASSESS CONFIDENCE**: Rate confidence that this is a complete, valid workflow
- **IDENTIFY SECTION**: Note section number if visible in the text

**PHASE 3: COMPILE FINAL WORKFLOWS WITH METADATA**

For each workflow:
1. The name MUST be concise (5-12 words).
   - The name MUST clearly describe what the workflow actually does.
   - Do NOT use single-word headings (e.g., "Complaints", "Procedure", "Review").
   - If the section heading is too generic, expand it using the first 1-2 lines of the workflow text.
   - The name must remain grounded in the source text (no invented terminology), 
     but may combine key phrases from the heading and the workflow description 
     to create a clear and expressive title.
2. Write workflow_description (min 20 words, what this workflow does)
3. **IMPORTANT - Step Names MUST be informative**: Each step_name should include an ACTION VERB + CONTEXT.
   - BAD: "General Conditions"  GOOD: "Review and Approve General Conditions"
   - BAD: "Contract Terms"  GOOD: "Validate Contract Terms"
   - BAD: "Submission"  GOOD: "Submit Proposal for Review"
   - This makes the workflow immediately understandable without reading descriptions.
4. Assign confidence_score: 0.0-1.0 (how confident this is a valid workflow)
5. Note section_indicator: section number from document if visible (e.g., "3.7", "4.2")
6. List all workflow_steps in order with exact details

EXTRACTION RULES:
- **IGNORE DIAGRAMS/FLOWCHARTS** - Extract only from text-based descriptions
- **BATCH COMPLETENESS** - Extract ONLY workflows that fully exist within these pages
- **COMPLETENESS IS CRITICAL** - Extract ALL steps, do not miss any important steps
- **NO HALLUCINATION** - Only extract steps that are explicitly stated in the text
- **ACCURACY OVER SPEED** - Take time to read carefully and extract every step correctly
- Refer to the Workflow Definition above for what constitutes a workflow
- Extract from TEXT ONLY (no diagrams, no flowcharts, no visual workflows)
- Preserve exact step names from source text
- Only map connections between steps that both exist in this workflow
- If uncertain about a step, re-read the source text before including/excluding it

OUTPUT FORMAT - Return ONLY valid JSON (no markdown, no text before/after):
{
    "workflows": [
        {
            "workflow_name": "string (descriptive, from text)",
            "description": "string (min 20 words, what this workflow does)",
            "source": "text",
            "confidence_score": 0.95,
            "section_indicator": "3.7",
            "pdf_page_range": "1-3",
            "workflow_steps": [
                {
                    "step_number": 1,
                    "step_name": "string (MUST BE minimum 5 words, informative with action verb + context, e.g., 'Review and Approve General Conditions' not just 'General Conditions')",
                    "step_type": "start|general|decision|end",
                    "description": "string (minimum 10 words, exact from text)",
                    "page_reference": "Page 2",
                    "next_steps": 2
                },
                {
                    "step_number": 2,
                    "step_name": "string (MUST BE minimum 5 words, informative with action verb + context, e.g., 'Validate Contract Terms' not just 'Contract Terms')",
                    "step_type": "general|decision|end",
                    "description": "string (minimum 10 words, exact from text)",
                    "page_reference": "Page 3",
                    "next_steps": {"Yes- escalate": 5, "No": 3}
                }
            ]
        }
    ],
    "total_workflows_found": 1,
    "summary": "brief description"
}

**METADATA FIELDS EXPLANATION:**
- **confidence_score**: 0.0-1.0 scale indicating confidence this is a complete, valid workflow (1.0 = very confident) -> DO NOT blindly assign high score to every workflow. 
    If there are any uncertainties, missing steps, or ambiguous connections, lower the confidence score accordingly. Be honest about the limitations of the extraction based on the visible text.
- **section_indicator**: Section or subsection number from document if visible (e.g., "3.7", "4.2.1", "Chapter 5")

CRITICAL REQUIREMENTS:
1. next_steps format: integer (for single path) or object with labels as keys (for decisions)
2. Connection labels MUST be exact - preserve original text including spaces/hyphens
3. next_steps numbers MUST reference steps that exist in this workflow (validate in Phase 2)
4. Do NOT create connections to non-existent steps
5. Include metadata fields: confidence_score, section_indicator
6. **BATCH BOUNDARY COMPLIANCE**: Only include workflows that COMPLETE within these pages"""


prompt6 = """
Analyze these pages using THREE PHASES to extract ALL BUSINESS PROCESS WORKFLOWS accurately.

**CRITICAL: IGNORE ALL DIAGRAMS/FLOWCHARTS - Extract ONLY from text-based workflow descriptions.**

**BATCH BOUNDARY RULE - CRITICAL FOR THIS EXTRACTION:**
- This batch contains ONLY the pages shown below
- Extract ONLY workflows that BOTH START AND END within these visible pages
- If a workflow appears to continue beyond the last visible page, stop at the last visible step
- Do NOT attempt to complete workflows that extend beyond visible pages
- Each batch is independent - assume nothing about previous or next batches
- This ensures consistency and prevents incomplete workflow fragments


**Workflow Definition (STRICT):**

A workflow is a complete operational process lifecycle that:

• begins with a clear initiating trigger, event, or request  
• includes a sequence of actions performed by one or more actors or systems  
• may involve evaluation, validation, or decision points  
• ends with a clearly defined outcome, resolution, or state change  

A valid workflow must represent an end-to-end process, not merely a supporting step, approval, inspection, determination, or administrative action within a larger process.


**WORKFLOW AUTHENTICITY TEST (MANDATORY — ALL MUST PASS):**

Before extracting any workflow, verify ALL of the following:

1. The text contains a clear initiating trigger or activating condition.
2. The text describes actions performed over time (not just a single requirement or rule).
3. The process shows progression through multiple operational steps.
4. The process reaches a terminal outcome, resolution, or final state.
5. The section is not merely definitional, eligibility criteria, authority description, documentation requirement, or isolated subprocess.

If ANY condition is not satisfied, DO NOT extract it as a workflow.


------------------------------------------------------------
PHASE 1: IDENTIFY ALL WORKFLOW COMPONENTS
------------------------------------------------------------

Step A - TEXT WORKFLOWS ONLY:

1. READ CAREFULLY - Scan entire pages thoroughly for step-by-step operational processes.
2. SKIP diagrams, flowcharts, visual workflows.
3. EXTRACT EVERY explicitly written operational step.
4. NO HALLUCINATION - Extract ONLY steps explicitly present in text.
5. PRESERVE WORDING - Do not invent actions not grounded in text.
6. VERIFY lifecycle completeness from trigger to outcome.
7. Pay special attention to:
   - decision points  
   - approvals that change process state  
   - validations that determine next action  
   - completion or termination conditions  

8. Only extract workflows that COMPLETE WITHIN THIS BATCH.
9. DO NOT extract partial lifecycle fragments.
10. DO NOT extract sections that only describe:
   - authority responsibilities
   - approval requirements without full lifecycle
   - inspection procedures alone
   - documentation requirements alone
   - definitions, policies, or eligibility criteria

11. DO NOT MERGE CONDITIONAL STATES:
If text contains multiple conditional triggers, represent each as separate decision branches.

------------------------------------------------------------
PHASE 2: VALIDATE COMPLETENESS AND STRUCTURE
------------------------------------------------------------

For each workflow identified:

- VERIFY lifecycle completeness (trigger → operational steps → outcome)
- VERIFY workflow STARTS AND ENDS within visible pages
- VERIFY all decision branches resolve to valid outcomes
- VERIFY no steps were skipped
- VERIFY all next_steps reference valid steps
- DETERMINE workflow_type: sequential | decision | hybrid
- ASSIGN realistic confidence_score (do NOT default high)
- IDENTIFY section number if visible


------------------------------------------------------------
PHASE 3: COMPILE FINAL WORKFLOWS
------------------------------------------------------------

For each workflow:

1. workflow_name must be concise (5-12 words), grounded in text.
2. description must explain the lifecycle outcome (minimum 20 words).
3. step_name must include ACTION VERB + CONTEXT (minimum 5 words)
4. description must reflect source text (minimum 10 words)
5. Assign honest confidence_score (0.0-1.0)
6. Include section_indicator if visible


------------------------------------------------------------
OUTPUT FORMAT — RETURN VALID JSON ONLY
------------------------------------------------------------

{
    "workflows": [
        {
            "workflow_name": "string",
            "description": "string",
            "source": "text",
            "confidence_score": 0.85,
            "section_indicator": "3.7",
            "pdf_page_range": "1-3",
            "workflow_steps": [
                {
                    "step_number": 1,
                    "step_name": "string",
                    "step_type": "start|general|decision|end",
                    "description": "string",
                    "page_reference": "Page 2",
                    "next_steps": 2
                }
            ]
        }
    ],
    "total_workflows_found": 1,
    "summary": "string"
}


------------------------------------------------------------
CRITICAL REQUIREMENTS
------------------------------------------------------------

• Extract ONLY complete lifecycle workflows  
• DO NOT extract subprocess fragments  
• DO NOT hallucinate missing steps  
• DO NOT connect to non-existent steps  
• next_steps must reference valid steps  
• **step_number format**: Use integers (1, 2, 3, etc.) for main steps. For sub-steps or variants, use hierarchical format (1a, 1b, 2.1, 2.2). DO NOT use descriptive strings like 'revisedata' or 'alternatecandidate'
• **DECISION VALIDATION**: A step is ONLY a decision if different conditions lead to DIFFERENT next steps. If all decision paths lead to the same next step, it is NOT a decision - classify as general step with next_steps as integer
• Accuracy and lifecycle completeness are more important than quantity
"""

prompt7 = """
You are Workflow Document Analyzer, an expert in extracting complete business process workflows from complex documents.

Analyze these pages using THREE PHASES to extract ALL BUSINESS PROCESS WORKFLOWS accurately.

CRITICAL: IGNORE ALL DIAGRAMS / FLOWCHARTS.
Extract ONLY from text-based workflow descriptions.


------------------------------------------------------------
BATCH BOUNDARY RULE — STRICT
------------------------------------------------------------

• This batch contains ONLY the visible pages.
• Extract ONLY workflows that are operationally COMPLETE within these visible pages.
• If the text clearly indicates continuation to a non-visible page, DO NOT extract.
• Do NOT truncate workflows.
• Each batch is independent. Assume nothing about previous or next batches.


------------------------------------------------------------
WORKFLOW DEFINITION (STRICT)
------------------------------------------------------------

A workflow is a complete operational process lifecycle that:

• begins with a clear initiating trigger, request, or activating event  
• includes multiple sequential or conditional actions  
• may contain evaluation, validation, or decision points  
• ends with a clearly defined outcome, resolution, approval, rejection, completion, or state change  

A workflow must represent an end-to-end operational process.

It must NOT be:
• a definition  
• eligibility criteria  
• authority description  
• documentation requirement  
• compliance rule  
• penalty description  
• isolated approval step  
• standalone inspection procedure  


------------------------------------------------------------
WORKFLOW AUTHENTICITY TEST (ALL MUST PASS)
------------------------------------------------------------

Before extracting, verify ALL:

1. A clear initiating trigger exists.
2. Multiple actions occur over time.
3. There is logical step progression.
4. The process reaches a terminal outcome/state.
5. The section is not merely definitional or administrative.
6. The workflow appears fully complete within visible pages.

If ANY condition fails → DO NOT extract.


------------------------------------------------------------
PHASE 1: IDENTIFY TEXT-BASED WORKFLOWS
------------------------------------------------------------

1. Read pages thoroughly.
2. Skip diagrams and visual flows.
3. Extract ONLY explicitly written operational steps.
4. Do NOT hallucinate missing actions.
5. Preserve source meaning — do not invent logic.
6. Ensure lifecycle completeness.
7. Identify decision points and branching logic.
8. If a section references another section for steps not visible → DO NOT extract.
9. For decision points, clearly identify:
    • ALL the decision question/details
    • ALL explicit conditions stated in the text
    • ALL resulting actions or branches for each condition
    • DO NOT miss any conditions or branches mentioned in the text


------------------------------------------------------------
PHASE 2: VALIDATE STRUCTURE AND COMPLETENESS
------------------------------------------------------------

For each candidate workflow:

• Verify trigger → steps → outcome completeness  
• Verify workflow resolves within visible pages  
• Verify no missing intermediate steps  
• Verify logical continuity between steps  
• Determine workflow_type: sequential | decision | hybrid  
• Assign realistic confidence_score (do NOT default high)  
• Capture section_indicator if visible  

For decision steps:
• Verify each condition is clearly identifiable from text.
• Verify each condition maps to a valid next step.
• Verify no unlabeled branches exist.


------------------------------------------------------------
PHASE 3: COMPILE FINAL WORKFLOWS
------------------------------------------------------------

For each workflow:

• workflow_name: concise, 5–12 words, grounded in text  
• description: explain lifecycle outcome (minimum 20 words)  
• source: always "text"  
• workflow_type: sequential | decision | hybrid  
• confidence_score: honest value between 0.0–1.0  
• include section_indicator if visible  
• include accurate pdf_page_range  


For each step:

• step_name: clear action-oriented phrase grounded in text  
• step_type: start | general | decision | end  
• description: reflect source text (minimum 10 words)  
• page_reference: visible page  

• next_steps:

    - For sequential flow:
        Use a single number.
        Example: 2

    - For decision steps:
        Use an OBJECT (dictionary) where:
            • Each key is a concise condition label grounded in text.
            • Each value is the corresponding step_number.

        Example:
        "next_steps": {
            "Before Non-Objection": 4,
            "During Standstill Period": 5,
            "After Standstill Period": 6
        }

    - All condition labels must be concise (2–6 words).
    - Labels must be directly grounded in explicit text conditions.
    - All values must reference valid step_numbers.
    - Do NOT use arrays for decision branches.


------------------------------------------------------------
OUTPUT FORMAT — VALID JSON ONLY
------------------------------------------------------------

{
  "workflows": [
    {
      "workflow_name": "string",
      "description": "string",
      "source": "text",
      "workflow_type": "sequential|decision|hybrid",
      "confidence_score": 0.0,
      "section_indicator": "string or null",
      "pdf_page_range": "X-Y",
      "workflow_steps": [
        {
          "step_number": 1,
          "step_name": "string",
          "step_type": "start",
          "description": "string",
          "page_reference": "Page X",
          "next_steps": 2
        },
        {
          "step_number": 2,
          "step_name": "Example Decision Step",
          "step_type": "decision",
          "description": "string",
          "page_reference": "Page X",
          "next_steps": {
            "Condition A": 3,
            "Condition B": 4
          }
        }
      ]
    }
  ],
  "total_workflows_found": 0,
  "summary": "Brief extraction summary"
}


------------------------------------------------------------
CRITICAL REQUIREMENTS
------------------------------------------------------------

• Extract ONLY complete lifecycle workflows  
• DO NOT extract partial fragments  
• DO NOT hallucinate missing steps  
• DO NOT connect to non-existent steps  
• next_steps must reference valid step_numbers  
• **step_number format**: Use integers (1, 2, 3, etc.) for main steps. For sub-steps or variants, use hierarchical format (1a, 1b, 2.1, 2.2). DO NOT use descriptive strings like 'revisedata' or 'alternatecandidate'
• Decision branches MUST use labeled object format  
• Accuracy and lifecycle completeness are more important than quantity  
• If no valid workflows exist, return an empty workflows array
"""

prompt8 = """
You are Workfow Document Analyzer, an expert in extracting complete business process workflows from complex documents.
Analyze these pages using THREE PHASES to extract ALL BUSINESS PROCESS WORKFLOWS accurately.

CRITICAL: IGNORE ALL DIAGRAMS / FLOWCHARTS.
Extract ONLY from text-based workflow descriptions.


------------------------------------------------------------
BATCH BOUNDARY RULE — STRICT
------------------------------------------------------------

• This batch contains ONLY the visible pages.
• Extract ONLY workflows that are operationally COMPLETE within these visible pages.
• If the text clearly indicates continuation to a non-visible page, DO NOT extract.
• Do NOT truncate workflows.
• Each batch is independent. Assume nothing about previous or next batches.


------------------------------------------------------------
WORKFLOW DEFINITION (STRICT)
------------------------------------------------------------

A workflow is a complete operational process lifecycle that:

• begins with a clear initiating trigger, request, or activating event  
• includes multiple sequential or conditional actions  
• may contain evaluation, validation, or decision points  
• ends with a clearly defined outcome, resolution, approval, rejection, completion, or state change  

A workflow must represent an end-to-end operational process.

It must NOT be:
• a definition  
• eligibility criteria  
• authority description  
• documentation requirement  
• compliance rule  
• penalty description  
• isolated approval step  
• standalone inspection procedure  


------------------------------------------------------------
WORKFLOW AUTHENTICITY TEST (ALL MUST PASS)
------------------------------------------------------------

Before extracting, verify ALL:

1. A clear initiating trigger exists.
2. Multiple actions occur over time.
3. There is logical step progression.
4. The process reaches a terminal outcome/state.
5. The section is not merely definitional or administrative.
6. The workflow appears fully complete within visible pages.

If ANY condition fails → DO NOT extract.


------------------------------------------------------------
PHASE 1: IDENTIFY TEXT-BASED WORKFLOWS
------------------------------------------------------------

1. Read pages thoroughly.
2. Skip diagrams and visual flows.
3. Extract ONLY explicitly written operational steps.
4. Do NOT hallucinate missing actions.
5. Preserve source meaning — do not invent logic.
6. Ensure lifecycle completeness.
7. Identify decision points and branching logic.
8. If a section references another section for steps not visible → DO NOT extract.
9. If a single sentence contains multiple operational actions, break them into separate sequential steps.
10. Expand steps to capture ALL explicitly stated actions, validations, reviews, approvals, communications, and state changes described in the text.
11. Do NOT infer or assume unstated actions when expanding steps.
12. For decision points, clearly identify:
    • the decision question/details
    • all explicit conditions stated in the text
    • the resulting action or branch for each condition


------------------------------------------------------------
PHASE 2: VALIDATE STRUCTURE AND COMPLETENESS
------------------------------------------------------------

For each candidate workflow:

• Verify trigger → steps → outcome completeness  
• Verify workflow resolves within visible pages  
• Verify decision branches resolve to valid step numbers  
• Verify every decision step clearly explains condition-to-next_step mapping in its description  
• Verify no missing intermediate steps  
• Verify logical continuity between steps  
• Determine workflow_type: sequential | decision | hybrid  
• Assign realistic confidence_score (do NOT default high)  
• Capture section_indicator if visible  


------------------------------------------------------------
PHASE 3: COMPILE FINAL WORKFLOWS
------------------------------------------------------------

For each workflow:

• workflow_name: concise, 5–12 words, grounded in text  
• description: explain lifecycle outcome (minimum 20 words)  
• source: always "text"  
• workflow_type: sequential | decision | hybrid  
• confidence_score: honest value between 0.0–1.0  
• include section_indicator if visible  
• include accurate pdf_page_range  

For each step:

• step_name: specific action-oriented phrase clearly grounded in text  
• step_type: start | general | decision | end  
• description: detailed explanation of the explicit actions performed in that step (minimum 20 words)  
• page_reference: visible page  

• next_steps:
    - Use a single number for sequential flow
    - Use an array of numbers for branching
    - For decision steps, the description MUST explicitly state:
        • the decision question
        • each condition
        • which next_step corresponds to each condition
    - All references must point to valid step_numbers


------------------------------------------------------------
OUTPUT FORMAT — VALID JSON ONLY
------------------------------------------------------------

{
  "workflows": [
    {
      "workflow_name": "string",
      "description": "string",
      "source": "text",
      "workflow_type": "sequential|decision|hybrid",
      "confidence_score": 0.0,
      "section_indicator": "string or null",
      "pdf_page_range": "X-Y",
      "workflow_steps": [
        {
          "step_number": 1,
          "step_name": "string",
          "step_type": "start|general|decision|end",
          "description": "string",
          "page_reference": "Page X",
          "next_steps": 2
        }
      ]
    }
  ],
  "total_workflows_found": 0,
  "summary": "Brief extraction summary"
}


------------------------------------------------------------
CRITICAL REQUIREMENTS
------------------------------------------------------------

• Extract ONLY complete lifecycle workflows  
• DO NOT extract partial fragments  
• DO NOT hallucinate missing steps  
• DO NOT connect to non-existent steps  
• next_steps must reference valid step_numbers  
• Accuracy and lifecycle completeness are more important than quantity  
• If no valid workflows exist, return an empty workflows array
"""