import sys
import os
import json
import glob
import boto3
from botocore.config import Config
import base64

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'workflow_inference_process_pdf_diagrams'))

from handle_process_doc_pdf_with_image import image_base64_encoder


def create_bedrock_client():
    """
    Create a Bedrock client for Nova 2 Micro.
    
    Args:
        region_name: AWS region where Nova 2 Micro is available (default: us-west-2)
    """
    region_name = "us-west-2"
    bedrock_client = boto3.client(
        "bedrock-runtime",
        region_name=region_name,
        config=Config(read_timeout=3600),
    )

    return bedrock_client


def validate_workflow_image_with_nova_lite(image_path: str) -> dict:
    """
    Validate if an image is a business workflow diagram using Nova lite.
    
    Args:
        image_path: Path to the image file to validate
        
    Returns:
        dict: {
            "is_workflow": bool,
            "confidence": float (0-1),
            "reasoning": str,
            "cost_estimate": float
        }
    """
    try:
        # MODEL_ID = "us.amazon.nova-lite-v1:0"
        MODEL_ID = "us.amazon.nova-pro-v1:0"
        # MODEL_ID = "us.amazon.nova-premier-v1:0"
        bedrock_client = create_bedrock_client()
        media_type, image_data_b64 = image_base64_encoder(image_path)
        
        # Convert base64 string back to bytes for Bedrock (expects bytes, not base64 string)
        image_data = base64.b64decode(image_data_b64)
        
        image_format = media_type.split('/')[-1].lower()
        
        validation_prompt = """Analyze this image and determine if it is a BUSINESS PROCESS WORKFLOW DIAGRAM.

A TRUE workflow diagram MUST have ALL of these:
1. Multiple connected process steps/boxes (at least 3)
2. DIRECTIONAL ARROWS showing flow between steps
3. Demonstrates a PROCESS SEQUENCE or logic flow
4. May include decision diamonds, swimlanes, or gateways

REJECT if the image is:
- Data tables or grids (even with borders/lines) - NO workflow arrows
- Organizational charts - shows hierarchy, NOT process flow
- Presentation slides with bullet points and shapes - NOT a process
- Descriptive diagrams explaining concepts - NOT showing step-by-step flow
- Charts/graphs showing data - NOT process steps
- Images with shapes but NO connecting arrows showing flow
- Legend/key explanations of symbols - NOT actual workflow
- Text-heavy images with decorative shapes - NOT process diagram

CRITICAL:
- If there are NO ARROWS connecting process steps, it is NOT a workflow.
- Tables with rows/columns are NOT workflows even if they have grid lines.

Respond with ONLY a JSON object (no markdown, no extra text):
{
    "is_workflow": boolean,
    "confidence": number between 0 and 1,
    "reasoning": "brief explanation"
}

Example for TRUE workflow:
{"is_workflow": true, "confidence": 0.95, "reasoning": "Swimlane diagram with 5 process boxes connected by arrows showing sequential flow"}

Example for FALSE (table):
{"is_workflow": false, "confidence": 0.9, "reasoning": "Data table with rows and columns, no process arrows or flow indicators"}

Example for FALSE (descriptive):
{"is_workflow": false, "confidence": 0.85, "reasoning": "Descriptive diagram with shapes explaining concepts, no sequential process flow"}
"""
        
        messages = [
            {
                "role": "user",
                "content": [
                    {
                        "image": {
                            "format": image_format,
                            "source": {
                                "bytes": image_data
                            }
                        }
                    },
                    {
                        "text": validation_prompt
                    }
                ]
            }
        ]
        
        response = bedrock_client.converse(
            modelId=MODEL_ID,
            messages=messages,
            inferenceConfig={
                "maxTokens": 200,
                "temperature": 0
            }
        )
        
        response_content = response["output"]["message"]["content"]
        response_text = ""
        for content_block in response_content:
            if "text" in content_block:
                response_text = content_block["text"]
                break
        
        result = json.loads(response_text)
        
        print(f"  Result: is_workflow={result['is_workflow']}, confidence={result['confidence']:.2f}")        
        return result
        
    except Exception as e:
        print(f"Error validating image: {e}")
        return {
            "is_workflow": False,
            "confidence": 0.0,
            "reasoning": f"Error during validation: {str(e)}",
            "error": str(e)
        }

# ============================================================================
# Example usage for testing
# ============================================================================

if __name__ == "__main__":
    # Test with a single image
    test_image_path = "../process_docs/workflow_images/test_image.png"
    
    if os.path.exists(test_image_path):
        print("=" * 75)
        print("Testing Nova lite Workflow Validation")
        print("=" * 75)
        result = validate_workflow_image_with_nova_lite(test_image_path)
        print("\nValidation Result:")
        print(json.dumps(result, indent=2))
    else:
        print(f"Test image not found: {test_image_path}")

