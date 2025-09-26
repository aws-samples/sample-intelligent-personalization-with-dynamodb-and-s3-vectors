#!/usr/bin/env python3
"""Create IAM role for Glue job"""

import boto3
import json
from config import load_config

def create_glue_role():
    """Create IAM role for Glue job with proper permissions"""
    
    config = load_config()
    iam_client = boto3.client('iam', region_name=config['region'])
    
    role_name = f"personlisationdemo{config['project_name']}-glue-role"
    
    # Trust policy for Glue service
    trust_policy = {
        "Version": "2012-10-17",
        "Statement": [
            {
                "Effect": "Allow",
                "Principal": {
                    "Service": "glue.amazonaws.com"
                },
                "Action": "sts:AssumeRole"
            }
        ]
    }
    
    try:
        # Create role
        print(f"Creating IAM role: {role_name}")
        iam_client.create_role(
            RoleName=role_name,
            AssumeRolePolicyDocument=json.dumps(trust_policy),
            Description=f"Glue service role for {config['project_name']} project"
        )
        
        # Attach AWS managed policy for Glue
        iam_client.attach_role_policy(
            RoleName=role_name,
            PolicyArn='arn:aws:iam::aws:policy/service-role/AWSGlueServiceRole'
        )
        
        # Attach S3 access policy
        iam_client.attach_role_policy(
            RoleName=role_name,
            PolicyArn='arn:aws:iam::aws:policy/AmazonS3FullAccess'
        )
        
        # Get current account ID and S3 Tables bucket from config
        sts_client = boto3.client('sts', region_name=config['region'])
        account_id = sts_client.get_caller_identity()['Account']
        s3_tables_bucket = config['resources']['s3_tables_bucket']
        
        # Create S3 Tables policy with dynamic bucket ARN
        s3tables_policy = {
            "Version": "2012-10-17",
            "Statement": [
                {
                    "Effect": "Allow",
                    "Action": [
                        "s3tables:*"
                    ],
                    "Resource": [
                        "*",
                        f"arn:aws:s3tables:{config['region']}:{account_id}:bucket/{s3_tables_bucket}",
                        f"arn:aws:s3tables:{config['region']}:{account_id}:bucket/{s3_tables_bucket}/*"
                    ]
                }
            ]
        }
        
        # Attach S3 Tables policy
        iam_client.put_role_policy(
            RoleName=role_name,
            PolicyName="S3TablesAccess",
            PolicyDocument=json.dumps(s3tables_policy)
        )
        
        print(f"✅ Created IAM role: {role_name}")
        print(f"🔗 Role ARN: arn:aws:iam::{account_id}:role/{role_name}")
        print(f"🪣 S3 Tables bucket: {s3_tables_bucket}")
        return True
        
    except Exception as e:
        if "already exists" in str(e):
            print(f"✅ IAM role {role_name} already exists")
            # Still update the S3 Tables policy for existing role
            try:
                sts_client = boto3.client('sts', region_name=config['region'])
                account_id = sts_client.get_caller_identity()['Account']
                s3_tables_bucket = config['resources']['s3_tables_bucket']
                
                s3tables_policy = {
                    "Version": "2012-10-17",
                    "Statement": [
                        {
                            "Effect": "Allow",
                            "Action": ["s3tables:*"],
                            "Resource": [
                                "*",
                                f"arn:aws:s3tables:{config['region']}:{account_id}:bucket/{s3_tables_bucket}",
                                f"arn:aws:s3tables:{config['region']}:{account_id}:bucket/{s3_tables_bucket}/*"
                            ]
                        }
                    ]
                }
                
                iam_client.put_role_policy(
                    RoleName=role_name,
                    PolicyName="S3TablesAccess",
                    PolicyDocument=json.dumps(s3tables_policy)
                )
                print(f"🔄 Updated S3 Tables policy for bucket: {s3_tables_bucket}")
            except Exception as update_error:
                print(f"⚠️ Could not update S3 Tables policy: {update_error}")
            return True
        else:
            print(f"❌ Error creating IAM role: {e}")
            return False

if __name__ == "__main__":
    create_glue_role()