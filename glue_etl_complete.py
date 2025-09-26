import boto3
import time
import json
from datetime import datetime
from config import load_config

# Embedded Glue ETL script template
GLUE_ETL_SCRIPT = '''import sys
from awsglue.transforms import *
from awsglue.utils import getResolvedOptions
from pyspark.context import SparkContext
from awsglue.context import GlueContext
from awsglue.job import Job
from pyspark.sql import SparkSession

args = getResolvedOptions(sys.argv, ['JOB_NAME'])

spark = SparkSession.builder.appName("betting-production") \\
    .config("spark.sql.extensions", "org.apache.iceberg.spark.extensions.IcebergSparkSessionExtensions") \\
    .config("spark.sql.defaultCatalog", "s3_rest_catalog") \\
    .config("spark.sql.catalog.s3_rest_catalog", "org.apache.iceberg.spark.SparkCatalog") \\
    .config("spark.sql.catalog.s3_rest_catalog.type", "rest") \\
    .config("spark.sql.catalog.s3_rest_catalog.uri", "https://s3tables.{region}.amazonaws.com/iceberg") \\
    .config("spark.sql.catalog.s3_rest_catalog.warehouse", "arn:aws:s3tables:{region}:{account}:bucket/{s3tables_bucket}") \\
    .config("spark.sql.catalog.s3_rest_catalog.rest.sigv4-enabled", "true") \\
    .config("spark.sql.catalog.s3_rest_catalog.rest.signing-name", "s3tables") \\
    .config("spark.sql.catalog.s3_rest_catalog.rest.signing-region", "{region}") \\
    .config('spark.sql.catalog.s3_rest_catalog.io-impl','org.apache.iceberg.aws.s3.S3FileIO') \\
    .config('spark.sql.catalog.s3_rest_catalog.rest-metrics-reporting-enabled','false') \\
    .config("spark.sql.catalog.s3_rest_catalog.cache-enabled", "false") \\
    .getOrCreate()

glueContext = GlueContext(spark.sparkContext)
job = Job(glueContext)
job.init(args['JOB_NAME'], args)

data_path = "s3://{data_bucket}/data/recommender_data_*.parquet"
df = spark.read.parquet(data_path)

spark.sql("CREATE NAMESPACE IF NOT EXISTS s3_rest_catalog.{database}")
spark.sql("DROP TABLE IF EXISTS s3_rest_catalog.{database}.{table}")

spark.sql("""
    CREATE TABLE IF NOT EXISTS s3_rest_catalog.{database}.{table} (
    user_id STRING, game_name STRING, category STRING, game_result STRING,
    favorite_sport STRING, rating BIGINT, timestamp STRING, session_id STRING,
    location STRING, deposit_amount DOUBLE, amount_won DOUBLE, amount_lost DOUBLE,
    duration_seconds BIGINT, credit_card_number STRING, phone_number STRING, address STRING
    ) USING ICEBERG
""")

df.write.mode("append").insertInto("s3_rest_catalog.{database}.{table}")
job.commit()
'''

def log_with_timestamp(message):
    timestamp = datetime.now().strftime("%H:%M:%S")
    print(f"[{timestamp}] {message}")

def write_step_status(step_name):
    """Write current step to temp file"""
    try:
        with open('temppipelinestatusconfig.txt', 'w') as f:
            f.write(step_name)
    except Exception as e:
        print(f"Warning: Could not write step status: {e}")

