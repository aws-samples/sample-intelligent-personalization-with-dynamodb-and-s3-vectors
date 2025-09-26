#!/usr/bin/env python3
import boto3
import json
import sys
from datetime import datetime

def print_status(message, status="INFO"):
    """Print formatted status message"""
    timestamp = datetime.now().strftime("%H:%M:%S")
    symbols = {"INFO": "ℹ️", "SUCCESS": "✅", "ERROR": "❌", "WARNING": "⚠️"}
    print(f"{symbols.get(status, 'ℹ️')} [{timestamp}] {message}")

def create_s3tables_bucket():
    """Create S3 Tables bucket from pipeline configuration"""
    try:
        # Load configuration
        with open('pipeline_config.json', 'r') as f:
            config = json.load(f)
        

        
        project_name = config['project_name']
        date_suffix = config['date_suffix']
        
        # Generate S3 Tables bucket name
        s3tables_bucket_name = config['resources']['s3_tables_bucket']
        
        print_status("Starting S3 Tables bucket setup process")
        
        print_status(f"Creating new bucket: {s3tables_bucket_name}")
        
        # Initialize S3 Tables client with region from config
        region = config.get('region', 'us-west-2')
        s3tables = boto3.client('s3tables', region_name=region)
        print_status(f"Using region: {region}")
        
        # Check if bucket already exists
        try:
            response = s3tables.list_table_buckets()
            existing_buckets = [bucket['name'] for bucket in response['tableBuckets']]
            
            if s3tables_bucket_name in existing_buckets:
                print_status(f"S3 Tables bucket '{s3tables_bucket_name}' already exists", "SUCCESS")
                
                # Update config with existing bucket
                if 's3_tables_bucket' not in config['resources']:
                    config['resources']['s3_tables_bucket'] = s3tables_bucket_name
                    with open('pipeline_config.json', 'w') as f:
                        json.dump(config, f, indent=2)
                    print_status("Updated configuration with existing bucket name")
                
                return True
                
        except Exception as e:
            print_status(f"Error checking existing buckets: {e}", "ERROR")
            return False
        
        # Check bucket limit (max 10)
        if len(existing_buckets) >= 10:
            print_status(f"S3 Tables bucket limit reached ({len(existing_buckets)}/10)", "WARNING")
            print("\nExisting buckets:")
            for i, bucket in enumerate(existing_buckets, 1):
                print(f"  {i}. {bucket}")
            
            print("\nOptions:")
            print("1. Use existing bucket (recommended)")
            print("2. Exit and manually delete buckets")
            
            # Check if running from web UI (input file exists and not in CLI mode)
            if sys.stdin.isatty():  # Running in CLI mode
                choice = input("\nChoose option (1 or 2): ").strip()
            else:
                try:
                    with open('s3tables_choice.txt', 'r') as f:
                        choice = f.read().strip()
                    print_status(f"Using web UI choice: {choice}")
                except FileNotFoundError:
                    choice = input("\nChoose option (1 or 2): ").strip()
            
            if choice == '1':
                return use_existing_bucket(config)
            else:
                print_status("Please delete some existing buckets first", "ERROR")
                return False
        
        # Create the S3 Tables bucket
        print_status(f"Creating S3 Tables bucket: {s3tables_bucket_name}")
        
        try:
            s3tables.create_table_bucket(name=s3tables_bucket_name)
            print_status(f"Successfully created S3 Tables bucket: {s3tables_bucket_name}", "SUCCESS")
            
            # Update configuration
            config['resources']['s3_tables_bucket'] = s3tables_bucket_name
            with open('pipeline_config.json', 'w') as f:
                json.dump(config, f, indent=2)
            
            print_status("Updated pipeline configuration with new bucket name", "SUCCESS")
            
            # Verify creation
            response = s3tables.list_table_buckets()
            new_buckets = [bucket['name'] for bucket in response['tableBuckets']]
            
            if s3tables_bucket_name in new_buckets:
                print_status("Bucket creation verified successfully", "SUCCESS")
                return True
            else:
                print_status("Bucket creation could not be verified", "WARNING")
                return False
                
        except Exception as e:
            print_status(f"Failed to create S3 Tables bucket: {e}", "ERROR")
            return False
            
    except FileNotFoundError:
        print_status("pipeline_config.json not found. Run config.py first.", "ERROR")
        return False
    except Exception as e:
        print_status(f"Unexpected error: {e}", "ERROR")
        return False

def use_existing_bucket(config):
    """Use existing S3 Tables bucket"""
    try:
        region = config.get('region', 'us-west-2')
        s3tables = boto3.client('s3tables', region_name=region)
        
        # List existing buckets
        response = s3tables.list_table_buckets()
        buckets = response['tableBuckets']
        
        if not buckets:
            print_status("No existing buckets found. Creating new one.", "WARNING")
            return False
        
        print("\nExisting S3 Tables buckets:")
        for i, bucket in enumerate(buckets, 1):
            print(f"{i}. {bucket['name']}")
        
        # Check if running from web UI (bucket selection file exists and not in CLI mode)
        if sys.stdin.isatty():  # Running in CLI mode
            choice = input(f"\nSelect bucket (1-{len(buckets)}): ").strip()
        else:
            try:
                with open('s3tables_bucket_choice.txt', 'r') as f:
                    choice = f.read().strip()
                print_status(f"Using web UI bucket choice: {choice}")
            except FileNotFoundError:
                choice = input(f"\nSelect bucket (1-{len(buckets)}): ").strip()
        
        try:
            bucket_idx = int(choice) - 1
            selected_bucket = buckets[bucket_idx]['name']
            
            # Update config
            config['resources']['s3_tables_bucket'] = selected_bucket
            with open('pipeline_config.json', 'w') as f:
                json.dump(config, f, indent=2)
            
            print_status(f"Using existing bucket: {selected_bucket}", "SUCCESS")
            return True
            
        except (ValueError, IndexError):
            print_status("Invalid selection. Creating new bucket.", "WARNING")
            return False
            
    except Exception as e:
        print_status(f"Error listing buckets: {e}", "ERROR")
        return False

if __name__ == "__main__":
    success = create_s3tables_bucket()
    sys.exit(0 if success else 1)