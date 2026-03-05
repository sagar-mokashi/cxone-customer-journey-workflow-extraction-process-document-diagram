from handle_process_doc_pdf_with_image import image_base64_encoder
import json
import boto3
import uuid

bedrock_client = boto3.client("bedrock-runtime", region_name="us-west-2")

def extract_workflow_name_from_stage1(stage1_output):
    """
    Extract workflow name and description from Stage 1 arrow descriptions (cost-effective).
    Uses text analysis instead of image to save token costs.
    """
    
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

    body = {
        "anthropic_version": "bedrock-2023-05-31",
        "max_tokens": 1000,
        "temperature": 0.1,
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
    }
    
    json_body = json.dumps(body)
    
    try:
        INFERENCE_PROFILE = f"arn:aws:bedrock:us-west-2:934137132601:inference-profile/us.anthropic.claude-sonnet-4-5-20250929-v1:0"

        response = bedrock_client.invoke_model(
            body=json_body,
            modelId=INFERENCE_PROFILE,
            accept="application/json",
            contentType="application/json"
        )
        
        response_body = json.loads(response['body'].read())
        text = response_body['content'][0]['text']
        
        # Extract JSON
        cleaned_text = text.strip()
        if '{' in cleaned_text:
            json_start = cleaned_text.find('{')
            json_end = cleaned_text.rfind('}') + 1
            if json_start >= 0 and json_end > json_start:
                cleaned_text = cleaned_text[json_start:json_end]
        
        result = json.loads(cleaned_text)
        return result
        
    except Exception as e:
        print(f"Error extracting workflow name from stage1: {e}")
        return {"workflow_name": "Extracted Workflow", "workflow_description": ""}


def extract_workflow_from_mermaid_and_image(mermaid_code, file_type, image_base64):
    """
    Parse Mermaid code directly to extract workflow structure.
    NO second LLM call - just clean parsing.
    Returns items list that can be directly converted to JSON.
    """
    
    items = []
    lines = mermaid_code.split('\n')
    seen_nodes = set()
    
    # Parse node definitions
    node_definitions = {}
    for line in lines:
        line = line.strip()
        if not line or '-->' in line or line.startswith('flowchart'):
            continue
        
        # Extract node: A[text] or B{text} or C(...) or D([...])
        if '[' in line or '{' in line or '(' in line:
            if '[' in line and ('[' in line.split('(')[0] if '(' in line else True):
                # Node with square brackets: A[text]
                node_id = line.split('[')[0].strip()
                text = line.split('[')[1].split(']')[0]
                node_type = "task"
            elif '{' in line and ('{' in line.split('(')[0] if '(' in line else True):
                # Node with curly braces: B{text}
                node_id = line.split('{')[0].strip()
                text = line.split('{')[1].split('}')[0]
                node_type = "decision"
            elif '(' in line:
                # Node with parentheses: C(...) or C((text)) or C([...])
                # Extract just the node ID (letter before any bracket)
                node_id = line.split('[')[0].split('{')[0].split('(')[0].strip()
                
                # Find the text content - could be in (), (()), or ([])
                if '[[' in line or '((' in line:
                    # Double bracket case: C((text))
                    if '((' in line:
                        text = line.split('((')[1].split('))')[0]
                    else:
                        text = line.split('[[')[1].split(']]')[0]
                    node_type = "task"
                elif '[' in line and ']' in line:
                    # Mixed case: C([text])
                    text = line.split('[')[1].split(']')[0]
                    node_type = "task"
                else:
                    # Single paren case: C(text)
                    text = line.split('(')[1].split(')')[0]
                    node_type = "task"
            else:
                continue
            
            # Remove leading/trailing quotes if present (Mermaid syntax uses quotes around text)
            if text.startswith('"') and text.endswith('"'):
                text = text[1:-1]
            # Unescape any escaped quotes within the text
            text = text.replace('\\"', '"')
            
            node_definitions[node_id] = {"text": text, "type": node_type}
    
    # Build items in order
    for node_id in sorted(node_definitions.keys()):
        node = node_definitions[node_id]
        
        if node["type"] == "decision":
            # Extract decision branches from connections
            branches = []
            branch_order = {}  # To maintain order and detect duplicate branches
            
            for line in lines:
                if '-->' in line and node_id in line.split('-->')[0]:
                    # This is a connection from this decision
                    if '|' in line:
                        label = line.split('|')[1].split('|')[0]
                        branches.append(label)
            
            items.append({
                "type": "decision",
                "name": node["text"],
                "description": "",
                "branches": list(branches) if branches else []
            })
        else:
            items.append({
                "type": "task",
                "name": node["text"],
                "description": ""
            })
    
    # Mark last as end
    if items:
        items[-1]["type"] = "end"
    
    return {
        "items": items,
        "workflow_name": "Extracted Workflow",
        "workflow_description": ""
    }


