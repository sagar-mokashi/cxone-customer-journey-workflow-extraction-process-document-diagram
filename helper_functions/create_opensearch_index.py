import boto3
import json


def create_opensearch_serverless_index(
    collection_id: str,
    index_name: str,
    vector_field_name: str = "bedrock-knowledge-base-default-vector",
    text_field_name: str = "AMAZON_BEDROCK_TEXT_CHUNK",
    metadata_field_name: str = "AMAZON_BEDROCK_METADATA",
    vector_dimensions: int = 1024,
    region: str = "us-west-2"
):
    """
    Create an OpenSearch Serverless index for Bedrock Knowledge Base using boto3.
    
    Args:
        collection_id: The ID of the OpenSearch Serverless collection (not ARN)
        index_name: Name for the vector index
        vector_field_name: Name of the field to store vector embeddings
        text_field_name: Name of the field to store text chunks
        metadata_field_name: Name of the field to store Bedrock metadata
        vector_dimensions: Vector dimensions (1024 for Titan v2, 1536 for Titan v1)
        region: AWS region
        
    Returns:
        Dict containing the API response
    """
    
    client = boto3.client('opensearchserverless', region_name=region)
    
    # Define the index schema for Bedrock Knowledge Base compatibility
    # Pass as a dict object, not JSON string
    index_schema = {
        "settings": {
            "index.knn": True
        },
        "mappings": {
            "properties": {
                vector_field_name: {
                    "type": "knn_vector",
                    "dimension": vector_dimensions,
                    "method": {
                        "engine": "faiss",
                        "name": "hnsw"
                    }
                },
                text_field_name: {
                    "type": "text",
                    "index": True
                },
                metadata_field_name: {
                    "type": "text",
                    "index": False
                }
            }
        }
    }
    
    try:
        response = client.create_index(
            id=collection_id,
            indexName=index_name,
            indexSchema=index_schema  # Pass as dict, not JSON string
        )
        
        print("✅ OpenSearch Serverless index created successfully!")
        print(f"Collection ID: {collection_id}")
        print(f"Index Name: {index_name}")
        print(f"Vector Field: {vector_field_name} ({vector_dimensions} dimensions)")
        print(f"Text Field: {text_field_name}")
        print(f"Metadata Field: {metadata_field_name}")
        
        return response
        
    except Exception as e:
        print(f"❌ Error creating index: {str(e)}")
        raise


if __name__ == "__main__":
    # Configuration - extract collection ID from ARN
    COLLECTION_ARN = "arn:aws:aoss:us-west-2:934137132601:collection/xx75boonlttt6xai1g2c"
    COLLECTION_ID = COLLECTION_ARN.split('/')[-1]  # Extract ID from ARN
    
    INDEX_NAME = "process-document-kb-index-proc-manual1"
    VECTOR_DIMENSIONS = 1024  # For amazon.titan-embed-text-v2:0
    REGION = "us-west-2"
    
    # Field names (match what's in create_knowledge_base.py)
    VECTOR_FIELD = "bedrock-knowledge-base-default-vector"
    TEXT_FIELD = "AMAZON_BEDROCK_TEXT_CHUNK"
    METADATA_FIELD = "AMAZON_BEDROCK_METADATA"
    
    print("=" * 60)
    print("CREATING OPENSEARCH SERVERLESS INDEX")
    print("=" * 60)
    print(f"Collection ARN: {COLLECTION_ARN}")
    print(f"Collection ID: {COLLECTION_ID}")
    print(f"Index Name: {INDEX_NAME}")
    print(f"Vector Dimensions: {VECTOR_DIMENSIONS}")
    print("-" * 60)
    
    try:
        result = create_opensearch_serverless_index(
            collection_id=COLLECTION_ID,
            index_name=INDEX_NAME,
            vector_field_name=VECTOR_FIELD,
            text_field_name=TEXT_FIELD,
            metadata_field_name=METADATA_FIELD,
            vector_dimensions=VECTOR_DIMENSIONS,
            region=REGION
        )
        
        print("\n" + "=" * 60)
        print("✅ INDEX CREATION COMPLETE")
        print("=" * 60)
        print("\nYou can now run create_knowledge_base.py to create your Knowledge Base.")
        
    except Exception as e:
        print(f"\n❌ Failed to create index: {str(e)}")
        exit(1)
