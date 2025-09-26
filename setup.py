#!/usr/bin/env python3
"""
Production Setup Script for Sports Recommendation System
Handles both EC2 and local environments with comprehensive AWS setup
"""

import subprocess
import sys
import json
import time
import re
from datetime import datetime

def show_progress(step, total, description):
    """Show progress bar with current step"""
    percent = int((step / total) * 100)
    bar_length = 40
    filled_length = int(bar_length * step // total)
    bar = '█' * filled_length + '░' * (bar_length - filled_length)
    print(f"\r[{bar}] {percent}% - Step {step}/{total}: {description}", end='', flush=True)
    if step == total:
        print()  # New line when complete

def run_command(command, description="", check_return=True):
    """Run shell command with error handling"""
    if description:
        print(f"🔧 {description}")
    try:
        result = subprocess.run(command, shell=True, capture_output=True, text=True, timeout=300)
        if check_return and result.returncode != 0:
            print(f"❌ Error: {result.stderr}")
            return False
        print(f"✅ {description} completed")
        return True
    except subprocess.TimeoutExpired:
        print(f"⏰ Timeout: {description}")
        return False
    except Exception as e:
        print(f"❌ Exception: {e}")
        return False

def install_pip_and_dependencies():
    """Install pip and essential Python dependencies"""
    print("🐍 Installing pip and Python dependencies...")
    
    # Install pip if not available
    try:
        subprocess.run(["pip3", "--version"], check=True, capture_output=True)
        print("✅ pip3 already available")
    except:
        print("🔧 Installing pip3...")
        run_command("sudo yum install -y python3-pip", "Installing pip3")
    
    # Force install boto3 first with multiple methods
    print("🔧 Installing boto3 (critical dependency)...")
    boto3_methods = [
        "sudo pip3 install --upgrade --force-reinstall boto3 botocore",
        "pip3 install --user --upgrade --force-reinstall boto3 botocore",
        "python3 -m pip install --user --upgrade --force-reinstall boto3 botocore", 
        "sudo python3 -m pip install --upgrade --force-reinstall boto3 botocore"
    ]
    
    boto3_installed = False
    for method in boto3_methods:
        print(f"  → Trying: {method}")
        try:
            result = subprocess.run(method, shell=True, capture_output=True, text=True, timeout=180)
            if result.returncode == 0:
                print(f"  ✅ Success with: {method}")
                # Test import immediately
                test_result = subprocess.run(["python3", "-c", "import boto3; print('OK')"], 
                                           capture_output=True, text=True)
                if test_result.returncode == 0:
                    boto3_installed = True
                    break
        except Exception as e:
            print(f"  ❌ Failed: {e}")
            continue
    
    if not boto3_installed:
        print("❌ Critical: boto3 installation failed with all methods")
        return False
    
    # Install other dependencies
    other_deps = ["flask", "requests", "numpy", "scikit-learn"]
    
    print("🔧 Installing other Python dependencies...")
    for dep in other_deps:
        commands = [
            f"sudo pip3 install --upgrade {dep}",
            f"pip3 install --user --upgrade {dep}",
            f"python3 -m pip install --user --upgrade {dep}"
        ]
        
        success = False
        for cmd in commands:
            if run_command(cmd, f"Installing {dep}", check_return=False):
                success = True
                break
        
        if not success:
            print(f"⚠️  Warning: Could not install {dep}")
    
    # Final verification
    try:
        result = subprocess.run(["python3", "-c", "import boto3; print('boto3 version:', boto3.__version__)"], 
                              capture_output=True, text=True)
        if result.returncode == 0:
            print(f"✅ boto3 verified: {result.stdout.strip()}")
            return True
        else:
            print(f"❌ boto3 verification failed: {result.stderr}")
            return False
    except Exception as e:
        print(f"❌ boto3 verification error: {e}")
        return False

def check_ec2_environment():
    """Enhanced EC2 environment detection with public IP"""
    print("🔍 Checking if running on EC2...")
    
    # Method 1: Check metadata service (most reliable)
    try:
        print("  → Trying metadata service...")
        result = subprocess.run(
            ["curl", "-s", "--connect-timeout", "2", "--max-time", "5", 
             "http://169.254.169.254/latest/meta-data/instance-id"],
            capture_output=True, text=True, timeout=10
        )
        
        print(f"  → Metadata result: return_code={result.returncode}, output='{result.stdout.strip()}'")
        
        if result.returncode == 0 and result.stdout.strip() and len(result.stdout.strip()) > 3:
            instance_id = result.stdout.strip()
            print(f"  ✅ Found instance ID: {instance_id}")
            
            # Get public IP
            try:
                public_ip_result = subprocess.run(
                    ["curl", "-s", "--connect-timeout", "2", "--max-time", "3", 
                     "http://169.254.169.254/latest/meta-data/public-ipv4"],
                    capture_output=True, text=True, timeout=4
                )

                # Validate that the output looks like an IP address
                output = public_ip_result.stdout.strip()
                public_ip = output if (
                    public_ip_result.returncode == 0 and 
                    output and 
                    not output.startswith('<?xml') and  # Avoid XML error pages
                    all(part.isdigit() for part in output.split('.'))  # Validate IP format
                ) else None

                print(f"  → Public IP: {public_ip or 'None'}")
            except:
                public_ip = None
            
            return True, instance_id, public_ip
        else:
            print(f"  ❌ Metadata check failed: return_code={result.returncode}, empty_output={not result.stdout.strip()}")
    except Exception as e:
        print(f"  ❌ Metadata exception: {e}")
    
    # Method 2: Check DMI product name
    try:
        print("  → Trying DMI product name...")
        with open('/sys/devices/virtual/dmi/id/product_name', 'r') as f:
            product = f.read().strip().lower()
            print(f"  → DMI product: '{product}'")
            # EC2 instances show instance types like 't3.micro', 'm5.large', etc.
            if 'amazon' in product or 'ec2' in product or any(x in product for x in ['t2.', 't3.', 'm5.', 'm4.', 'c5.', 'r5.']):
                print("  ✅ Found EC2 via DMI")
                return True, "detected-via-dmi", None
    except Exception as e:
        print(f"  ❌ DMI check failed: {e}")
    
    # Method 3: Check for EC2 specific files
    try:
        print("  → Trying EC2 specific files...")
        # Check for Xen hypervisor (common on EC2)
        if subprocess.run(['ls', '/proc/xen'], capture_output=True).returncode == 0:
            print("  ✅ Found EC2 via Xen hypervisor")
            return True, "detected-via-xen", None
        
        # Check for nitro system (newer EC2 instances)
        if subprocess.run(['ls', '/sys/devices/virtual/dmi/id/board_asset_tag'], capture_output=True).returncode == 0:
            with open('/sys/devices/virtual/dmi/id/board_asset_tag', 'r') as f:
                asset_tag = f.read().strip().lower()
                if 'amazon' in asset_tag or asset_tag.startswith('i-'):
                    print("  ✅ Found EC2 via board asset tag")
                    return True, "detected-via-asset-tag", None
    except Exception as e:
        print(f"  ❌ EC2 files check failed: {e}")
    
    # Method 4: Final fallback - check if we can reach metadata service at all
    try:
        print("  → Final check - metadata service reachability...")
        result = subprocess.run(
            ["curl", "-s", "--connect-timeout", "1", "--max-time", "2", 
             "http://169.254.169.254/"],
            capture_output=True, text=True, timeout=5
        )
        if result.returncode == 0:
            print("  ✅ Metadata service reachable - assuming EC2")
            return True, "detected-via-metadata-reachable", None
    except:
        pass
    
    print("  ❌ All EC2 detection methods failed")
    return False, None, None

def is_valid_cidr(cidr):
    """Validate if the provided CIDR notation is valid"""
    cidr_pattern = r'^([0-9]{1,3}\.){3}[0-9]{1,3}/([0-9]|[1-2][0-9]|3[0-2])$'
    if not re.match(cidr_pattern, cidr):
        return False
    
    # Validate each octet is between 0-255
    try:
        ip = cidr.split('/')[0]
        return all(0 <= int(octet) <= 255 for octet in ip.split('.'))
    except:
        return False

def get_ip_range():
    """Get and validate IP range from user"""
    while True:
        ip_range = input("Enter IP range in CIDR notation (e.g., 192.168.1.0/24 or 0.0.0.0/0): ").strip()
        
        if is_valid_cidr(ip_range):
            return ip_range
        else:
            print("❌ Invalid CIDR notation. Please use format like '192.168.1.0/24' or '0.0.0.0/0'")
            print("   Where IP must be between 0-255 and subnet mask between 0-32")        

def configure_ec2_security_group():
    """Configure EC2 security group for web access"""
    try:
        import boto3
        print("🔒 Configuring EC2 security group for web access...")
        
        # Get current instance ID (try IMDSv2 first, then IMDSv1)
        token_result = subprocess.run(
            ["curl", "-s", "-X", "PUT", "--connect-timeout", "3", "--max-time", "5",
             "-H", "X-aws-ec2-metadata-token-ttl-seconds: 21600",
             "http://169.254.169.254/latest/api/token"],
            capture_output=True, text=True
        )
        
        if token_result.returncode == 0 and token_result.stdout.strip():
            # Use IMDSv2
            token = token_result.stdout.strip()
            instance_result = subprocess.run(
                ["curl", "-s", "--connect-timeout", "3", "--max-time", "5",
                 "-H", f"X-aws-ec2-metadata-token: {token}",
                 "http://169.254.169.254/latest/meta-data/instance-id"],
                capture_output=True, text=True
            )
        else:
            # Fallback to IMDSv1
            instance_result = subprocess.run(
                ["curl", "-s", "--connect-timeout", "3", "--max-time", "5", 
                 "http://169.254.169.254/latest/meta-data/instance-id"],
                capture_output=True, text=True
            )
        
        if instance_result.returncode != 0 or not instance_result.stdout.strip():
            print("⚠️  Could not retrieve instance ID from metadata")
            return False
            
        instance_id = instance_result.stdout.strip()
        print(f"  → Instance ID: {instance_id}")
        
        if not instance_id or len(instance_id) < 10:
            print("⚠️  Invalid instance ID retrieved")
            return False

        region_result = subprocess.run(
            ["curl", "-s", "--connect-timeout", "3", "--max-time", "5", 
             "http://169.254.169.254/latest/meta-data/placement/region"],
            capture_output=True, text=True
        )

        region = region_result.stdout.strip()
        print(f"  → Region: {region}")    
        
        # Get EC2 client
        ec2_client = boto3.client('ec2', region_name=region)
        
        # Get instance details
        print(f"  → Getting instance details for {instance_id}...")
        response = ec2_client.describe_instances(InstanceIds=[instance_id])
        
        if not response['Reservations']:
            print("⚠️  No reservations found for instance")
            return False
            
        instance = response['Reservations'][0]['Instances'][0]
        security_groups = instance['SecurityGroups']
        
        if not security_groups:
            print("⚠️  No security groups found for instance")
            return False
        
        # Add rule to first security group
        sg_id = security_groups[0]['GroupId']
        print(f"  → Configuring security group: {sg_id}")
        
        # Get IP range from user
        ip_range = get_ip_range()
        print(f"🔒 Using IP range: {ip_range}")
        
        try:
            ec2_client.authorize_security_group_ingress(
                GroupId=sg_id,
                IpPermissions=[
                    {
                        'IpProtocol': 'tcp',
                        'FromPort': 8081,
                        'ToPort': 8081,
                        'IpRanges': [{'CidrIp': ip_range, 'Description': 'Sports Recommender Web App'}]
                    }
                ]
            )
            print(f"✅ Added port 8081 rule to security group {sg_id} for IP range {ip_range}")
            print(f"🌐 Web application will be accessible from {ip_range} on port 8081")
        except Exception as e:
            if "already exists" in str(e) or "duplicate" in str(e).lower():
                print(f"✅ Port 8081 rule already exists in security group {sg_id}")
                print("🌐 Web application access already configured")
            else:
                print(f"⚠️  Could not add security group rule: {e}")
                print("⚠️  You may need to manually add port 8081 to your security group")
                return False
        
        return True
        
    except Exception as e:
        print(f"❌ Error configuring security group: {e}")
        return False

def update_aws_cli():
    """Update AWS CLI to latest version"""
    print("🔄 Updating AWS CLI to latest version...")
    
    # Download and install latest AWS CLI
    commands = [
        "curl 'https://awscli.amazonaws.com/awscli-exe-linux-x86_64.zip' -o 'awscliv2.zip'",
        "unzip -q awscliv2.zip",
        "sudo ./aws/install --update",
        "rm -rf awscliv2.zip aws/"
    ]
    
    for cmd in commands:
        if not run_command(cmd, f"Running: {cmd}"):
            print("⚠️  AWS CLI update may have failed, continuing...")
            break
    
    # Verify version
    result = subprocess.run(["aws", "--version"], capture_output=True, text=True)
    if result.returncode == 0:
        print(f"✅ AWS CLI Version: {result.stdout.strip()}")
        return True
    else:
        print("❌ AWS CLI verification failed")
        return False

def check_s3vectors_availability():
    """Check if S3 Vectors service is available"""
    print("🔍 Checking S3 Vectors service availability...")
    try:
        result = subprocess.run(
            ["aws", "s3vectors", "help"], 
            capture_output=True, 
            text=True, 
            timeout=10
        )
        
        if result.returncode == 0:
            print("✅ S3 Vectors service is available")
            return True
        else:
            print("❌ S3 Vectors service not available")
            print("💡 This may be due to region restrictions or service availability")
            return False
            
    except subprocess.TimeoutExpired:
        print("⏰ S3 Vectors check timed out")
        return False
    except Exception as e:
        print(f"❌ Error checking S3 Vectors: {e}")
        return False

def setup_images():
    """Setup images for the web application"""
    import boto3
    print("🖼️  Setting up game images...")
    
    # Get user's image bucket preference
    print("\n📁 Image Storage Configuration:")
    print("The web application needs game images to display recommendations.")
    
    # Pre-determine default from config and get region
    default_bucket = None
    region = 'us-east-1'  # default region
    try:
        with open('pipeline_config.json', 'r') as f:
            config = json.load(f)
        default_bucket = f"{config['resources']['s3_bucket']}-images"
        region = config.get('region', 'us-east-1')
    except:
        pass

    s3_client = boto3.client('s3')

    while True:
        prompt = "Enter S3 bucket name for images"
        if default_bucket:
            prompt += f" (press Enter for default: {default_bucket})"
        prompt += ": "
        
        choice = input(prompt).strip()
        if not choice and default_bucket:
            choice = default_bucket
        
        # Validate bucket name length and format
        if not (3 <= len(choice) <= 63):
            print("❌ Bucket name must be 3-63 characters long")
            continue
            
        if not re.match(r'^[a-z0-9][a-z0-9.-]*[a-z0-9]$', choice):
            print("❌ Bucket name must start and end with a letter/number and contain only lowercase letters, numbers, periods, or hyphens")
            continue
        
        # Validate bucket existence and access
        try:
            s3_client.head_bucket(Bucket=choice)
            print(f"✅ Bucket {choice} exists and is accessible")
            break
        except:
            # Try to create the bucket
            print(f"🔧 Creating bucket: {choice}")
            try:
                if region == 'us-east-1':
                    s3_client.create_bucket(Bucket=choice)
                else:
                    s3_client.create_bucket(
                        Bucket=choice,
                        CreateBucketConfiguration={'LocationConstraint': region}
                    )
                print(f"✅ Created bucket: {choice} in region {region}")
                break
            except Exception as e:
                print(f"❌ Error creating bucket: {e}")
                continue
    
    image_bucket = choice
    print(f"📁 Using image bucket: {image_bucket}")
    
    # Upload images from local folder
    print("📤 Uploading game images...")
    upload_count = 0
    
    import os
    if os.path.exists('images'):
        for root, dirs, files in os.walk('images'):
            for file in files:
                if file.lower().endswith(('.png', '.jpg', '.jpeg')):
                    local_path = os.path.join(root, file)
                    s3_key = f"images/{file}"
                    
                    try:
                        s3_client.upload_file(local_path, image_bucket, s3_key)
                        upload_count += 1
                    except Exception as e:
                        print(f"⚠️  Failed to upload {file}: {e}")
        
        print(f"✅ Uploaded {upload_count} images to {image_bucket}")
    else:
        print("⚠️  No local images folder found")
    
    # Update web app configuration
    update_web_app_config(image_bucket)
    return True

def update_web_app_config(image_bucket):
    """Update web app to use the specified image bucket"""
    try:
        # Read web_recommendations.py
        with open('web_recommendations.py', 'r') as f:
            content = f.read()
        
        # Replace the S3_BUCKET line
        lines = content.split('\n')
        for i, line in enumerate(lines):
            if line.strip().startswith("S3_BUCKET = "):
                lines[i] = f"S3_BUCKET = '{image_bucket}'"
                break
        
        # Write back
        with open('web_recommendations.py', 'w') as f:
            f.write('\n'.join(lines))
        
        print(f"✅ Updated web app to use bucket: {image_bucket}")
        return True
        
    except Exception as e:
        print(f"❌ Error updating web app config: {e}")
        return False

def create_glue_role():
    """Create IAM role for Glue job with proper permissions"""
    try:
        import boto3
        # Get current account ID
        sts_client = boto3.client('sts')
        account_id = sts_client.get_caller_identity()['Account']
        
        # Load project config
        with open('pipeline_config.json', 'r') as f:
            config = json.load(f)
        
        iam_client = boto3.client('iam')
        role_name = f"{config['project_name']}-glue-role"
        
        # Trust policy for Glue service
        trust_policy = {
            "Version": "2012-10-17",
            "Statement": [
                {
                    "Effect": "Allow",
                    "Principal": {
                        "Service": [
                            "glue.amazonaws.com",
                            "glue.us-east-1.amazonaws.com",
                            "glue.us-west-2.amazonaws.com",
                            "glue.eu-west-1.amazonaws.com"
                        ]
                    },
                    "Action": "sts:AssumeRole"
                }
            ]
        }
        
        # Create role
        print(f"🔧 Creating IAM role: {role_name}")
        try:
            iam_client.create_role(
                RoleName=role_name,
                AssumeRolePolicyDocument=json.dumps(trust_policy),
                Description=f"Glue service role for {config['project_name']} project"
            )
        except Exception as e:
            if "already exists" in str(e):
                print(f"✅ IAM role {role_name} already exists")
            else:
                raise e
        
        # Attach policies
        policies = [
            'arn:aws:iam::aws:policy/service-role/AWSGlueServiceRole',
            'arn:aws:iam::aws:policy/AmazonS3FullAccess'
        ]
        
        for policy_arn in policies:
            try:
                iam_client.attach_role_policy(RoleName=role_name, PolicyArn=policy_arn)
            except:
                pass  # May already be attached
        
        # Add S3 Tables policy
        s3tables_policy = {
            "Version": "2012-10-17",
            "Statement": [
                {
                    "Effect": "Allow",
                    "Action": ["s3tables:*"],
                    "Resource": "*"
                }
            ]
        }
        
        iam_client.put_role_policy(
            RoleName=role_name,
            PolicyName="S3TablesAccess",
            PolicyDocument=json.dumps(s3tables_policy)
        )
        
        print(f"✅ Created IAM role: arn:aws:iam::{account_id}:role/{role_name}")
        return True
        
    except Exception as e:
        print(f"❌ Error creating IAM role: {e}")
        return False

def check_aws_credentials():
    """Check if AWS credentials are configured"""
    print("🔐 Checking AWS credentials...")
    
    try:
        import boto3
        sts_client = boto3.client('sts')
        identity = sts_client.get_caller_identity()
        account_id = identity['Account']
        user_arn = identity.get('Arn', 'Unknown')
        print(f"✅ AWS credentials found")
        print(f"   Account ID: {account_id}")
        print(f"   Identity: {user_arn}")
        return True
    except Exception as e:
        print(f"❌ AWS credentials not found: {e}")
        print("\n🔧 Please configure AWS credentials first:")
        print("\n1. AWS CLI: aws configure")
        print("2. Environment variables:")
        print("   export AWS_ACCESS_KEY_ID=your_key")
        print("   export AWS_SECRET_ACCESS_KEY=your_secret")
        print("   export AWS_DEFAULT_REGION=us-east-1")
        print("3. IAM role (if running on EC2)")
        print("\nThen run this setup again.")
        return False



def main():
    """Main setup process with comprehensive deployment handling"""
    print("=" * 80)
    print(" SPORTS RECOMMENDATION SYSTEM - PRODUCTION SETUP ".center(80, "="))
    print("=" * 80)
    
    total_steps = 11
    current_step = 0
    
    # Step 1: AWS Credentials Check (FIRST STEP)
    current_step += 1
    show_progress(current_step, total_steps, "Checking AWS credentials")
    if not check_aws_credentials():
        print("\n❌ Setup failed: AWS credentials required")
        return False
    
    # Step 2: Environment detection
    current_step += 1
    show_progress(current_step, total_steps, "Detecting environment")
    is_ec2, instance_id, public_ip = check_ec2_environment()
    if is_ec2:
        print(f"\n🖥️  Running on EC2 instance: {instance_id}")
        if public_ip:
            print(f"🌐 Public IP: {public_ip}")
    else:
        print("\n💻 Running locally (not on EC2)")
    
    # Step 3: Pip and dependencies
    current_step += 1
    show_progress(current_step, total_steps, "Installing pip and dependencies")
    install_pip_and_dependencies()
    
    # Step 4: System packages (EC2 only)
    if is_ec2:
        current_step += 1
        show_progress(current_step, total_steps, "Updating system packages")
        run_command("sudo yum update -y", "System update", check_return=False)
    else:
        current_step += 1
        show_progress(current_step, total_steps, "Skipping system update (local)")
        time.sleep(0.5)
    
    # Step 5: EC2 Security Group (EC2 only)
    if is_ec2:
        current_step += 1
        show_progress(current_step, total_steps, "Configuring EC2 security group")
        if not configure_ec2_security_group():
            print("\n⚠️  Security group configuration failed, but continuing...")
            print("💡 You may need to manually add port 8081 to your security group")
    else:
        current_step += 1
        show_progress(current_step, total_steps, "Skipping security group (local)")
        time.sleep(0.5)
    
    # Step 6: AWS CLI
    current_step += 1
    show_progress(current_step, total_steps, "Setting up AWS CLI")
    if not update_aws_cli():
        print("\n❌ AWS CLI setup failed")
        return False
    
    # Step 7: Service verification
    current_step += 1
    show_progress(current_step, total_steps, "Verifying AWS services")
    if not check_s3vectors_availability():
        print("\n❌ S3 Vectors service not available")
        print("💡 Please ensure you're in a supported region (us-east-1, us-west-2, eu-west-1)")
        return False
    
    # Step 8: Basic configuration
    current_step += 1
    show_progress(current_step, total_steps, "Setting up basic configuration")
    
    # Create minimal config for setup only
    basic_config = {
        "project_name": "sports-recommender",
        "region": "us-east-1"
    }
    
    with open('pipeline_config.json', 'w') as f:
        json.dump(basic_config, f, indent=2)
    
    print("\n✅ Basic configuration created (pipeline config will be set during integration)")
    
    # Step 9: IAM roles
    current_step += 1
    show_progress(current_step, total_steps, "Creating IAM roles")
    if not create_glue_role():
        print("\n❌ IAM role creation failed")
        return False
    
    # Step 10: Images
    current_step += 1
    show_progress(current_step, total_steps, "Setting up game images")
    if not setup_images():
        print("\n❌ Image setup failed")
        return False
    
    # Step 11: Final configuration
    current_step += 1
    show_progress(current_step, total_steps, "Final configuration")
    time.sleep(1)
    
    # Completion
    print("\n\n✅ Setup completed successfully!")
    print("\n🚀 Next steps:")
    print("  1. Run: python3 integration_pipeline.py (will prompt for pipeline configuration)")
    print("  2. Launch web app: python3 web_recommendations.py")
    print("  3. Access at: http://localhost:8081")
    
    if is_ec2:
        print("\n🌐 WEB APPLICATION ACCESS:")
        print("┌" + "─" * 58 + "┐")
        if public_ip:
            print(f"│  🔗 External URL: http://{public_ip}:8081" + " " * (58 - len(f"  🔗 External URL: http://{public_ip}:8081")) + "│")
        print(f"│  🖥️  Instance: {instance_id}" + " " * (58 - len(f"  🖥️  Instance: {instance_id}")) + "│")
        print("│  🔒 Security Group: Port 8081 configured for access" + " " * 7 + "│")
        print("│  🌎 Web Interface: Game Recommendations" + " " * 14 + "│")
        print("│  ⚙️  Pipeline Mgmt: /pipeline endpoint" + " " * 17 + "│")
        print("└" + "─" * 58 + "┘")
        
        if public_ip:
            print(f"\n🚀 Ready to access: http://{public_ip}:8081")
        else:
            print(f"\n🚀 Ready to access: http://{instance_id}.compute-1.amazonaws.com:8081")
    else:
        print("\n💻 Local access: http://localhost:8081")
    
    print("\n" + "=" * 80)
    return True

if __name__ == "__main__":
    if not main():
        sys.exit(1)