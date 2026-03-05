import boto3
import json

# Initialize the bedrock-agent client (specify your region)
bedrock_agent_client = boto3.client('bedrock-agent', region_name='us-west-2')

# The knowledge base ID you want to look up
kb_id = "9NULNCSQ5Q"

try:
    # Call the get_knowledge_base API
    response = bedrock_agent_client.get_data_source(
        knowledgeBaseId=kb_id,
        dataSourceId="0DGA9PHNKL"
    )
    
    # Print the details in a readable format
    print(json.dumps(response["dataSource"], indent=2, default=str))

except Exception as e:
    print(f"Error retrieving knowledge base details: {str(e)}")
