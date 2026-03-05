import boto3
import json
from typing import Dict, Optional
from get_kb import get_knowledge_base_by_name


def create_knowledge_base(
    name: str,
    description: str,
    role_arn: str,
    embedding_model_arn: str,
    storage_type: str = "OPENSEARCH_SERVERLESS",
    opensearch_config: Optional[Dict] = None,
    region: str = "us-west-2",
    tags: Optional[Dict[str, str]] = None
) -> Dict:
    """
    Create a Bedrock Knowledge Base with vector storage.
    
    Args:
        name: A name for the knowledge base
        description: A description of the knowledge base
        role_arn: The ARN of the IAM role with permissions to invoke API operations
        embedding_model_arn: The ARN of the embedding model (e.g., amazon.titan-embed-text-v1)
        storage_type: Type of vector store (OPENSEARCH_SERVERLESS, PINECONE, etc.)
        opensearch_config: Configuration for OpenSearch Serverless storage
        region: AWS region
        tags: Optional tags for the knowledge base
        
    Returns:
        Dict containing the created knowledge base details
    """
    
    # Initialize Bedrock Agent client
    client = boto3.client('bedrock-agent', region_name=region)
    
    # Prepare the knowledge base configuration
    knowledge_base_config = {
        'type': 'VECTOR',
        'vectorKnowledgeBaseConfiguration': {
            'embeddingModelArn': embedding_model_arn
        }
    }
    
    # Prepare storage configuration based on type
    storage_config = {
        'type': storage_type
    }
    
    if storage_type == "OPENSEARCH_SERVERLESS" and opensearch_config:
        storage_config['opensearchServerlessConfiguration'] = opensearch_config
    
    # Build the request parameters
    request_params = {
        'name': name,
        'description': description,
        'roleArn': role_arn,
        'knowledgeBaseConfiguration': knowledge_base_config,
        'storageConfiguration': storage_config
    }
    
    # Add tags if provided
    if tags:
        request_params['tags'] = tags
    
    try:
        # Create the knowledge base
        response = client.create_knowledge_base(**request_params)
        
        print("✅ Knowledge Base created successfully!")
        print(f"Knowledge Base ID: {response['knowledgeBase']['knowledgeBaseId']}")
        print(f"Knowledge Base ARN: {response['knowledgeBase']['knowledgeBaseArn']}")
        print(f"Status: {response['knowledgeBase']['status']}")
        
        return response
        
    except Exception as e:
        print(f"❌ Error creating knowledge base: {str(e)}")
        raise


def create_data_source(
    knowledge_base_id: str,
    data_source_name: str,
    s3_bucket_arn: str,
    description: str = "",
    inclusion_prefixes: Optional[list] = None,
    chunking_strategy: str = "FIXED_SIZE",
    max_tokens: int = 300,
    overlap_percentage: int = 20,
    region: str = "us-west-2"
) -> Dict:
    """
    Create a data source for a Bedrock Knowledge Base.
    
    Args:
        knowledge_base_id: ID of the knowledge base to attach the data source to
        data_source_name: Name for the data source
        s3_bucket_arn: ARN of the S3 bucket containing documents
        description: Description of the data source
        inclusion_prefixes: List of S3 prefixes to include (e.g., ['documents/', 'pdfs/'])
        chunking_strategy: Strategy for chunking ('FIXED_SIZE', 'NONE', 'HIERARCHICAL', 'SEMANTIC')
        max_tokens: Maximum tokens per chunk (for FIXED_SIZE)
        overlap_percentage: Percentage overlap between chunks (for FIXED_SIZE)
        region: AWS region
        
    Returns:
        Dict containing the created data source details
    """
    
    client = boto3.client('bedrock-agent', region_name=region)
    
    # Data source configuration
    data_source_config = {
        'type': 'S3',
        's3Configuration': {
            'bucketArn': s3_bucket_arn
        }
    }
    
    # Add inclusion prefixes if provided
    if inclusion_prefixes:
        data_source_config['s3Configuration']['inclusionPrefixes'] = inclusion_prefixes
    
    # Vector ingestion configuration
    vector_ingestion_config = {
        'chunkingConfiguration': {
            'chunkingStrategy': chunking_strategy
        }
    }
    
    # Add chunking configuration based on strategy
    if chunking_strategy == 'FIXED_SIZE':
        vector_ingestion_config['chunkingConfiguration']['fixedSizeChunkingConfiguration'] = {
            'maxTokens': max_tokens,
            'overlapPercentage': overlap_percentage
        }
    elif chunking_strategy == 'HIERARCHICAL':
        # Hierarchical chunking: 2 layers (parent chunks, then child chunks)
        vector_ingestion_config['chunkingConfiguration']['hierarchicalChunkingConfiguration'] = {
            'levelConfigurations': [
                {'maxTokens': 1500},  # Layer 1: Large parent chunks
                {'maxTokens': 300}    # Layer 2: Smaller child chunks
            ],
            'overlapTokens': 60  # Tokens to overlap between chunks in same layer
        }
    elif chunking_strategy == 'SEMANTIC':
        # Semantic chunking: based on content similarity
        vector_ingestion_config['chunkingConfiguration']['semanticChunkingConfiguration'] = {
            'maxTokens': 300,
            'bufferSize': 1,
            'breakpointPercentileThreshold': 95
        }
    
    # Build request parameters
    request_params = {
        'knowledgeBaseId': knowledge_base_id,
        'name': data_source_name,
        'dataSourceConfiguration': data_source_config,
        'vectorIngestionConfiguration': vector_ingestion_config
    }
    
    if description:
        request_params['description'] = description
    
    try:
        response = client.create_data_source(**request_params)
        
        print("✅ Data Source created successfully!")
        print(f"Data Source ID: {response['dataSource']['dataSourceId']}")
        print(f"Data Source Name: {response['dataSource']['name']}")
        print(f"Status: {response['dataSource']['status']}")
        
        return response
        
    except Exception as e:
        print(f"❌ Error creating data source: {str(e)}")
        raise


