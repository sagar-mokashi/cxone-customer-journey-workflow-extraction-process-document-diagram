# Workflow Extraction Pipeline - Document & Diagram Extraction

## 1. Overview: What Are We Doing with Process Documents?

This pipeline extracts structured workflows from unstructured process documents using a **TWO-PHASE APPROACH**: extracting both text-based workflows and diagram-based workflows, then deduplicating and merging them into a unified JSON format for workflow automation systems.

**Key Objectives:**
- Extract operational workflows from text content (Phase 1: Text-based extraction using Nova 2)
- Extract workflow diagrams from PDF pages (Phase 2: Diagram extraction with 3-stage processing)
- Reduce hallucination by isolating relevant workflow sections before extraction
- Validate extracted workflows and deduplicate similar patterns
- Merge text and diagram workflows into standardized JSON format for workflow engines

**Document Type:**
- Input: Large process documents (PDF) with text content and/or workflow diagrams
- Output: Merged structured workflow JSON with steps, descriptions, and diagram-based flows

**Pipeline Stages:**
1. **Phase 1**: Text-level workflow extraction (Nova 2 model)
2. **Phase 2**: Diagram-level workflow extraction (3-stage diagram processing)
3. **Phase 3**: Deduplication and merging of results

---

## 2. End-to-End Process Architecture - 3 Phase Approach

### **PHASE 1: Text-Level Workflow Extraction**
Extracts workflows from PDF text content using Nova 2 model with overlapping batch processing.

**Processing Steps:**
1. **Validate Text Content**: Check if PDF has sufficient text for extraction (min 30% text pages)
2. **Generate Batch Ranges**: Create overlapping batches to maintain workflow continuity
3. **Extract with Nova 2**: Call AWS Bedrock Nova 2 model on each batch
4. **Merge Results**: Combine and deduplicate workflows from overlapping batches
5. **Calculate Costs**: Track token usage and costs for Phase 1 (Nova 2: $0.30 input, $2.50 output per 1M tokens)

**Key Functions:**
- `has_sufficient_text_content()`: Validates PDF text content density
- `generate_batch_ranges()`: Creates overlapping batch page ranges
- `extract_workflows_from_pdf()`: Main Phase 1 extraction orchestrator
- `extract_pdf_as_images()`: Converts PDF pages to images for vision processing
- `merge_duplicate_workflows()`: Merges workflows found in overlapping batches
- `calculate_cost()`: Computes Phase 1 costs

**Output:**
- Raw extracted workflows in JSON format
- Token count and cost estimates for Phase 1

---

### **PHASE 2: Diagram-Level Workflow Extraction (3-Stage Process)**
Scans PDF for workflow diagrams, validates them, and converts to Mermaid code and structured workflows.

**Processing Stages:**

**Stage 1 - Scan for Diagrams:**
- Iterate through all PDF pages
- Use `is_strict_workflow_page()` to identify workflow diagram pages
- Extract diagram images from identified pages
- Save to `workflow_images/` directory

**Stage 2 - Validate Diagrams:**
- Optionally validate extracted images using `validate_workflow_image_with_nova_lite()`
- Filter out invalid/irrelevant images
- Download any linked images from PDF

**Stage 3 - Convert to Mermaid:**
- Call `process_workflow_image()` for each valid image
- Extracts workflow structure using two-stage extraction:
  - **Stage 3a**: Extract arrows and connections in natural language
  - **Stage 3b**: Convert to Mermaid flowchart code
- Extract workflow name and description from diagram context
- Convert Mermaid to structured workflow JSON

**Key Functions:**
- `extract_diagram_workflows()`: Main Phase 2 orchestrator
- `is_strict_workflow_page()`: Validates if page is a workflow diagram
- `extract_mermaid_from_image()`: Extracts Mermaid code from diagram image
- `process_workflow_image()`: Processes single diagram image
- `download_linked_images()`: Downloads external images linked in PDF
- `parse_mermaid_to_steps()`: Converts Mermaid code to workflow steps

**Output:**
- Extracted diagram images in `workflow_images/`
- Mermaid diagrams in `extracted_mermaid_diagrams/`
- Diagram-based workflows in JSON format


