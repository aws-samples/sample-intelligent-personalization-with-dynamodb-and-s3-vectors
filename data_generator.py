import json
import random
import pandas as pd
from datetime import datetime, timedelta
import boto3
from config import load_config
from table_logger import TableLogger

def generate_recommender_data(num_records, num_players=50):
    """Generate sample data for sports recommender system"""
    
    print(f"Generating {num_records} sports recommender records for {num_players} players...")
    
    # Sports-specific data pools with real names
    first_names = ["James", "John", "Robert", "Michael", "William", "David", "Richard", "Joseph", "Thomas", "Christopher",
                   "Charles", "Daniel", "Matthew", "Anthony", "Mark", "Donald", "Steven", "Paul", "Andrew", "Joshua",
                   "Kenneth", "Kevin", "Brian", "George", "Timothy", "Ronald", "Jason", "Edward", "Jeffrey", "Ryan",
                   "Jacob", "Gary", "Nicholas", "Eric", "Jonathan", "Stephen", "Larry", "Justin", "Scott", "Brandon",
                   "Mary", "Patricia", "Jennifer", "Linda", "Elizabeth", "Barbara", "Susan", "Jessica", "Sarah", "Karen",
                   "Nancy", "Lisa", "Betty", "Helen", "Sandra", "Donna", "Carol", "Ruth", "Sharon", "Michelle",
                   "Laura", "Sarah", "Kimberly", "Deborah", "Dorothy", "Lisa", "Nancy", "Karen", "Betty", "Helen"]
    
    last_names = ["Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis", "Rodriguez", "Martinez",
                  "Hernandez", "Lopez", "Gonzalez", "Wilson", "Anderson", "Thomas", "Taylor", "Moore", "Jackson", "Martin",
                  "Lee", "Perez", "Thompson", "White", "Harris", "Sanchez", "Clark", "Ramirez", "Lewis", "Robinson"]
    
    # Generate exactly num_players unique users
    users = []
    while len(users) < num_players:
        user = f"{random.choice(first_names)} {random.choice(last_names)}"
        if user not in users:
            users.append(user)
    
    # Sport categories and game names - 15 categories with 5+ games each
    SPORT_CATEGORIES = ["Football", "Cricket", "Basketball", "Hockey", "Tennis", "Baseball", "Golf", "Swimming", "Boxing", "Racing", "Volleyball", "Rugby", "Cycling", "Wrestling", "Skiing"]
    GAME_NAMES = {
        "Football": ["footy", "studs", "shins", "soccerbros", "footballrecs", "5v5", "streetfootball"],
        "Cricket": ["gully", "nets", "batnball", "wickets", "MI", "baltycric", "crickyworldcup"],
        "Basketball": ["basket", "court", "rotate", "subb", "boosh", "dunk", "slam"],
        "Hockey": ["curvy", "sicky", "mattgrass", "goldy", "pc", "puck", "ice"],
        "Tennis": ["serve", "ace", "wimbledon", "rally", "smash", "volley", "deuce"],
        "Baseball": ["homerun", "pitcher", "batter", "diamond", "strike", "slider", "fastball"],
        "Golf": ["driver", "putt", "eagle", "birdie", "fairway", "green", "tee"],
        "Swimming": ["freestyle", "butterfly", "backstroke", "breaststroke", "relay", "dive", "lap"],
        "Boxing": ["jab", "hook", "uppercut", "knockout", "round", "gloves", "ring"],
        "Racing": ["formula", "nasca", "sprint", "circuit", "pole", "finish", "speed"],
        "Volleyball": ["spike", "serve", "block", "dig", "set", "net", "court"],
        "Rugby": ["scrum", "try", "tackle", "lineout", "ruck", "maul", "conversion"],
        "Cycling": ["sprint", "climb", "peloton", "stage", "gear", "wheel", "tour"],
        "Wrestling": ["takedown", "pin", "grapple", "mat", "hold", "throw", "submission"],
        "Skiing": ["slalom", "downhill", "moguls", "jump", "powder", "slope", "alpine"]
    }
    LOCATIONS = ["New York", "London", "Sydney", "Tokyo", "Mumbai", "Berlin", "Paris", "Toronto", "Madrid", "Seoul", "Dublin", "Dubai", "Bangalore", "Riyad", "Sao Paolo"]
    
    game_results = ["won", "lost"]
    
    data = []
    for i in range(num_records):
        if i % 500 == 0 and i > 0:
            print(f"Generated {i}/{num_records} records ({i/num_records*100:.1f}%)")
        
        # Select sport category and game
        category = random.choice(SPORT_CATEGORIES)
        game_name = random.choice(GAME_NAMES[category])
        game_result = random.choice(game_results)
        deposit_amount = round(random.uniform(10.0, 500.0), 2)
        
        # Calculate betting amounts based on result
        if game_result == "won":
            amount_won = round(deposit_amount * random.uniform(0.5, 3.0), 2)  # 50% to 300% return
            amount_lost = 0.0
        else:  # lost
            amount_won = 0.0
            amount_lost = deposit_amount
        
        record = {
            "user_id": random.choice(users),
            "game_name": game_name,
            "category": category,
            "game_result": game_result,
            "favorite_sport": random.choice(SPORT_CATEGORIES),
            "rating": random.randint(1, 5) if random.random() > 0.3 else None,
            "timestamp": (datetime.now() - timedelta(days=random.randint(0, 365))).strftime('%Y-%m-%d %H:%M:%S'),
            "session_id": f"session_{random.randint(1000, 9999)}",
            "location": random.choice(LOCATIONS),
            "deposit_amount": deposit_amount,
            "amount_won": amount_won,
            "amount_lost": amount_lost,
            "duration_seconds": random.randint(60, 7200) if random.random() > 0.2 else None,
            "credit_card_number": f"{random.randint(4000, 4999)}-{random.randint(1000, 9999)}-{random.randint(1000, 9999)}-{random.randint(1000, 9999)}",
            "phone_number": f"+1-{random.randint(200, 999)}-{random.randint(100, 999)}-{random.randint(1000, 9999)}",
            "address": f"{random.randint(1, 999)} {random.choice(['Main St', 'Oak Ave', 'Park Rd', 'First St', 'Second Ave', 'London', 'Mumbai'])}, {random.choice(LOCATIONS)}"
        }
        data.append(record)
    
    print(f"✅ Generated {len(data)} records successfully")
    return data