def parse_mermaid_connections(mermaid_code):
    """
    Parse Mermaid code to extract connection information.
    Returns a list of (source_id, target_id, label) tuples.
    """
    connections = []
    
    # Find the flowchart definition line
    lines = mermaid_code.split('\n')
    
    # Extract node definitions and connections
    for line in lines:
        line = line.strip()
        
        # Skip empty lines and flowchart TD line
        if not line or line.startswith('flowchart') or line.startswith('graph'):
            continue
        
        # Look for connection patterns: A --> B or A -->|label| B
        if '-->' in line:
            # Parse connection
            parts = line.split('-->')
            if len(parts) >= 2:
                source = parts[0].strip()
                
                # Extract label and target
                remainder = '-->'.join(parts[1:]).strip()
                
                # Check for labeled arrow
                if '|' in remainder:
                    # Format: |label| target
                    match_parts = remainder.split('|')
                    if len(match_parts) >= 3:
                        label = match_parts[1]
                        target = match_parts[2].strip()
                    else:
                        label = ""
                        target = remainder
                else:
                    label = ""
                    target = remainder
                
                # Clean up node references (remove brackets and braces)
                source = source.replace('[', '').replace(']', '').replace('{', '').replace('}', '')
                target = target.replace('[', '').replace(']', '').replace('{', '').replace('}', '')
                
                connections.append((source, target, label))
    
    return connections