---

### **PHASE 3: Deduplication and Merging**
Deduplicates similar workflows from Phase 1 and Phase 2, then merges them into unified output.

**Processing Steps:**

1. **Deduplication with LLM:**
   - Compare workflows from Phase 1 and Phase 2
   - Use Nova Lite model to detect semantic duplicates
   - Calculate `calculate_deduplication_cost()` for tracking expenses

2. **Merge Results:**
   - Combine non-duplicate workflows from both phases
   - Preserve all metadata and validation info
   - Create merged output JSON

**Key Functions:**
- `deduplicate_with_llm()`: Main deduplication orchestrator
- `calculate_deduplication_cost()`: Calculates Phase 3 costs (Nova Lite: $0.30 input, $2.50 output)
- `create_batch_deduplication_prompt()`: Creates comparison prompts
- `call_nova_lite_for_deduplication()`: Calls Nova Lite API
- `filter_workflows_by_steps()`: Filters workflows by step count
- `merge_workflow_results()`: Merges Phase 1 and Phase 2 results
- `generate_deduplication_report()`: Generates detailed dedup report
- `calculate_and_display_total_cost()`: Displays total costs across all phases

**Output:**
- Merged workflow JSON with both text and diagram workflows
- Deduplication report in `deduplication_reports/`
- Cost analysis summary

---

## 3. Complete Architecture Diagram

```
INPUT: PDF Document
        ↓
┌──────────────────────────────────────────────────────────┐
│ PHASE 1: TEXT-LEVEL EXTRACTION                          │
├──────────────────────────────────────────────────────────┤
│ • Validate text content (has_sufficient_text_content)   │
│ • Generate overlapping batches (generate_batch_ranges)  │
│ • Extract with Nova 2 (extract_workflows_from_pdf)      │
│ • Merge duplicate results (merge_duplicate_workflows)   │
│ • Track costs (calculate_cost)                          │
│                                                         │
│ OUTPUT: text_workflows.json + Phase 1 cost data         │
└──────────────────────────────────────────────────────────┘
        ↓
┌──────────────────────────────────────────────────────────┐
│ PHASE 2: DIAGRAM-LEVEL EXTRACTION (3-STAGE)            │
├──────────────────────────────────────────────────────────┤
│ Stage 1: Scan for diagrams (is_strict_workflow_page)   │
│ Stage 2: Validate diagrams (validate_workflow_image...) │
│ Stage 3: Extract Mermaid (process_workflow_image)      │
│                                                         │
│ • Parse Mermaid to steps (parse_mermaid_to_steps)      │
│ • Download linked images (download_linked_images)      │
│                                                         │
│ OUTPUT: diagram_workflows.json                          │
└──────────────────────────────────────────────────────────┘
        ↓
┌──────────────────────────────────────────────────────────┐
│ PHASE 3: DEDUPLICATION & MERGING                        │
├──────────────────────────────────────────────────────────┤
│ • Deduplicate with LLM (deduplicate_with_llm)           │
│ • Calculate dedup costs (calculate_deduplication_cost)  │
│ • Merge results (merge_workflow_results)                │
│                                                         │
│                                                         │
│ OUTPUT: workflows.json + cost summary      │
└──────────────────────────────────────────────────────────┘
        ↓
OUTPUT: Deduplicated & merged workflow JSON
```

---

## 4. Python Files and Functions

### **Phase 1: Text-Level Extraction Modules**

#### `extract_workflows_with_nova.py` (Nova 2 Extraction)
**Purpose:** Extract workflows from PDF text using AWS Bedrock Nova 2 model

**Key Functions:**
- `has_sufficient_text_content()` - Validates PDF has minimum text content
- `generate_batch_ranges()` - Creates overlapping batch page ranges to maintain workflow continuity
- `extract_workflows_from_pdf()` - Main orchestrator for Phase 1 extraction
- `extract_pdf_as_images()` - Converts PDF pages to images
- `merge_duplicate_workflows()` - Deduplicates workflows from overlapping batches
- `calculate_cost()` - Calculates Phase 1 costs (Nova 2: $0.30 input, $2.50 output per 1M tokens)
- `create_workflow_key()` - Creates unique workflow keys for deduplication
- `create_bedrock_client()` - Initializes AWS Bedrock client
- `extract_workflows_from_pdf_single_batch()` - Processes single batch
- `save_workflows_to_json()` - Saves results to JSON