def start_ingestion_job(
    knowledge_base_id: str,
    data_source_id: str,
    description: str = "",
    region: str = "us-west-2"
) -> Dict:
    """
    Start an ingestion job to sync data from S3 into the Knowledge Base.
    
    Args:
        knowledge_base_id: ID of the knowledge base
        data_source_id: ID of the data source to sync
        description: Description of the ingestion job
        region: AWS region
        
    Returns:
        Dict containing the ingestion job details
    """
    
    client = boto3.client('bedrock-agent', region_name=region)
    
    request_params = {
        'knowledgeBaseId': knowledge_base_id,
        'dataSourceId': data_source_id
    }
    
    if description:
        request_params['description'] = description
    
    try:
        response = client.start_ingestion_job(**request_params)
        
        print("✅ Ingestion job started successfully!")
        print(f"Ingestion Job ID: {response['ingestionJob']['ingestionJobId']}")
        print(f"Status: {response['ingestionJob']['status']}")
        print(f"Started At: {response['ingestionJob']['startedAt']}")
        
        return response
        
    except Exception as e:
        print(f"❌ Error starting ingestion job: {str(e)}")
        raise


def create_kb_with_opensearch_serverless(
    kb_name: str,
    kb_description: str,
    role_arn: str,
    embedding_model_arn: str,
    collection_arn: str,
    vector_index_name: str,
    region: str = "us-west-2"
) -> Dict:
    """
    Convenience function to create a Knowledge Base with OpenSearch Serverless storage.
    
    Args:
        kb_name: Name for the knowledge base
        kb_description: Description of the knowledge base
        role_arn: IAM role ARN with necessary permissions
        embedding_model_arn: ARN of the embedding model
        collection_arn: ARN of the OpenSearch Serverless collection
        vector_index_name: Name of the vector index in OpenSearch
        region: AWS region
        
    Returns:
        Dict containing the created knowledge base details
    """
    
    opensearch_config = {
        'collectionArn': collection_arn,
        'vectorIndexName': vector_index_name,
        'fieldMapping': {
            'vectorField': 'bedrock-knowledge-base-default-vector',
            'textField': 'AMAZON_BEDROCK_TEXT_CHUNK',
            'metadataField': 'AMAZON_BEDROCK_METADATA'
        }
    }
    
    return create_knowledge_base(
        name=kb_name,
        description=kb_description,
        role_arn=role_arn,
        embedding_model_arn=embedding_model_arn,
        storage_type="OPENSEARCH_SERVERLESS",
        opensearch_config=opensearch_config,
        region=region,
        tags={
            "ApplicationOwner": "Sagar.Mokashi@nice.com",
            "InfrastructureOwner": "Sagar.Mokashi@nice.com",
            "Product": "PlatformResearch"
        }
    )


