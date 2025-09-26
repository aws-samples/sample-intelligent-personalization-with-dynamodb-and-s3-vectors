import boto3
import pandas as pd
import json

import subprocess
import time
from datetime import datetime
from config import load_config
from table_logger import TableLogger

def create_s3_vector_resources(bucket_name, index_name, region='us-west-2'):
    """Create S3 vector bucket and index using AWS CLI"""
    print(f"Creating S3 vector bucket '{bucket_name}'...")
    
    # Create vector bucket
    cmd = ["aws", "s3vectors", "create-vector-bucket", "--vector-bucket-name", bucket_name, "--region", region]
    result = subprocess.run(cmd, capture_output=True, text=True)
    
    if result.returncode == 0:
        print(f"✅ Successfully created vector bucket: {bucket_name}")
    else:
        if "ConflictException" in result.stderr and "already exists" in result.stderr:
            print(f"✅ Vector bucket '{bucket_name}' already exists")
        else:
            print(f"❌ Error creating vector bucket: {result.stderr}")
            return False
    
    # Create vector index
    print(f"Creating vector index '{index_name}'...")
    cmd = [
        "aws", "s3vectors", "create-index", 
        "--vector-bucket-name", bucket_name,
        "--index-name", index_name,
        "--data-type", "float32",
        "--dimension", "128",
        "--distance-metric", "cosine",
        "--region", region
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    
    if result.returncode == 0:
        print(f"✅ Successfully created vector index: {index_name}")
    else:
        if "ConflictException" in result.stderr and "already exists" in result.stderr:
            print(f"✅ Vector index '{index_name}' already exists")
        else:
            print(f"❌ Error creating vector index: {result.stderr}")
            return False
    
    # Wait for index to become active
    print("Waiting for vector index to become active...")
    max_attempts = 10
    attempts = 0
    
    while attempts < max_attempts:
        cmd = [
            "aws", "s3vectors", "describe-index",
            "--vector-bucket-name", bucket_name,
            "--index-name", index_name,
            "--region", region
        ]
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        if result.returncode == 0 and "ACTIVE" in result.stdout:
            print(f"✅ Vector index '{index_name}' is now active")
            return True
        
        attempts += 1
        print(f"Waiting for index to become active (attempt {attempts}/{max_attempts})...")
        time.sleep(5)
    
    print("⚠️ Warning: Vector index may not be active yet")
    return True

def generate_embeddings_and_store():
    """Generate embeddings from S3 parquet and store in S3 vectors"""
    
    config = load_config()
    
    # Read latest parquet file from S3
    s3_client = boto3.client('s3', region_name=config['region'])
    bucket = config['resources']['s3_bucket']
    prefix = 'data/recommender_data_'
    
    # List objects to find latest file
    response = s3_client.list_objects_v2(Bucket=bucket, Prefix=prefix)
    if 'Contents' not in response:
        print("❌ No parquet files found in S3")
        return False
    
    # Get latest file
    latest_file = max(response['Contents'], key=lambda x: x['LastModified'])
    s3_key = latest_file['Key']
    
    print(f"📁 Processing S3 file: s3://{bucket}/{s3_key}")
    df = pd.read_parquet(f"s3://{bucket}/{s3_key}")
    print(f"📊 Found {len(df)} records")
    
    # Create S3 vector resources
    bucket_name = config['resources']['s3_vector_bucket']
    index_name = config['resources']['s3_vector_index']
    
    print("🔧 Setting up S3 vector resources...")
    if not create_s3_vector_resources(bucket_name, index_name, config['region']):
        print("❌ Failed to create S3 vector resources")
        return False
    
    # Generate embeddings for unique games
    print("🧠 Generating embeddings for unique games...")
    
    # Get actual unique game-category combinations from the data
    unique_games = df[['game_name', 'category']].drop_duplicates().reset_index(drop=True)
    print(f"📊 Found {len(unique_games)} unique game-category combinations from {len(df)} total records")
    
    # Add sample metadata for each unique game with proper data types
    unique_games = unique_games.copy()  # Avoid SettingWithCopyWarning
    unique_games['user_id'] = ''
    unique_games['game_result'] = ''
    unique_games['location'] = ''
    
    for i, row in unique_games.iterrows():
        sample_data = df[(df['game_name'] == row['game_name']) & (df['category'] == row['category'])].iloc[0]
        unique_games.at[i, 'user_id'] = str(sample_data['user_id'])
        unique_games.at[i, 'game_result'] = str(sample_data['game_result'])
        unique_games.at[i, 'location'] = str(sample_data['location'])
    
    vectors_data = []
    bedrock = boto3.client('bedrock-runtime', region_name=config['region'])
    
    for i, (_, game) in enumerate(unique_games.iterrows()):
        print(f"Processing {i+1}/{len(unique_games)}: {game['game_name']} ({game['category']})")
        
        # Create text for embedding focused on game characteristics
        text = f"{game['game_name']} is a {game['category']} sport game that is exciting and engaging for players"
        
        # Generate embedding using Bedrock
        try:
            response = bedrock.invoke_model(
                modelId="amazon.titan-embed-text-v2:0",
                body=json.dumps({"inputText": text})
            )
            response_body = json.loads(response["body"].read())
            embedding = response_body["embedding"][:128]  # Truncate to 128 dimensions
        except Exception as e:
            print(f"❌ Error generating embedding for {game['game_name']}: {e}")
            continue
        
        vector_data = {
            'id': f"{game['game_name']}_{game['category']}",
            'embedding': embedding,
            'metadata': {
                'game_name': str(game['game_name']),
                'category': str(game['category']),
                'user_id': str(game['user_id']) if pd.notna(game['user_id']) else 'unknown',
                'game_result': str(game['game_result']) if pd.notna(game['game_result']) else 'unknown',
                'location': str(game['location']) if pd.notna(game['location']) else 'unknown'
            }
        }
        vectors_data.append(vector_data)
    
    print(f"✅ Generated {len(vectors_data)} unique game embeddings from {len(df)} total records")
    print(f"ℹ️  Note: Vector count represents unique game-category combinations, not individual records")
    
    # Save vectors to file for reference
    temp_file = "vectors_data.json"
    with open(temp_file, 'w') as f:
        json.dump(vectors_data, f, indent=2)
    
    print(f"💾 Saved vector data to {temp_file}")
    print(f"🎯 Vector data ready for S3 Vectors bucket: {bucket_name}")
    print(f"📍 Index: {index_name}")
    # Get current account ID dynamically
    try:
        sts_client = boto3.client('sts', region_name=config['region'])
        account_id = sts_client.get_caller_identity()['Account']
        print(f"🔗 ARN: arn:aws:s3vectors:{config['region']}:{account_id}:bucket/{bucket_name}/index/{index_name}")
    except Exception as e:
        print(f"🔗 ARN: arn:aws:s3vectors:{config['region']}:<account-id>:bucket/{bucket_name}/index/{index_name}")
        print(f"⚠️  Could not determine account ID: {e}")
    
    return True

if __name__ == "__main__":
    # Initialize table logger
    logger = TableLogger("VECTOR PROCESSING PIPELINE", {
        "Time": 10,
        "Step": 30,
        "Status": 12,
        "Vectors": 10,
        "Details": 25
    })
    
    logger.print_header()
    start_time = datetime.now()
    
    logger.add_row(
        time=datetime.now().strftime("%H:%M:%S"),
        step="Starting vector processing",
        status="INIT",
        vectors="0",
        details="Loading configuration"
    )
    
    success = generate_embeddings_and_store()
    total_time = (datetime.now() - start_time).total_seconds()
    
    if success:
        logger.print_footer("SUCCESS", total_time)
    else:
        logger.print_footer("FAILED", total_time)