**Configuration:**
```python
BATCH_SIZE = 20              # Pages per batch
MAX_PAGES = None             # Process all pages
```

**Model Used:**
- **Nova 2 Omni** (us.amazon.nova-2-omni-v1:0)
- Cost: $0.30 per 1M input tokens, $2.50 per 1M output tokens
- Temperature: 0.0 (deterministic)
- Max Tokens: 10,000

---

### **Phase 2: Diagram-Level Extraction Modules**

#### `create_workflow_sections.py` (Diagram Validation & Extraction)
**Purpose:** Validate PDF pages for workflow diagrams and extract Mermaid code

**Key Functions:**
- `is_strict_workflow_page()` - Validates if page is a workflow diagram (heuristic-based)
- `extract_mermaid_from_image()` - Extracts Mermaid code from diagram image
- `create_workflow_sections()` - Processes PDF sections (placeholder for compatibility)

**Validation Heuristics:**
- Edge density analysis
- Shape variety detection
- Content coverage calculation
- Directional line pattern detection

**Dependencies:**
- `pdf_image_conversion.py` (from workflow_inference folder)
- `two_stage_mermaid_extraction.py` (from workflow_inference folder)

---

#### `extract_worfklow_from_images.py` (Image Processing)
**Purpose:** Process workflow diagram images and extract structured workflows

**Key Functions:**
- `download_linked_images()` - Downloads external images linked in PDF pages
- `process_workflow_image()` - Main function for processing single diagram image
  - Validates image content
  - Enhances image for LLM processing
  - Calls two-stage Mermaid extraction
  - Extracts workflow name and description
  - Returns: (mermaid_code, workflow_name, workflow_description)

**Features:**
- Two-stage extraction (arrows → Mermaid)
- Linked image downloading with deduplication
- Anti-hallucination validation

---

#### `validate_workflow_images_with_llm.py` (Image Validation)
**Purpose:** Validate diagram images using Nova Lite model

**Key Functions:**
- `create_bedrock_client()` - Initializes AWS Bedrock client
- `validate_workflow_image_with_nova_lite()` - Validates single image
  - Checks if image contains workflow diagram
  - Returns validation confidence score

**Model Used:**
- **Nova Lite** (us.amazon.nova-lite-v1:0)
- Cost: $0.30 per 1M input tokens, $2.50 per 1M output tokens

---

### **Phase 3: Deduplication & Merging Modules**

#### `deduplicate_workflows.py` (Deduplication Engine)
**Purpose:** Deduplicate workflows from Phase 1 and Phase 2 using LLM

**Key Functions:**
- `deduplicate_with_llm()` - Main deduplication orchestrator
  - Compares workflows from both phases
  - Uses Nova Lite model for semantic comparison
  - Returns deduplication statistics
  
- `calculate_deduplication_cost()` - Calculates Phase 3 costs
  - Nova Lite: $0.30 input, $2.50 output per 1M tokens

- `create_batch_deduplication_prompt()` - Creates comparison prompts
- `call_nova_lite_for_deduplication()` - Calls Nova Lite API
- `filter_workflows_by_steps()` - Filters workflows by step count


**Output:**
- Deduplication report with statistics
- Merged workflow list without duplicates

---

#### `create_embeddings.py` (Semantic Embeddings - Optional)
**Purpose:** Generate semantic embeddings for workflow similarity calculation (fallback)

**Key Functions:**
- `create_titan_embedding()` - Generates embedding vectors

**Model Used:**
- **Titan Embed Text v2**
- Cost: ~$0.02 per 1M tokens (very cheap)
- Returns: 1024-dimensional embedding vector

**Usage:** Fallback for deduplication if LLM method fails

---

### **Main Orchestration Module**

#### `entry_point.py` (Pipeline Orchestrator)
**Purpose:** Orchestrate all three phases of workflow extraction

