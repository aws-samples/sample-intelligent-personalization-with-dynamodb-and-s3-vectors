#!/usr/bin/env python3
"""
Cleanup script to remove all AWS resources created by the pipeline
"""

import json
import boto3
import time

def confirm_deletion(resource_type, resource_name):
    """Ask for double confirmation before deleting a resource"""
    print(f"\n⚠️  About to delete {resource_type}: {resource_name}")
    confirm = input(f"Type 'delete' to confirm deletion of {resource_name}: ").strip()
    return confirm == 'delete'

def cleanup_resources():
    """Clean up all AWS resources created by the pipeline"""
    try:
        with open('pipeline_config.json', 'r') as f:
            config = json.load(f)
    except:
        print("❌ No pipeline config found")
        return False
    
    region = config['region']

    print("🧹 Starting cleanup of AWS resources...")
    print("⚠️  Each resource will require individual confirmation")
    
    # Initialize clients
    s3_client = boto3.client('s3', region_name=region)
    dynamodb_client = boto3.client('dynamodb', region_name=region)
    s3vectors_client = boto3.client('s3vectors', region_name=region)
    glue_client = boto3.client('glue', region_name=region)
    iam_client = boto3.client('iam', region_name=region)
    s3tables_client = boto3.client('s3tables', region_name=region)
    
    success_count = 0
    total_resources = 9
    
    # 1. Delete S3 Vector Index
    try:
        if confirm_deletion("S3 Vector Index", config['resources']['s3_vector_index']):
            s3vectors_client.delete_index(
                vectorBucketName=config['resources']['s3_vector_bucket'],
                indexName=config['resources']['s3_vector_index']
            )
            print(f"✅ Deleted S3 Vector Index: {config['resources']['s3_vector_index']}")
            success_count += 1
        else:
            print(f"❌ Skipped S3 Vector Index: {config['resources']['s3_vector_index']}")
    except Exception as e:
        print(f"⚠️ S3 Vector Index cleanup: {e}")
    
    # 2. Delete S3 Tables
    try:
        # Delete S3Table
        if confirm_deletion("S3 Table", config['resources']['s3_tables_table']):
            s3tables_client.delete_table(
                tableBucketARN=f"arn:aws:s3tables:us-east-1:{boto3.client('sts').get_caller_identity()['Account']}:bucket/{config['resources']['s3_tables_bucket']}",
                namespace=config['resources']['s3_tables_db'],
                name=config['resources']['s3_tables_table']
            )
            print(f"✅ Deleted S3 Table: {config['resources']['s3_tables_table']}")
            success_count += 1
        else:
            print(f"❌ Skipped S3 Table: {config['resources']['s3_tables_table']}")

        # Delete S3Table DB (namespace)
        if confirm_deletion("S3 Tables DB", config['resources']['s3_tables_db']):
            s3tables_client.delete_namespace(
                tableBucketARN=f"arn:aws:s3tables:us-east-1:{boto3.client('sts').get_caller_identity()['Account']}:bucket/{config['resources']['s3_tables_bucket']}",
                namespace=config['resources']['s3_tables_db']
            )
            print(f"✅ Deleted S3 Tables DB: {config['resources']['s3_tables_db']}")
            success_count += 1
        else:
            print(f"❌ Skipped S3 Tables DB: {config['resources']['s3_tables_db']}")            

    except Exception as e:
        print(f"⚠️ S3 Tables cleanup: {e}")
    
    # 3. Delete DynamoDB Table
    try:
        if confirm_deletion("DynamoDB Table", config['resources']['dynamodb_table']):
            dynamodb_client.delete_table(TableName=config['resources']['dynamodb_table'])
            print(f"✅ Deleted DynamoDB Table: {config['resources']['dynamodb_table']}")
            success_count += 1
        else:
            print(f"❌ Skipped DynamoDB Table: {config['resources']['dynamodb_table']}")
    except Exception as e:
        print(f"⚠️ DynamoDB cleanup: {e}")
    
    # 4. Empty and Delete S3 Buckets
    try:
        if confirm_deletion("S3 Bucket", config['resources']['s3_bucket']):
            # Empty main bucket
            objects = s3_client.list_objects_v2(Bucket=config['resources']['s3_bucket'])
            if 'Contents' in objects:
                delete_keys = [{'Key': obj['Key']} for obj in objects['Contents']]
                s3_client.delete_objects(Bucket=config['resources']['s3_bucket'], Delete={'Objects': delete_keys})
            
            s3_client.delete_bucket(Bucket=config['resources']['s3_bucket'])
            print(f"✅ Deleted S3 Bucket: {config['resources']['s3_bucket']}")
            success_count += 1
        else:
            print(f"❌ Skipped S3 Bucket: {config['resources']['s3_bucket']}")
        
        # Delete S3 Vector Bucket
        if confirm_deletion("S3 Vector Bucket", config['resources']['s3_vector_bucket']):
            s3vectors_client.delete_vector_bucket(
                vectorBucketName=f"{config['resources']['s3_vector_bucket']}"
            )
            print(f"✅ Deleted S3 Vector Bucket: {config['resources']['s3_vector_bucket']}")
            success_count += 1
        else:
            print(f"❌ Skipped S3 Vector Bucket: {config['resources']['s3_vector_bucket']}")

        # Delete S3TableBucket
        if confirm_deletion("S3 Table Bucket", config['resources']['s3_tables_bucket']):
            s3tables_client.delete_table_bucket(
                tableBucketARN=f"arn:aws:s3tables:us-east-1:{boto3.client('sts').get_caller_identity()['Account']}:bucket/{config['resources']['s3_tables_bucket']}"
            )
            print(f"✅ Deleted S3 Table Bucket: {config['resources']['s3_tables_bucket']}")
            success_count += 1
        else:
            print(f"❌ Skipped S3 Table Bucket: {config['resources']['s3_tables_bucket']}")         
    except Exception as e:
        print(f"⚠️ S3 Buckets cleanup: {e}")
    
    # 5. Delete Glue Job
    try:
        if confirm_deletion("Glue Job", config['resources']['glue_job']):
            glue_client.delete_job(JobName=config['resources']['glue_job'])
            print(f"✅ Deleted Glue Job: {config['resources']['glue_job']}")
            success_count += 1
        else:
            print(f"❌ Skipped Glue Job: {config['resources']['glue_job']}")
    except Exception as e:
        print(f"⚠️ Glue Job cleanup: {e}")
    
    # 6. Delete IAM Roles
    try:
        # Delete Glue role
        glue_role = f"personlisationdemo{config['project_name']}-glue-role"
        if confirm_deletion("Glue IAM Role", glue_role):
            iam_client.detach_role_policy(RoleName=glue_role, PolicyArn='arn:aws:iam::aws:policy/service-role/AWSGlueServiceRole')
            iam_client.detach_role_policy(RoleName=glue_role, PolicyArn='arn:aws:iam::aws:policy/AmazonS3FullAccess')
            iam_client.delete_role_policy(RoleName=glue_role, PolicyName='S3TablesAccess')
            iam_client.delete_role(RoleName=glue_role)
            print(f"✅ Deleted Glue IAM Role: {glue_role}")
            success_count += 1
        else:
            print(f"❌ Skipped Glue IAM Role: {glue_role}")
        

    except Exception as e:
        print(f"⚠️ IAM Roles cleanup: {e}")
    
    print(f"\n🧹 Cleanup completed: {success_count}/{total_resources} resources cleaned")
    
    if success_count == total_resources:
        print("✅ All resources cleaned successfully!")
        return True
    else:
        print("⚠️ Some resources may require manual cleanup")
        return False

if __name__ == "__main__":
    cleanup_resources()