import boto3
import json
import urllib3

# Disable SSL verification warnings
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

def create_titan_embedding(text: str) -> list:
    """
    Create text embedding using Amazon Titan Embed Text v2 model.
    
    Args:
        text: Input text to embed
        
    Returns:
        List of floats representing the text embedding
    """
    client = boto3.client(
        "bedrock-runtime", 
        region_name="us-west-2",
        verify=False  # Disable SSL verification
    )
    model_id = "amazon.titan-embed-text-v2:0"
    request = {
        "inputText": text
    }
    
    response = client.invoke_model(
        modelId=model_id,
        body=json.dumps(request),
        contentType="application/json"
    )
    
    response_body = response["body"].read().decode("utf-8")
    response_json = json.loads(response_body)
    
    embedding = response_json.get("embedding", [])
    
    return embedding

# embds = create_titan_embedding("Hello, world!")
# print("Created embedding for 'Hello, world!'")
# print(embds)
# print(f"Embedding length: {len(embds)}")