**Key Functions:**
- `has_sufficient_text_content()` - Pre-checks if PDF has text for Phase 1
- `extract_diagram_workflows()` - Orchestrates Phase 2 diagram extraction
- `parse_mermaid_to_steps()` - Converts Mermaid code to workflow steps
- `merge_workflow_results()` - Merges Phase 1 and Phase 2 results
- `generate_deduplication_report()` - Creates deduplication report
- `calculate_and_display_total_cost()` - Displays costs across all phases
- `print_extraction_summary()` - Prints final summary
- `main()` - Main entry point

**Processing Flow:**
1. Load PDF from configured path
2. Check for sufficient text content
3. Execute Phase 1 (text extraction) if enabled
4. Execute Phase 2 (diagram extraction) if enabled
5. Execute Phase 3 (deduplication & merging)
6. Display cost analysis
7. Save final results

**Configuration:**
```python
PDF_PATH = "../process_docsguide_to_procurement_for_projects_process_document.pdf"
OUTPUT_DIR = "./extracted_workflows"
IMAGE_OUTPUT_DIR = "./workflow_images"
MERMAID_OUTPUT_DIR = "./extracted_mermaid_diagrams"
DEDUPLICATION_REPORT_DIR = "./deduplication_reports"

ENABLE_DIAGRAM_EXTRACTION = True
ENABLE_LLM_IMAGE_VALIDATION = True

```

---

## 5. How to Run the Pipeline

### Prerequisites
```bash
# Install required packages from requirements.txt
pip install -r requirements.txt
```

### Run Complete Pipeline (All Phases)

```bash
# Run entry_point.py to execute Phases 1, 2, and 3
python entry_point.py
```

**What happens:**
1. ✅ Phase 1: Extracts text-based workflows using Nova 2
2. ✅ Phase 2: Scans for and extracts diagram-based workflows
3. ✅ Phase 3: Deduplicates and merges results
4. ✅ Displays total cost analysis

**Output Files Generated:**
- `extracted_workflows/` - Raw Phase 1 results
- `workflow_images/` - Extracted diagram images
- `extracted_mermaid_diagrams/` - Mermaid flowchart code
- `json_output/` - Final merged workflow JSON files
- `deduplication_reports/` - Deduplication analysis report

### Configuration Options

**Edit `entry_point.py` to customize:**

```python
# Change PDF input file
PDF_PATH = "../process_docs/password_reset_process.pdf"

# Toggle phases on/off
ENABLE_DIAGRAM_EXTRACTION = True      # Phase 2
ENABLE_LLM_IMAGE_VALIDATION = True    # Phase 2 validation

# Adjust extraction parameters
BATCH_SIZE = 20              # Pages per batch (Phase 1)

# Output directories
OUTPUT_DIR = "./extracted_workflows"
IMAGE_OUTPUT_DIR = "./workflow_images"
MERMAID_OUTPUT_DIR = "./extracted_mermaid_diagrams"
```

---

## 6. Technology Stack

### Cloud Services
| Service | Purpose | Usage |
|---------|---------|-------|
| **AWS Bedrock** | LLM API for Claude and Titan | Extraction + embeddings |
| **AWS S3** | Document storage | Load workflow documents |

### AI Models
| Model | Provider | Purpose | Cost | Latency |
|-------|----------|---------|------|---------|
| **Nova 2 Omni** | Amazon via Bedrock | Phase 1: Text-level workflow extraction | $0.30/1M input, $2.50/1M output | ~1-2 sec |
| **Nova Lite** | Amazon via Bedrock | Phase 2 & 3: Image validation & deduplication | $0.30/1M input, $2.50/1M output | ~1-2 sec |
| **Titan Embed Text v2** | Amazon | Semantic embeddings (fallback) | ~$0.02/1M tokens | ~500ms |

### Python Libraries
| Library | Version | Purpose |
|---------|---------|---------|
| **boto3** | Latest | AWS SDK (S3, Bedrock) |
| **pandas** | Latest | Data handling, timestamps |
| **scikit-learn** | Latest | Cosine similarity calculation |
| **json** | Built-in | JSON parsing/serialization |
| **re** | Built-in | Regex for pattern matching |

