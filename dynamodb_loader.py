import boto3
import pandas as pd
from decimal import Decimal
import json
from datetime import datetime
from config import load_config
from table_logger import TableLogger

def load_to_dynamodb(config):
    """Load data from S3 parquet to DynamoDB"""
    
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
    
    print(f"Reading parquet from S3: s3://{bucket}/{s3_key}")
    df = pd.read_parquet(f"s3://{bucket}/{s3_key}")
    print(f"Found {len(df)} records to load")
    
    print("Connecting to DynamoDB...")
    dynamodb = boto3.resource('dynamodb', region_name=config['region'])
    table = dynamodb.Table(config['resources']['dynamodb_table'])
    
    print("Starting batch insert to DynamoDB...")
    count = 0
    with table.batch_writer() as batch:
        for _, row in df.iterrows():
            count += 1
            if count % 100 == 0:
                print(f"Processed {count}/{len(df)} records")
            item = {}
            for col, val in row.items():
                if pd.isna(val):
                    continue
                elif isinstance(val, float):
                    item[col] = Decimal(str(val))
                else:
                    item[col] = str(val)
            
            # Add composite key with unique suffix to avoid duplicates
            import time
            unique_suffix = str(int(time.time() * 1000000))[-6:]  # Last 6 digits of microseconds
            item['pk'] = f"{item['user_id']}#{item.get('game_name', 'unknown')}"
            item['sk'] = f"{item['timestamp']}#{unique_suffix}"
            
            batch.put_item(Item=item)
    
    print(f"✅ Successfully loaded {len(df)} records to DynamoDB table: {config['resources']['dynamodb_table']}")
    return True

def create_dynamodb_table(config):
    """Create DynamoDB table if it doesn't exist"""
    dynamodb = boto3.client('dynamodb', region_name=config['region'])
    table_name = config['resources']['dynamodb_table']
    
    try:
        dynamodb.create_table(
            TableName=table_name,
            KeySchema=[
                {'AttributeName': 'pk', 'KeyType': 'HASH'},
                {'AttributeName': 'sk', 'KeyType': 'RANGE'}
            ],
            AttributeDefinitions=[
                {'AttributeName': 'pk', 'AttributeType': 'S'},
                {'AttributeName': 'sk', 'AttributeType': 'S'}
            ],
            BillingMode='PAY_PER_REQUEST'
        )
        print(f"Created DynamoDB table: {table_name}")
        
        # Wait for table to become active
        waiter = dynamodb.get_waiter('table_exists')
        waiter.wait(TableName=table_name)
        print("Table is now active")
        
    except dynamodb.exceptions.ResourceInUseException:
        print(f"DynamoDB table {table_name} already exists")

if __name__ == "__main__":
    config = load_config()
    
    # Initialize table logger
    logger = TableLogger("DYNAMODB LOADING PIPELINE", {
        "Time": 10,
        "Step": 30,
        "Status": 12,
        "Records": 10,
        "Details": 25
    })
    
    logger.print_header()
    start_time = datetime.now()
    
    # Step 1: Create table
    logger.add_row(
        time=datetime.now().strftime("%H:%M:%S"),
        step="Creating DynamoDB table",
        status="RUNNING",
        records="0",
        details=config['resources']['dynamodb_table']
    )
    
    create_dynamodb_table(config)
    
    logger.add_row(
        time=datetime.now().strftime("%H:%M:%S"),
        step="Table ready",
        status="SUCCESS",
        records="0",
        details="Table active"
    )
    
    # Step 2: Load data
    logger.add_row(
        time=datetime.now().strftime("%H:%M:%S"),
        step="Loading data to DynamoDB",
        status="RUNNING",
        records="0",
        details="Reading from S3"
    )
    
    success = load_to_dynamodb(config)
    total_time = (datetime.now() - start_time).total_seconds()
    
    if success:
        logger.print_footer("SUCCESS", total_time)
    else:
        logger.print_footer("FAILED", total_time)