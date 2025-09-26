import json
import sys
from datetime import datetime

from datetime import datetime
import json
import re

def get_validated_integer_input(prompt, default, min_val=1, max_val=2**31-1):
    while True:
        user_input = input(prompt)
        if not user_input.strip():
            return default
        try:
            value = int(user_input)
            if value < min_val:
                print(f"Error: Value must be at least {min_val}")
                continue
            if value > max_val:
                print(f"Error: Value must be less than {max_val}")
                continue
            return value
        except ValueError:
            print("Error: Please enter a valid integer")

def get_validated_project_name(prompt, default):
    while True:
        project_name = input(prompt)
        if not project_name.strip():
            return default
        if len(project_name) > 50:
            print("Error: Project name must be less than 50 characters")
            continue
        if not re.match("^[a-zA-Z0-9-_]+$", project_name):
            print("Error: Project name can only contain letters, numbers, hyphens, and underscores")
            continue
        return project_name

def get_validated_region(prompt, default):
    aws_region_pattern = r"^[a-z]{2}(-[a-z]+)+-\d+$"
    while True:
        region = input(prompt)
        if not region.strip():
            return default
        if not re.match(aws_region_pattern, region):
            print("Error: Invalid AWS region format. Please enter a valid AWS region (e.g., us-east-1)")
            continue
        return region

def get_user_config():
    """Get user configuration for the pipeline"""
    
    print("Pipeline Configuration")
    print("=" * 50)
    print("This pipeline will create AWS resources with unique names based on your project.")
    print("You can use default values or customize them for your environment.\n")
    
    print("Enter your preferred settings (press Enter for defaults):\n")
    
    print("Number of records: This determines how much synthetic data will be generated")
    print("   for testing the pipeline (more records = longer processing time)")
    num_records = get_validated_integer_input(
        "   Enter number of records (default 5000): ",
        5000
    )
    
    print("\nNumber of players: This determines how many unique players will be generated")
    print("   (affects recommendation diversity - more players = more varied recommendations)")
    num_players = get_validated_integer_input(
        "   Enter number of players (default 50): ",
        50
    )
    
    print("\nProject name: This will be used to name all AWS resources created")
    print("   (e.g., 'myproject' creates s3myproject2508134793, dynamomyproject2508134793, etc.)")
    project_name = get_validated_project_name(
        "   Enter project name (default 'recommender'): ",
        "recommender"
    )
    
    print("\nAWS Region: The region where all resources will be created")
    print("   (make sure you have proper permissions in this region)")
    region = get_validated_region(
        "   Enter AWS region (default 'us-east-1'): ",
        "us-east-1"
    )

    # Rest of the function remains the same...
    try:
        import boto3
        sts_client = boto3.client('sts', region_name=region)
        account_id = sts_client.get_caller_identity()['Account'][-4:]
        date_suffix = datetime.now().strftime("%d%m%H") + account_id
    except Exception as e:
        date_suffix = datetime.now().strftime("%d%m%H%M")
    
    config = {
        "num_records": num_records,
        "num_players": num_players,
        "project_name": project_name,
        "region": region,
        "date_suffix": date_suffix,
        "resources": {
            "s3_bucket": f"personlisationdemos3{project_name}{date_suffix}",
            "s3_tables_bucket": f"personlisationdemos3tablebucket{project_name}{date_suffix}",
            "s3_vector_bucket": f"personlisationdemos3vector{project_name}{date_suffix}",
            "s3_vector_index": f"personlisationdemoindex{project_name}{date_suffix}",
            "glue_job": f"personlisationdemo-{project_name}-glue-{date_suffix}",
            "dynamodb_table": f"personlisationdemodynamo{project_name}{date_suffix}",
            "s3_tables_db": f"personlisationdemo{project_name}db{date_suffix}",
            "s3_tables_table": f"personlisationdemo{project_name}table{date_suffix}"
        }
    }
    
    with open("pipeline_config.json", "w") as f:
        json.dump(config, f, indent=2)
    
    # Display configuration summary...
    print(f"\nConfiguration Summary:")
    print(f"Records to generate: {num_records:,}")
    print(f"Players to generate: {num_players:,}")
    print(f"Project name: {project_name}")
    print(f"AWS Region: {region}")
    print(f"Date suffix: {date_suffix}")
    print(f"\nAWS Resources to be created:")
    print(f"  S3 Bucket: {config['resources']['s3_bucket']}")
    print(f"  DynamoDB Table: {config['resources']['dynamodb_table']}")
    print(f"  S3 Table Bucket: {config['resources']['s3_tables_bucket']}")
    print(f"  S3 Vector Bucket: {config['resources']['s3_vector_bucket']}")
    print(f"  S3 Vector Index: {config['resources']['s3_vector_index']}")
    print(f"  Glue Job: {config['resources']['glue_job']}")
    print(f"  S3 Tables DB: {config['resources']['s3_tables_db']}")
    print(f"  S3 Tables Table: {config['resources']['s3_tables_table']}")
    print(f"\nConfiguration saved to: pipeline_config.json")
    
    return config


def load_config():
    """Load configuration - use existing if available"""
    try:
        with open("pipeline_config.json", "r") as f:
            config = json.load(f)
            # Check if config is recent (same day)
            from datetime import datetime
            current_date = datetime.now().strftime("%d%m")
            config_date = config.get('date_suffix', '')[:4]  # Get first 4 chars (DDMM)
            if config_date == current_date:
                return config
            else:
                # Config is old, get fresh config
                return get_user_config()
    except (FileNotFoundError, json.JSONDecodeError):
        return get_user_config()

if __name__ == "__main__":
    # Always get fresh config when run directly
    get_user_config()