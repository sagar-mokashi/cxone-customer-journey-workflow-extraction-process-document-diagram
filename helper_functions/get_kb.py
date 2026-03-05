import boto3
import json

# Initialize the bedrock-agent client (specify your region)
bedrock_agent_client = boto3.client('bedrock-agent', region_name='us-west-2')
kb_id = "9NULNCSQ5Q"

def get_knowledge_base_by_id(kb_id: str):
    """
    Retrieve a Knowledge Base by its ID.
    
    Args:
        kb_id: The Knowledge Base ID to retrieve
        
    Returns:
        Dict containing the knowledge base details
    """
    try:
        response = bedrock_agent_client.get_knowledge_base(
            knowledgeBaseId=kb_id
        )
        return response['knowledgeBase']
    except Exception as e:
        print(f"Error retrieving knowledge base by ID: {str(e)}")
        return None

def get_knowledge_base_by_name(name: str, region: str = "us-west-2"):
    """
    Retrieve a Knowledge Base by its name.
    
    Args:
        name: The name of the knowledge base to find
        region: AWS region (default: us-west-2)
        
    Returns:
        Dict containing the knowledge base details if found, else None
    """
    client = boto3.client('bedrock-agent', region_name=region)
    
    try:
        response = client.list_knowledge_bases()
        for summary in response.get('knowledgeBaseSummaries', []):
                if summary.get('name') == name:
                    kb_id = summary.get('knowledgeBaseId')
                    break
        return kb_id
    except Exception as e:
        print(f"Error retrieving knowledge base by name: {str(e)}")
        return None

# res = get_knowledge_base_by_name("workflow-process-document-knowledge-base")
# print(res)