#!/usr/bin/env python3
import subprocess
import sys
import time
from datetime import datetime

def print_header(title):
    """Print formatted header"""
    print("\n" + "=" * 80)
    print(f" {title} ".center(80, "="))
    print("=" * 80)

def print_step(step_num, total_steps, description):
    """Print step progress"""
    timestamp = datetime.now().strftime("%H:%M:%S")
    print(f"\n🚀 [{timestamp}] Step {step_num}/{total_steps}: {description}")
    print("-" * 60)

def print_success(message):
    """Print success message"""
    timestamp = datetime.now().strftime("%H:%M:%S")
    print(f"✅ [{timestamp}] {message}")

def print_error(message):
    """Print error message"""
    timestamp = datetime.now().strftime("%H:%M:%S")
    print(f"❌ [{timestamp}] {message}")

def print_info(message):
    """Print info message"""
    timestamp = datetime.now().strftime("%H:%M:%S")
    print(f"ℹ️  [{timestamp}] {message}")

def run_command(command, description, step_num=None, total_steps=None):
    """Run command with real-time output"""
    if step_num and total_steps:
        print_step(step_num, total_steps, description)
    else:
        print_header(description)
    
    print_info(f"Executing: {command}")
    
    start_time = time.time()
    
    # Run with real-time output
    process = subprocess.Popen(
        command, 
        shell=True, 
        stdout=subprocess.PIPE, 
        stderr=subprocess.STDOUT,
        universal_newlines=True,
        bufsize=1
    )
    
    # Print output in real-time
    for line in iter(process.stdout.readline, ''):
        print(f"  {line.rstrip()}")
    
    process.wait()
    end_time = time.time()
    duration = end_time - start_time
    
    if process.returncode == 0:
        print_success(f"Completed in {duration:.2f} seconds")
        return True
    else:
        print_error(f"Failed after {duration:.2f} seconds (exit code: {process.returncode})")
        return False