if __name__ == "__main__":
    # Configuration
    KB_NAME = "workflow-process-document-knowledge-base-0201"
    KB_DESCRIPTION = "Knowledge base for extracting workflows from process documents"
    ROLE_ARN = "arn:aws:iam::934137132601:role/service-role/AmazonBedrockExecutionRoleForKnowledgeBase_1v9j7"
    EMBEDDING_MODEL_ARN = "arn:aws:bedrock:us-west-2::foundation-model/amazon.titan-embed-text-v2:0"
    COLLECTION_ARN = "arn:aws:aoss:us-west-2:934137132601:collection/xx75boonlttt6xai1g2c"
    VECTOR_INDEX_NAME = "process-document-kb-index-proc-manual1"
    REGION = "us-west-2"
    
    # Data Source Configuration
    DS_NAME = "guide_to_procurement_process_document"
    DS_DESCRIPTION = "S3 data source for process documents (PDF files)"
    S3_BUCKET_ARN = "arn:aws:s3:::workflow-process-document1"
    S3_PREFIXES = ["workflow_data/guide_to_procurement_for_projects_process_document.txt"]
    
    # Example 1: Create Knowledge Base
    create_kb = True  # Set to True to create a new knowledge base
    
    if create_kb:
        print("=" * 60)
        print("CREATING KNOWLEDGE BASE")
        print("=" * 60)
        print(f"Name: {KB_NAME}")
        print(f"Description: {KB_DESCRIPTION}")
        print(f"Region: {REGION}")
        print("-" * 60)
        
        try:
            kb_result = create_kb_with_opensearch_serverless(
                kb_name=KB_NAME,
                kb_description=KB_DESCRIPTION,
                role_arn=ROLE_ARN,
                embedding_model_arn=EMBEDDING_MODEL_ARN,
                collection_arn=COLLECTION_ARN,
                vector_index_name=VECTOR_INDEX_NAME,
                region=REGION
            )
            
            kb_id = kb_result['knowledgeBase']['knowledgeBaseId']
            
            print("\n" + "=" * 60)
            print("✅ KNOWLEDGE BASE CREATED SUCCESSFULLY")
            print("=" * 60)
            print(f"ID: {kb_id}")
            print(f"ARN: {kb_result['knowledgeBase']['knowledgeBaseArn']}")
            print(f"Status: {kb_result['knowledgeBase']['status']}")
            print(f"Created At: {kb_result['knowledgeBase']['createdAt']}")
            
            # Save the KB ID to a file
            with open('knowledge_base_info.json', 'w') as f:
                json.dump({
                    'knowledgeBaseId': kb_id,
                    'knowledgeBaseArn': kb_result['knowledgeBase']['knowledgeBaseArn'],
                    'name': KB_NAME,
                    'createdAt': str(kb_result['knowledgeBase']['createdAt'])
                }, f, indent=2)
            
            print("\n📝 Knowledge Base info saved to: knowledge_base_info.json")
            
        except Exception as e:
            print(f"\n❌ Failed to create knowledge base: {str(e)}")
            exit(1)
    
    # Example 2: Create Data Source
    create_ds = True  # Set to True to create a data source
    
    if create_ds:
        # Use existing KB ID (replace with your actual KB ID)
        KB_ID = get_knowledge_base_by_name(KB_NAME, REGION)
        
        print("\n" + "=" * 60)
        print("CREATING DATA SOURCE")
        print("=" * 60)
        print(f"Knowledge Base ID: {KB_ID}")
        print(f"Data Source Name: {DS_NAME}")
        print(f"S3 Bucket: {S3_BUCKET_ARN}")
        print(f"Prefixes: {S3_PREFIXES}")
        print("-" * 60)
        
        try:
            ds_result = create_data_source(
                knowledge_base_id=KB_ID,
                data_source_name=DS_NAME,
                s3_bucket_arn=S3_BUCKET_ARN,
                description=DS_DESCRIPTION,
                inclusion_prefixes=S3_PREFIXES,
                chunking_strategy="HIERARCHICAL",
                max_tokens=3000,
                overlap_percentage=300,
                region=REGION
            )
            
            print("\n" + "=" * 60)
            print("✅ DATA SOURCE CREATED SUCCESSFULLY")
            print("=" * 60)
            print(f"Data Source ID: {ds_result['dataSource']['dataSourceId']}")
            print(f"Name: {ds_result['dataSource']['name']}")
            print(f"Status: {ds_result['dataSource']['status']}")
            
            ds_id = ds_result['dataSource']['dataSourceId']
            
            # Save data source info
            with open('data_source_info.json', 'w') as f:
                json.dump({
                    'dataSourceId': ds_id,
                    'knowledgeBaseId': KB_ID,
                    'name': DS_NAME,
                    's3BucketArn': S3_BUCKET_ARN,
                    'createdAt': str(ds_result['dataSource']['createdAt'])
                }, f, indent=2)
            
            print("\n📝 Data Source info saved to: data_source_info.json")
            
            # Automatically start ingestion job
            print("\n" + "=" * 60)
            print("STARTING INGESTION JOB")
            print("=" * 60)
            
            try:
                ingestion_result = start_ingestion_job(
                    knowledge_base_id=KB_ID,
                    data_source_id=ds_id,
                    description=f"Auto-sync for {DS_NAME}",
                    region=REGION
                )
                
                print("\n" + "=" * 60)
                print("✅ INGESTION JOB STARTED SUCCESSFULLY")
                print("=" * 60)
                print(f"Ingestion Job ID: {ingestion_result['ingestionJob']['ingestionJobId']}")
                print(f"Status: {ingestion_result['ingestionJob']['status']}")
                
                # Save ingestion job info
                with open('ingestion_job_info.json', 'w') as f:
                    json.dump({
                        'ingestionJobId': ingestion_result['ingestionJob']['ingestionJobId'],
                        'dataSourceId': ds_id,
                        'knowledgeBaseId': KB_ID,
                        'status': ingestion_result['ingestionJob']['status'],
                        'startedAt': str(ingestion_result['ingestionJob']['startedAt'])
                    }, f, indent=2)
                
                print("\nIngestion job info saved to: ingestion_job_info.json")
                print("\n" + "=" * 60)
                print("WORKFLOW COMPLETE")
                print("=" * 60)
                
            except Exception as e:
                print(f"\nFailed to start ingestion job: {str(e)}")
            
        except Exception as e:
            print(f"\nFailed to create data source: {str(e)}")