def create_and_run_glue_job():
    """Combined function to create and run Glue job"""
    start_time = time.time()
    config = load_config()
    
    log_with_timestamp("Starting combined Glue ETL process")
    
    # Initialize clients
    glue_client = boto3.client('glue', region_name=config['region'])
    s3_client = boto3.client('s3', region_name=config['region'])
    sts_client = boto3.client('sts', region_name=config['region'])
    
    # Get resources
    script_bucket = config['resources']['s3_bucket']
    s3tables_bucket = config['resources'].get('s3_tables_bucket', f"s3{config['project_name']}{config['date_suffix']}")
    account_id = sts_client.get_caller_identity()['Account']
    job_name = config['resources']['glue_job']
    
    # Create customized script
    log_with_timestamp("Creating customized Glue ETL script")
    script_content = GLUE_ETL_SCRIPT.format(
        region=config['region'],
        account=account_id,
        s3tables_bucket=s3tables_bucket,
        data_bucket=script_bucket,
        database=config['resources']['s3_tables_db'],
        table=config['resources']['s3_tables_table']
    )
    
    # Write and upload script
    script_file = "temp_glue_script.py"
    with open(script_file, 'w') as f:
        f.write(script_content)
    
    script_key = 'scripts/glue_etl_recommender.py'
    s3_client.upload_file(script_file, script_bucket, script_key)
    log_with_timestamp(f"Script uploaded to s3://{script_bucket}/{script_key}")
    
    # Use consistent role naming - always use the new pattern
    iam_role = f'arn:aws:iam::{account_id}:role/personlisationdemo{config["project_name"]}-glue-role'
    log_with_timestamp(f"Using IAM role: {iam_role}")
    
    # Verify role exists and create if missing
    iam_client = boto3.client('iam', region_name=config['region'])
    role_name = f'personlisationdemo{config["project_name"]}-glue-role'
    
    try:
        iam_client.get_role(RoleName=role_name)
        log_with_timestamp(f"Role {role_name} exists")
    except:
        log_with_timestamp(f"Role {role_name} not found, creating it...")
        # Create the role if it doesn't exist
        trust_policy = {
            "Version": "2012-10-17",
            "Statement": [{
                "Effect": "Allow",
                "Principal": {"Service": "glue.amazonaws.com"},
                "Action": "sts:AssumeRole"
            }]
        }
        
        try:
            iam_client.create_role(
                RoleName=role_name,
                AssumeRolePolicyDocument=json.dumps(trust_policy)
            )
            iam_client.attach_role_policy(
                RoleName=role_name,
                PolicyArn='arn:aws:iam::aws:policy/service-role/AWSGlueServiceRole'
            )
            iam_client.attach_role_policy(
                RoleName=role_name,
                PolicyArn='arn:aws:iam::aws:policy/AmazonS3FullAccess'
            )
            log_with_timestamp(f"Created role {role_name}")
        except Exception as create_error:
            log_with_timestamp(f"Failed to create role: {create_error}")
            return False
    
    # Create Glue job
    log_with_timestamp(f"Creating Glue job: {job_name}")
    
    try:
        glue_client.create_job(
            Name=job_name,
            Role=iam_role,
            Command={
                'Name': 'glueetl',
                'ScriptLocation': f's3://{script_bucket}/{script_key}',
                'PythonVersion': '3'
            },
            DefaultArguments={
                '--enable-metrics': '',
                '--enable-continuous-cloudwatch-log': 'true',
                '--job-language': 'python',
                '--TempDir': f's3://{script_bucket}/temp/',
                '--enable-glue-datacatalog': 'true'
            },
            MaxRetries=0,
            Timeout=60,
            GlueVersion='5.0',
            NumberOfWorkers=2,
            WorkerType='G.1X'
        )
        log_with_timestamp("Glue job created successfully")
    except Exception as e:
        if "already exists" in str(e):
            log_with_timestamp("Glue job already exists, proceeding to run")
        else:
            log_with_timestamp(f"Error creating job: {e}")
            return False
    
    # Run the job
    log_with_timestamp("Starting Glue job execution")
    response = glue_client.start_job_run(JobName=job_name)
    job_run_id = response['JobRunId']
    
    # Monitor job
    write_step_status('Glue ETL Processing')
    while True:
        status_response = glue_client.get_job_run(JobName=job_name, RunId=job_run_id)
        status = status_response['JobRun']['JobRunState']
        elapsed = time.time() - start_time
        
        log_with_timestamp(f"Job status: {status} (elapsed: {elapsed:.0f}s)")
        
        if status in ['SUCCEEDED', 'FAILED', 'STOPPED']:
            # Print error details if failed
            if status == 'FAILED':
                error_message = status_response['JobRun'].get('ErrorMessage', 'No error message available')
                log_with_timestamp(f"ERROR DETAILS: {error_message}")
                
                # Try to get CloudWatch logs
                try:
                    log_group = f"/aws-glue/jobs/logs-v2"
                    log_stream = f"{job_name}/{job_run_id}"
                    log_with_timestamp(f"Check CloudWatch logs: {log_group}/{log_stream}")
                except:
                    pass
            else:
                # Update status when job completes successfully
                write_step_status('Glue ETL Processing Complete')
            break
        time.sleep(10)
    
    total_time = time.time() - start_time
    if status == 'SUCCEEDED':
        log_with_timestamp(f"SUCCESS: Glue job completed in {total_time:.2f} seconds")
        write_step_status('Pipeline Complete')
        return True
    else:
        log_with_timestamp(f"FAILURE: Job {status} after {total_time:.2f} seconds")
        write_step_status('Glue ETL Processing Failed')
        return False

if __name__ == "__main__":
    success = create_and_run_glue_job()
    if not success:
        exit(1)