def main():
    """Run complete integration pipeline with enhanced logging"""
    pipeline_start = time.time()
    total_steps = 6
    
    print_header("PRODUCTION RECOMMENDER PIPELINE")
    
    # Step 0: Get user configuration
    print("\n" + "=" * 80)
    print(" STEP 0: PIPELINE CONFIGURATION ".center(80, "="))
    print("=" * 80)
    print("\n📝 Please configure your pipeline settings...\n")
    
    # Run config.py interactively
    print_info("Running configuration setup...")
    result = subprocess.run(["python3", "config.py"], cwd=".")
    if result.returncode != 0:
        print_error("Pipeline failed at configuration step")
        sys.exit(1)
    print_success("Configuration completed successfully")
    
    print("\n✅ Configuration complete! Starting pipeline execution...\n")
    
    print_info("Starting end-to-end data pipeline for recommender system")
    print_info("Pipeline includes: Data Generation → DynamoDB → S3 Vectors → S3 Tables")
    
    try:
        # Step 1: Generate recommender data  
        if not run_command("python3 data_generator.py", 
                          "Generating recommender data and uploading to S3", 1, total_steps):
            print_error("Pipeline failed at data generation step")
            sys.exit(1)
        
        # Step 2: Load to DynamoDB
        if not run_command("python3 dynamodb_loader.py", 
                          "Loading data to DynamoDB table", 2, total_steps):
            print_error("Pipeline failed at DynamoDB loading step")
            sys.exit(1)
        
        # Step 3: Generate embeddings and setup S3 vectors
        if not run_command("python3 fixed_vector_storage.py", 
                          "Setting up S3 vectors and generating embeddings", 3, total_steps):
            print_error("Pipeline failed at vector storage step")
            sys.exit(1)
        
        # Step 3.5: Ingest vectors into S3 vector index
        if not run_command("python3 ingest_vectors.py", 
                          "Ingesting vectors into S3 vector index", "3.5", total_steps):
            print_error("Pipeline failed at vector ingestion step")
            sys.exit(1)
        
        # Step 4: Create S3 Tables bucket
        if not run_command("python3 create_s3tables_bucket.py", 
                          "Creating S3 Tables bucket", "4a", total_steps):
            print_error("Pipeline failed at S3 Tables bucket creation step")
            sys.exit(1)
        
        # Step 4b: Ensure Glue role exists
        if not run_command("python3 create_glue_role.py", 
                          "Ensuring Glue IAM role exists", "4b", total_steps):
            print_error("Pipeline failed at Glue role creation step")
            sys.exit(1)
        
        # Step 4: Create and run Glue job for S3 Tables
        if not run_command("python3 glue_etl_complete.py", 
                          "Processing data with Glue ETL for S3 Tables", 4, total_steps):
            print_error("Pipeline failed at Glue ETL step")
            sys.exit(1)
        

        
        # Step 6: Pipeline completion
        print_step(6, total_steps, "Pipeline completed successfully!")
        print_success("All pipeline steps completed")
        
        # Pipeline completion
        pipeline_end = time.time()
        total_duration = pipeline_end - pipeline_start
        
        print_header("PIPELINE COMPLETED SUCCESSFULLY")
        print_success(f"Total execution time: {total_duration:.2f} seconds")
        print("\n📊 Pipeline Results:")
        print("  ✅ Data generated and uploaded to S3")
        print("  ✅ Data loaded to DynamoDB (recommenderstableddb)")
        print("  ✅ Vector embeddings ingested into S3 Vectors index")
        print("  ✅ Data ingested to S3 Tables (recommender table)")
        print("  ✅ Interactive user recommendations system ready")
        
        # Load config to show actual resource names
        try:
            import json
            with open("pipeline_config.json", "r") as f:
                config = json.load(f)
            
            print("\n🔗 Created Resources:")
            print(f"  📁 S3 Bucket: {config['resources']['s3_bucket']}")
            print(f"  🗄️  DynamoDB: {config['resources']['dynamodb_table']}")
            print(f"  🧠 S3 Vectors: {config['resources']['s3_vector_bucket']}/{config['resources']['s3_vector_index']}")
            print(f"  📊 S3 Tables: {config['resources']['s3_tables_bucket']}.{config['resources']['s3_tables_db']}.{config['resources']['s3_tables_table']}")
        except:
            print("\n🔗 Resource Locations: Check pipeline_config.json for details")
        

        
        # Testing menu
        print("\n" + "=" * 60)
        print(" PIPELINE COMPLETED - TESTING OPTIONS ".center(60, "="))
        print("=" * 60)
        print("\n🧪 What would you like to test?")
        print("  1. 🎮 Game Recommendations (vector similarity)")
        print("  2. 🌐 Launch Web Application (recommendations interface)")
        print("  3. 🧹 Cleanup Resources")
        print("  4. ❌ Exit")
        
        while True:
            choice = input("\nEnter your choice (1-4): ").strip()
            
            if choice == '1':
                print("\n🎮 Testing Game Recommendations...")
                run_command("python3 interactive_recommendations.py", "Game Recommendations Test")
                break
            elif choice == '2':
                print("\n🌐 Launching Web Application...")
                import socket
                hostname = socket.getfqdn()
                print(f"Access at: http://{hostname}:8081")
                print(f"  - Game Recommendations: http://{hostname}:8081")
                print(f"  - Pipeline Management: http://{hostname}:8081/pipeline")
                run_command("python3 web_recommendations.py", "Web Application")
                break
            elif choice == '3':
                print("\n🧹 Resource Cleanup")
                try:
                    import json
                    with open("pipeline_config.json", "r") as f:
                        config = json.load(f)
                    
                    print("\n⚠️  The following AWS resources will be PERMANENTLY DELETED:")
                    print(f"  • S3 Bucket: {config['resources']['s3_bucket']}")
                    print(f"  • S3 Vector Bucket: {config['resources']['s3_vector_bucket']}")
                    print(f"  • S3 Vector Index: {config['resources']['s3_vector_index']}")
                    print(f"  • DynamoDB Table: {config['resources']['dynamodb_table']}")
                    print(f"  • S3 Tables Bucket: {config['resources'].get('s3_tables_bucket', 'N/A')}")
                    print(f"  • S3 Tables Database: {config['resources'].get('s3_tables_db', 'N/A')}")
                    print(f"  • S3 Tables Table: {config['resources'].get('s3_tables_table', 'N/A')}")
                    print(f"  • Glue Job: {config['resources']['glue_job']}")
                    print(f"  • IAM Role: {config['project_name']}-glue-role")
                    
                    confirm = input("\n❓ Are you sure you want to delete ALL these resources? (yes/no): ").strip().lower()
                    if confirm == 'yes':
                        print("\n🧹 Starting cleanup...")
                        if run_command("python3 cleanup.py", "Cleaning up AWS resources"):
                            print("✅ Cleanup completed successfully!")
                        else:
                            print("⚠️ Cleanup completed with warnings")
                    else:
                        print("❌ Cleanup cancelled")
                except Exception as e:
                    print(f"❌ Could not load resource list: {e}")
                break
            elif choice == '4':
                print("\n👋 Exiting pipeline. Resources remain active.")
                break
            else:
                print("❌ Invalid choice. Please enter 1-4.")
        
    except KeyboardInterrupt:
        print_error("Pipeline interrupted by user")
        sys.exit(1)
    except Exception as e:
        print_error(f"Unexpected error: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    main()