def convert_items_to_workflow_json_with_decisions(items, workflow_name="Extracted Workflow", mermaid_code=None):
    """
    Convert extracted items (including decisions) into the required JSON format with decision nodes.
    Uses Mermaid code to determine actual connections between nodes.
    """
    if not items:
        return None
    
    # Create task objects with UUIDs and store branch information
    tasks_dict = {}
    node_id_map = {}  # Maps node letter (A, B, C) to task object ID
    node_sequence = []  # Track: (item_id, item_type, branch_ids_if_decision, node_letter)
    branch_info = {}  # Store branch IDs for each decision node
    
    # First pass: create all task objects
    for idx, item in enumerate(items):
        item_id = str(uuid.uuid4())
        item_type = item.get("type", "task").lower()
        item_name = item.get("name", "")
        item_description = item.get("description", "")
        
        # Determine if this is start or end node
        is_start = idx == 0
        is_end = idx == len(items) - 1
        
        # Override type for first and last nodes if they're generic tasks
        if is_start and item_type == "task":
            item_type = "Start"
        elif is_end and item_type == "task":
            item_type = "End"
        elif item_type == "decision":
            item_type = "Decision"
        else:
            item_type = "General"
        
        # For decision nodes with no text, assign default name "Decision"
        if item_type == "Decision" and not item_name.strip():
            item_name = "Decision"
        
        task_obj = {
            "id": item_id,
            "data": {
                "type": item_type,
                "name": item_name,
                "description": item_description
            },
            "startNode": is_start,
            "endNode": is_end
        }
        
        # Add decision-specific fields with proper branch structure
        decision_branch_ids = []
        branch_name_to_id = {}  # Map branch name to branch ID
        if item_type == "Decision":
            branches = item.get("branches", [])
            task_obj["data"]["inputs"] = []
            
            # Extract branch names/conditions
            branch_names = []
            for branch in branches:
                if isinstance(branch, dict):
                    condition = branch.get("condition", "Branch")
                    branch_names.append(condition)
                else:
                    branch_names.append(str(branch))
            
            # Create branch IDs for each branch
            for branch_idx, branch_name in enumerate(branch_names):
                branch_id = str(uuid.uuid4())
                decision_branch_ids.append(branch_id)
                branch_name_to_id[branch_name] = branch_id  # Store mapping
                
                if branch_idx < len(branch_names) - 1:
                    task_obj["data"]["inputs"].append({
                        "name": "conditions",
                        "value": json.dumps([{
                            "Expressions": [{
                                "LogicalOperator": None,
                                "Field": "",
                                "IsValue1Mapped": False,
                                "ValueType": "String",
                                "Operator": "equals",
                                "Value": branch_name,
                                "IsValue2Mapped": False
                            }],
                            "Branch": {
                                "BranchId": branch_id,
                                "BranchName": branch_name
                            }
                        }])
                    })
                else:
                    task_obj["data"]["inputs"].append({
                        "name": "defaultBranch",
                        "value": json.dumps({
                            "BranchId": branch_id,
                            "BranchName": branch_name
                        })
                    })
            
            branch_info[item_id] = decision_branch_ids
            # Store the mapping for later use in connections
            branch_info[f"{item_id}_mapping"] = branch_name_to_id
        
        tasks_dict[item_id] = task_obj
        node_sequence.append((item_id, item_type, decision_branch_ids))
    
    # Parse Mermaid connections if provided
    connections = []
    if mermaid_code:
        mermaid_connections = parse_mermaid_connections(mermaid_code)
        
        # Create a mapping from node position to task ID
        # We'll use the order of items as a reference
        item_order = list(range(len(items)))
        mermaid_node_to_item = {}
        
        # Extract node letters from Mermaid (A, B, C, etc.)
        lines = mermaid_code.split('\n')
        node_idx = 0
        for line in lines:
            line = line.strip()
            # Check for node definitions: A[...], B{...}, C(...), D([...])
            if line and not '-->' in line and ('['  in line or '{' in line or '(' in line):
                # This is a node definition
                node_letter = line.split('[')[0].split('{')[0].split('(')[0].strip()
                # Clean up special characters from node letter (e.g., A( -> A, D{ -> D)
                node_letter = node_letter.replace('(', '').replace('[', '').replace('{', '')
                if node_letter and node_idx < len(item_order):
                    mermaid_node_to_item[node_letter] = node_sequence[node_idx][0]  # task ID
                    node_idx += 1
        
        # Create connections based on Mermaid flow
        for source_node, target_node, label in mermaid_connections:
            if source_node in mermaid_node_to_item and target_node in mermaid_node_to_item:
                source_task_id = mermaid_node_to_item[source_node]
                target_task_id = mermaid_node_to_item[target_node]
                
                # Check if source is a decision
                source_type = None
                for task_id, task_type, branches in node_sequence:
                    if task_id == source_task_id:
                        source_type = task_type
                        break
                
                if source_type == "Decision":
                    # Find which branch this is using the label
                    source_task = tasks_dict[source_task_id]
                    branch_ids = branch_info.get(source_task_id, [])
                    branch_mapping = branch_info.get(f"{source_task_id}_mapping", {})
                    
                    # Match the label to the actual branch name
                    branch_id = None
                    if label:
                        # Try exact match first
                        for branch_name, bid in branch_mapping.items():
                            if label.lower() in branch_name.lower() or branch_name.lower() in label.lower():
                                branch_id = bid
                                break
                    
                    # If no match found, use first branch as fallback
                    if not branch_id and branch_ids:
                        branch_id = branch_ids[0]
                    
                    if branch_id:
                        connection = {
                            "source": {
                                "taskId": branch_id,
                                "branchType": "output",
                                "branchId": f"{branch_id}-output"
                            },
                            "target": {
                                "taskId": target_task_id,
                                "branchType": "input",
                                "branchId": f"{target_task_id}-input"
                            }
                        }
                        # Add label if present
                        # if label:
                        #     connection["label"] = label
                    else:
                        continue
                else:
                    # Regular connection (node to node, not from a decision)
                    connection = {
                        "source": {
                            "taskId": source_task_id,
                            "branchType": "output",
                            "branchId": f"{source_task_id}-output"
                        },
                        "target": {
                            "taskId": target_task_id,
                            "branchType": "input",
                            "branchId": f"{target_task_id}-input"
                        }
                    }
                    # Add label if present (for regular connections with edge labels)
                    # if label:
                    #     connection["label"] = label
                
                connections.append(connection)
    else:
        # Fallback: create sequential connections (old behavior)
        for idx in range(len(node_sequence) - 1):
            current_id, current_type, current_branches = node_sequence[idx]
            next_id, next_type, next_branches = node_sequence[idx + 1]
            
            if current_type == "Decision":
                for branch_id in current_branches:
                    connection = {
                        "source": {
                            "taskId": branch_id,
                            "branchType": "output",
                            "branchId": f"{branch_id}-output"
                        },
                        "target": {
                            "taskId": next_id,
                            "branchType": "input",
                            "branchId": f"{next_id}-input"
                        }
                    }
                    connections.append(connection)
            else:
                connection = {
                    "source": {
                        "taskId": current_id,
                        "branchType": "output",
                        "branchId": f"{current_id}-output"
                    },
                    "target": {
                        "taskId": next_id,
                        "branchType": "input",
                        "branchId": f"{next_id}-input"
                    }
                }
                connections.append(connection)
    
    # Build final JSON structure
    workflow_json = {
        "id": str(uuid.uuid4()),
        "name": workflow_name,
        "description": "",
        "busNo": 0,
        "version": "0.1.0",
        "tasks": tasks_dict,
        "connections": connections
    }
    
    return workflow_json