def save_to_parquet_and_upload(data, config, filename="recommender_data.parquet"):
    """Convert data to parquet and upload to S3"""
    print(f"Converting {len(data)} records to parquet format...")
    df = pd.DataFrame(data)
    
    # Ensure proper data types for betting analytics
    print("Setting proper data types for betting analytics...")
    df['user_id'] = df['user_id'].astype('string')
    df['game_name'] = df['game_name'].astype('string')
    df['category'] = df['category'].astype('category')
    df['game_result'] = df['game_result'].astype('category')
    df['favorite_sport'] = df['favorite_sport'].astype('category')
    df['rating'] = pd.to_numeric(df['rating'], errors='coerce').fillna(0).astype('int64')
    df['timestamp'] = pd.to_datetime(df['timestamp']).dt.strftime('%Y-%m-%d %H:%M:%S')
    df['timestamp'] = df['timestamp'].astype('string')
    df['session_id'] = df['session_id'].astype('string')
    df['location'] = df['location'].astype('category')
    df['deposit_amount'] = df['deposit_amount'].astype('float64')
    df['amount_won'] = df['amount_won'].astype('float64')
    df['amount_lost'] = df['amount_lost'].astype('float64')
    df['duration_seconds'] = pd.to_numeric(df['duration_seconds'], errors='coerce').fillna(0).astype('int64')
    df['credit_card_number'] = df['credit_card_number'].astype('string')
    df['phone_number'] = df['phone_number'].astype('string')
    df['address'] = df['address'].astype('string')
    
    # Validate data types
    print("Data types:")
    print(df.dtypes)
    print(f"\nData shape: {df.shape}")
    print(f"Memory usage: {df.memory_usage(deep=True).sum() / 1024**2:.2f} MB")
    
    print(f"Saving parquet file locally: {filename}")
    df.to_parquet(filename, index=False, engine='pyarrow')
    
    print(f"Uploading to S3...")
    s3_client = boto3.client('s3', region_name=config['region'])
    bucket = config['resources']['s3_bucket']
    key = f'data/{filename}'
    
    # Create bucket if it doesn't exist
    try:
        s3_client.head_bucket(Bucket=bucket)
    except:
        try:
            if config['region'] == 'us-east-1':
                s3_client.create_bucket(Bucket=bucket)
            else:
                s3_client.create_bucket(
                    Bucket=bucket,
                    CreateBucketConfiguration={'LocationConstraint': config['region']}
                )
            print(f"✅ Created S3 bucket: {bucket} in region {config['region']}")
        except Exception as e:
            print(f"❌ Error creating bucket: {e}")
            return False
    
    try:
        s3_client.upload_file(filename, bucket, key)
        print(f"✅ Uploaded {filename} to s3://{bucket}/{key}")
        return True
    except Exception as e:
        print(f"❌ Error uploading: {e}")
        return False

if __name__ == "__main__":
    config = load_config()
    
    # Initialize table logger
    logger = TableLogger("DATA GENERATION PIPELINE", {
        "Time": 10,
        "Step": 30,
        "Status": 12,
        "Records": 10,
        "Details": 25
    })
    
    logger.print_header()
    start_time = datetime.now()
    
    # Step 1: Generate data
    logger.add_row(
        time=datetime.now().strftime("%H:%M:%S"),
        step="Generating synthetic data",
        status="RUNNING",
        records="0",
        details=f"Target: {config['num_records']:,}"
    )
    
    data = generate_recommender_data(config['num_records'], config.get('num_players', 50))
    
    logger.add_row(
        time=datetime.now().strftime("%H:%M:%S"),
        step="Data generation complete",
        status="SUCCESS",
        records=f"{len(data):,}",
        details="Synthetic data ready"
    )
    
    # Step 2: Save and upload
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"recommender_data_{timestamp}.parquet"
    
    logger.add_row(
        time=datetime.now().strftime("%H:%M:%S"),
        step="Converting to parquet",
        status="RUNNING",
        records=f"{len(data):,}",
        details="Creating parquet file"
    )
    
    if save_to_parquet_and_upload(data, config, filename):
        total_time = (datetime.now() - start_time).total_seconds()
        logger.add_row(
            time=datetime.now().strftime("%H:%M:%S"),
            step="Upload to S3 complete",
            status="SUCCESS",
            records=f"{len(data):,}",
            details=f"Bucket: {config['resources']['s3_bucket']}"
        )
        logger.print_footer("SUCCESS", total_time)
    else:
        total_time = (datetime.now() - start_time).total_seconds()
        logger.add_row(
            time=datetime.now().strftime("%H:%M:%S"),
            step="Upload failed",
            status="FAILED",
            records=f"{len(data):,}",
            details="S3 upload error"
        )
        logger.print_footer("FAILED", total_time)