#!/usr/bin/env python3
"""
Web-based Sports Game Recommendation System
"""
from flask import Flask, render_template, request, jsonify
import json
import subprocess
import threading
import time
import re

from recommendations import get_recommendations_for_user, get_user_data_from_dynamodb, load_config

import boto3
from botocore.client import Config

app = Flask(__name__)



# Global variable to track pipeline status
pipeline_status = {
    'running': False,
    'step': '',
    'progress': 0,
    'logs': [],
    'completed': False,
    'error': None
}


def validate_input(input_str, max_length=100, input_type="string"):
    """
    Validate user input based on type and constraints
    
    Args:
        input_str: The input string to validate
        max_length: Maximum allowed length (default 100)
        input_type: Type of input ("string", "cidr", "number", "port")
    
    Returns:
        (bool, str): (is_valid, error_message)
    """
    if not input_str or not isinstance(input_str, str):
        return False, "Input cannot be empty"
        
    if len(input_str) > max_length:
        return False, f"Input exceeds maximum length of {max_length} characters"
    
    if input_type == "string":
        # Validate string contains only alphanumeric chars, spaces, underscores, and hyphens
        if not re.match(r'^[a-zA-Z0-9 _-]+$', input_str):
            return False, "Input can only contain letters, numbers, spaces, underscores, and hyphens"
    
    elif input_type == "image_path":
        if not re.match(r'^[a-zA-Z0-9 ./_-]+$', input_str):
            return False, "Image Path can only contain letters, numbers, spaces, dots, underscores, dots and hyphens"

    elif input_type == "cidr":
        cidr_pattern = r'^([0-9]{1,3}\.){3}[0-9]{1,3}/([0-9]|[1-2][0-9]|3[0-2])$'
        if not re.match(cidr_pattern, input_str):
            return False, "Invalid CIDR notation. Use format like '**************'"
        
        try:
            ip = input_str.split('/')[0]
            if not all(0 <= int(octet) <= 255 for octet in ip.split('.')):
                return False, "IP octets must be between 0-255"
        except:
            return False, "Invalid IP address format"
            
    elif input_type == "number":
        try:
            num = int(input_str)
            if num <= 0:
                return False, "Number must be positive"
        except:
            return False, "Invalid number format"
            
    return True, ""


def load_pipeline_status():
    """Load pipeline status from file"""
    global pipeline_status
    try:
        with open('pipeline_status.json', 'r') as f:
            saved_status = json.load(f)
            pipeline_status.update(saved_status)
    except (FileNotFoundError, json.JSONDecodeError):
        pass

def save_pipeline_status():
    """Save pipeline status to file"""
    with open('pipeline_status.json', 'w') as f:
        json.dump(pipeline_status, f, indent=2)

@app.route('/')
def index():
    """Main page with user selection"""
    return render_template('index.html')

@app.route('/api/users')
def get_users():
    """Get list of available users"""
    try:
        config = load_config()
        dynamodb = boto3.resource('dynamodb', region_name=config['region'])
        table = dynamodb.Table(config['resources']['dynamodb_table'])
        
        # Scan table to get unique users
        response = table.scan()
        users = list(set(item['user_id'] for item in response['Items']))
        users.sort()
        
        return jsonify({'users': users})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# S3 Configuration for images (will be updated by setup.py)
S3_BUCKET = ''
# Load region from config
try:
    from config import load_config
    S3_REGION = load_config()['region']
except:
    S3_REGION = 'us-west-2'  # fallback

# Game images mapping - Complete coverage for all 105+ games
GAME_IMAGES = {
    # Existing games
    'arsenal': '/s3-image/images/Arsenal.png',
    'footy': '/s3-image/images/footy.png',
    'liverpool': '/s3-image/images/Liverpool.png',
    'madrid': '/s3-image/images/Madrid.png',
    'studs': '/s3-image/images/Studs.png',
    'chelsea': '/s3-image/images/chelsea.png',
    'ipl': '/s3-image/images/IPL.png',
    'csk': '/s3-image/images/csk.png',
    'mi': '/s3-image/images/MI.png',
    'rcb': '/s3-image/images/rcb.png',
    'lords': '/s3-image/images/lords.jpg',
    'subb': '/s3-image/images/subb.png',
    'rotate': '/s3-image/images/rotate.png',
    'court': '/s3-image/images/court.png',
    'boosh': '/s3-image/images/boosh.png',
    'basket': '/s3-image/images/court.png',
    'sicky': '/s3-image/images/sicky.png',
    'goldy': '/s3-image/images/goldy.png',
    'pc': '/s3-image/images/PC.png',
    'curvy': '/s3-image/images/curvy.png',
    'mattgrass': '/s3-image/images/PC.png',
    
    # New Football games
    'shins': '/s3-image/images/shins.png',
    'soccerbros': '/s3-image/images/soccerbros.png',
    'footballrecs': '/s3-image/images/footballrecs.png',
    '5v5': '/s3-image/images/5v5.png',
    'streetfootball': '/s3-image/images/streetfootball.png',
    
    # New Cricket games
    'gully': '/s3-image/images/gully.png',
    'nets': '/s3-image/images/nets.png',
    'batnball': '/s3-image/images/batnball.png',
    'wickets': '/s3-image/images/wickets.png',
    'baltycric': '/s3-image/images/baltycric.png',
    'crickyworldcup': '/s3-image/images/crickyworldcup.png',
    
    # New Basketball games
    'dunk': '/s3-image/images/dunk.png',
    'slam': '/s3-image/images/slam.png',
    
    # New Hockey games
    'puck': '/s3-image/images/puck.png',
    'ice': '/s3-image/images/ice.png',
    
    # Tennis games
    'serve': '/s3-image/images/serve.png',
    'ace': '/s3-image/images/ace.png',
    'wimbledon': '/s3-image/images/wimbledon.png',
    'rally': '/s3-image/images/rally.png',
    'smash': '/s3-image/images/smash.png',
    'volley': '/s3-image/images/volley.png',
    'deuce': '/s3-image/images/deuce.png',
    
    # Baseball games
    'homerun': '/s3-image/images/homerun.png',
    'pitcher': '/s3-image/images/pitcher.png',
    'batter': '/s3-image/images/batter.png',
    'diamond': '/s3-image/images/diamond.png',
    'strike': '/s3-image/images/strike.png',
    'slider': '/s3-image/images/slider.png',
    'fastball': '/s3-image/images/fastball.png',
    
    # Golf games
    'driver': '/s3-image/images/driver.png',
    'putt': '/s3-image/images/putt.png',
    'eagle': '/s3-image/images/eagle.png',
    'birdie': '/s3-image/images/birdie.png',
    'fairway': '/s3-image/images/fairway.png',
    'green': '/s3-image/images/green.png',
    'tee': '/s3-image/images/tee.png',
    
    # Swimming games
    'freestyle': '/s3-image/images/freestyle.png',
    'butterfly': '/s3-image/images/butterfly.png',
    'backstroke': '/s3-image/images/backstroke.png',
    'breaststroke': '/s3-image/images/breaststroke.png',
    'relay': '/s3-image/images/relay.png',
    'dive': '/s3-image/images/dive.png',
    'lap': '/s3-image/images/lap.png',
    
    # Boxing games
    'jab': '/s3-image/images/jab.png',
    'hook': '/s3-image/images/hook.png',
    'uppercut': '/s3-image/images/uppercut.png',
    'knockout': '/s3-image/images/knockout.png',
    'round': '/s3-image/images/round.png',
    'gloves': '/s3-image/images/gloves.png',
    'ring': '/s3-image/images/ring.png',
    
    # Racing games
    'formula': '/s3-image/images/formula.png',
    'nasca': '/s3-image/images/nasca.png',
    'sprint': '/s3-image/images/sprint.png',
    'circuit': '/s3-image/images/circuit.png',
    'pole': '/s3-image/images/pole.png',
    'finish': '/s3-image/images/finish.png',
    'speed': '/s3-image/images/speed.png',
    
    # Volleyball games
    'spike': '/s3-image/images/spike.png',
    'block': '/s3-image/images/block.png',
    'dig': '/s3-image/images/dig.png',
    'set': '/s3-image/images/set.png',
    'net': '/s3-image/images/net.png',
    
    # Rugby games
    'scrum': '/s3-image/images/scrum.png',
    'try': '/s3-image/images/try.png',
    'tackle': '/s3-image/images/tackle.png',
    'lineout': '/s3-image/images/lineout.png',
    'ruck': '/s3-image/images/ruck.png',
    'maul': '/s3-image/images/maul.png',
    'conversion': '/s3-image/images/conversion.png',
    
    # Cycling games
    'climb': '/s3-image/images/climb.png',
    'peloton': '/s3-image/images/peloton.png',
    'stage': '/s3-image/images/stage.png',
    'gear': '/s3-image/images/gear.png',
    'wheel': '/s3-image/images/wheel.png',
    'tour': '/s3-image/images/tour.png',
    
    # Wrestling games
    'takedown': '/s3-image/images/takedown.png',
    'pin': '/s3-image/images/pin.png',
    'grapple': '/s3-image/images/grapple.png',
    'mat': '/s3-image/images/mat.png',
    'hold': '/s3-image/images/hold.png',
    'throw': '/s3-image/images/throw.png',
    'submission': '/s3-image/images/submission.png',
    
    # Skiing games
    'slalom': '/s3-image/images/slalom.png',
    'downhill': '/s3-image/images/downhill.png',
    'moguls': '/s3-image/images/moguls.png',
    'jump': '/s3-image/images/jump.png',
    'powder': '/s3-image/images/powder.png',
    'slope': '/s3-image/images/slope.png',
    'alpine': '/s3-image/images/alpine.png',
    
    # Sport category defaults
    'Football': '/s3-image/images/footy.png',
    'Cricket': '/s3-image/images/IPL.png',
    'Basketball': '/s3-image/images/court.png',
    'Hockey': '/s3-image/images/PC.png',
    'Tennis': '/s3-image/images/serve.png',
    'Baseball': '/s3-image/images/homerun.png',
    'Golf': '/s3-image/images/driver.png',
    'Swimming': '/s3-image/images/freestyle.png',
    'Boxing': '/s3-image/images/jab.png',
    'Racing': '/s3-image/images/formula.png',
    'Volleyball': '/s3-image/images/spike.png',
    'Rugby': '/s3-image/images/scrum.png',
    'Cycling': '/s3-image/images/sprint.png',
    'Wrestling': '/s3-image/images/takedown.png',
    'Skiing': '/s3-image/images/slalom.png'
}

def get_game_image_url(game_name, sport_category=None):
    """Get the image URL for a game using the same logic as app_v6.py"""
    # Try exact match first
    if game_name in GAME_IMAGES:
        return GAME_IMAGES[game_name]
    
    # Try sport category
    if sport_category and sport_category in GAME_IMAGES:
        return GAME_IMAGES[sport_category]
    
    # Default fallback
    return '/s3-image/images/footy.png'

@app.route('/s3-image/<path:key>')
def s3_image(key):
    """Serve S3 image content directly (from app_v6.py)"""
    try:
        # Validate input length
        is_valid, error = validate_input(key, input_type="image_path")
        if not is_valid:
            print(f"Invalid image path: {error}")
            return "Invalid image path", 400
            
        from botocore.client import Config
        s3 = boto3.client('s3', region_name=S3_REGION, config=Config(signature_version='s3v4'))
        
        # Get the S3 object
        response = s3.get_object(Bucket=S3_BUCKET, Key=key)
        
        # Get the content type
        content_type = response['ContentType']
        
        # Get the image data
        image_data = response['Body'].read()
        
        # Return the image with appropriate content type
        return image_data, 200, {'Content-Type': content_type}
    except Exception as e:
        print(f"Error getting S3 image {key}: {str(e)}")
        # Try to get a default image
        try:
            default_response = s3.get_object(Bucket=S3_BUCKET, Key='images/footy.png')
            default_content_type = default_response['ContentType']
            default_image_data = default_response['Body'].read()
            return default_image_data, 200, {'Content-Type': default_content_type}
        except Exception as e2:
            print(f"Error getting default image: {str(e2)}")
            # If all else fails, return a 404
            return "Image not found", 404


@app.route('/api/config')
def get_config():
    """Get current configuration"""
    try:
        config = load_config()
        return jsonify({'config': config})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/all-vectors')
def get_all_vectors():
    """Get all game vectors for visualization"""
    try:
        from recommendations import get_all_game_vectors
        vectors = get_all_game_vectors()
        return jsonify({'vectors': vectors})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/recommendations/<user_id>')
def get_user_recommendations(user_id):
    """Get simplified recommendations for a specific user with game images"""
    try:
        # Validate user_id
        is_valid, error = validate_input(user_id)
        if not is_valid:
            return jsonify({'error': f'Invalid user ID: {error}'}), 400

        result = get_recommendations_for_user(user_id)
        if result:
            # Add image URLs to recommendations
            recommendations = result.get('recommendations', {})
            
            # Add images to each recommendation category
            for category in ['most_played', 'favorite', 'location']:
                if category in recommendations:
                    for game in recommendations[category]:
                        game['image_url'] = get_game_image_url(game['game_name'], game.get('sport_category'))
            
            return jsonify(result)
        else:
            return jsonify({'error': 'No data found for user'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/recommendations/<user_id>/sport/<sport_name>')
def get_sport_recommendations(user_id, sport_name):
    """Get recommendations for a specific sport based on user history"""
    try:
        # Validate user_id
        is_valid, error = validate_input(user_id)
        if not is_valid:
            return jsonify({'error': f'Invalid user ID: {error}'}), 400

        # Validate sport_name
        is_valid, error = validate_input(sport_name)
        if not is_valid:
            return jsonify({'error': f'Invalid sport name: {error}'}), 400

        from recommendations import get_user_data_from_dynamodb, analyze_player_data, query_vector_index, generate_embeddings
        
        config = load_config()
        
        # Get user data
        player_data = get_user_data_from_dynamodb(user_id, config)
        if not player_data:
            return jsonify({'error': 'No data found for user'}), 404
        
        player_summary = analyze_player_data(player_data)
        if not player_summary:
            return jsonify({'error': 'Could not analyze player data'}), 500
        
        # Check if user has played this sport
        played_sports = [sport for sport, _ in player_summary['sport_distribution']]
        if sport_name not in played_sports:
            return jsonify({'error': f'User has not played {sport_name}'}), 400
        
        # Get played game names
        played_game_names = set(game for game, _ in player_summary['most_played_games'])
        
        # Generate recommendations for the specific sport
        query_text = f"Games similar to {sport_name} sports that are exciting and engaging"
        embeddings = generate_embeddings([query_text])
        
        if not embeddings:
            return jsonify({'error': 'Could not generate embeddings'}), 500
        
        bucket_name = config['resources']['s3_vector_bucket']
        index_name = config['resources']['s3_vector_index']
        
        results = query_vector_index(embeddings[0], bucket_name, index_name, sport_name)
        sport_recs = []
        seen_games = set()
        
        for result in results:
            game_name = result.get("metadata", {}).get("game_name")
            if game_name and game_name not in played_game_names and game_name not in seen_games:
                seen_games.add(game_name)
                game_rec = {
                    "game_name": game_name,
                    "sport_category": result.get("metadata", {}).get("category"),
                    "distance_score": result.get("distance", 1.0),
                    "similarity_score": 1.0 - result.get("distance", 1.0),
                    "image_url": get_game_image_url(game_name, result.get("metadata", {}).get("category"))
                }
                sport_recs.append(game_rec)
        
        return jsonify({
            'sport': sport_name,
            'percentage': player_summary['sport_percentages'].get(sport_name, 0),
            'recommendations': sport_recs[:5]  # Top 5 recommendations
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/pipeline')
def pipeline_page():
    """Pipeline management page"""
    return render_template('pipeline.html')





@app.route('/api/pipeline/start', methods=['POST'])
def start_pipeline():
    """Start the integration pipeline with user configuration"""
    global pipeline_status
    
    if pipeline_status['running']:
        return jsonify({'error': 'Pipeline is already running'}), 400
    
    # Get configuration from request
    config_data = request.get_json()
    if not config_data:
        return jsonify({'error': 'Configuration data required'}), 400
    
    # Save configuration
    try:
        save_pipeline_config(config_data)
    except Exception as e:
        return jsonify({'error': f'Failed to save configuration: {str(e)}'}), 500
    
    # Reset status
    pipeline_status.update({
        'running': True,
        'step': 'Starting pipeline...',
        'progress': 0,
        'logs': [],
        'completed': False,
        'error': None,
        'completion_time': None
    })
    save_pipeline_status()
    
    # Start pipeline in background thread
    thread = threading.Thread(target=run_pipeline)
    thread.daemon = True
    thread.start()
    
    return jsonify({'message': 'Pipeline started'})


def save_pipeline_config(config_data):
    """Save pipeline configuration to file"""
    from datetime import datetime
    import boto3
    
    project_name = config_data['project_name']
    region = config_data['region']
    
    # Generate date suffix (DDMMHH + account ID format) - same as config.py
    try:
        sts_client = boto3.client('sts', region_name=region)
        account_id = sts_client.get_caller_identity()['Account'][-4:]  # Last 4 digits
        date_suffix = datetime.now().strftime("%d%m%H") + account_id
    except Exception as e:
        # Fallback to simple date format if AWS call fails
        date_suffix = datetime.now().strftime("%d%m%H%M")
    
    config = {
        "num_records": config_data['num_records'],
        "num_players": config_data.get('num_players', 50),
        "project_name": project_name,
        "region": region,
        "date_suffix": date_suffix,
        "resources": {
            "s3_bucket": f"personlisationdemos3{project_name}{date_suffix}",
            "s3_vector_index": f"personlisationdemoindex{project_name}{date_suffix}",
            "s3_vector_bucket": f"personlisationdemos3vector{project_name}{date_suffix}",
            "glue_job": f"personlisationdemo-{project_name}-glue-{date_suffix}",
            "dynamodb_table": f"personlisationdemodynamo{project_name}{date_suffix}",
            "s3_tables_db": f"personlisationdemo{project_name}db{date_suffix}",
            "s3_tables_table": f"personlisationdemo{project_name}table{date_suffix}",
            "s3_tables_bucket": f"personlisationdemos3tablebucket{project_name}{date_suffix}"
        }
    }
    

    
    with open("pipeline_config.json", "w") as f:
        json.dump(config, f, indent=2)
    
    return config











@app.route('/api/pipeline/status')
def get_pipeline_status():
    """Get current pipeline status"""
    global pipeline_status
    
    # Check temp file for step updates
    try:
        with open('temppipelinestatusconfig.txt', 'r') as f:
            temp_step = f.read().strip()
            if temp_step and temp_step != pipeline_status.get('temp_step'):
                pipeline_status['temp_step'] = temp_step
                
                # Update progress based on step
                if temp_step == 'Vectors Ready':
                    pipeline_status['progress'] = 87  # Vectors ready, Glue still running
                    pipeline_status['step'] = 'Vectors ready! Glue ETL processing...'
                elif temp_step == 'Glue ETL Processing':
                    pipeline_status['progress'] = 90
                    pipeline_status['step'] = 'Step 8/8: Glue ETL Processing'
                elif temp_step == 'Glue ETL Processing Complete':
                    pipeline_status['progress'] = 95
                    pipeline_status['step'] = 'Glue ETL completed successfully'
                elif temp_step == 'Pipeline Complete':
                    pipeline_status['completed'] = True
                    pipeline_status['running'] = False
                    pipeline_status['progress'] = 100
                    pipeline_status['step'] = 'Pipeline completed successfully!'
                    if not pipeline_status.get('completion_time'):
                        pipeline_status['completion_time'] = time.strftime('%Y-%m-%d %H:%M:%S')
                elif temp_step == 'Glue ETL Processing Failed':
                    pipeline_status['error'] = 'Glue ETL job failed'
                    pipeline_status['running'] = False
                    pipeline_status['progress'] = 87  # Keep at vectors ready level
                    pipeline_status['step'] = 'Vectors ready, but Glue ETL failed'
    except FileNotFoundError:
        pass
    
    return jsonify(pipeline_status)

@app.route('/api/glue-job-url')
def get_glue_job_url():
    """Get Glue job monitoring URL"""
    try:
        config = load_config()
        region = config['region']
        job_name = config['resources']['glue_job']
        
        # Get latest job run ID
        glue_client = boto3.client('glue', region_name=region)
        response = glue_client.get_job_runs(JobName=job_name, MaxResults=1)
        
        if response['JobRuns']:
            job_run_id = response['JobRuns'][0]['Id']
            glue_url = f"https://{region}.console.aws.amazon.com/gluestudio/home?region={region}#/job/{job_name}/run/{job_run_id}"
            return jsonify({'url': glue_url, 'job_name': job_name, 'region': region})
        else:
            return jsonify({'error': 'No job runs found'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/pipeline/reset', methods=['POST'])
def reset_pipeline():
    """Reset pipeline status to allow new runs"""
    global pipeline_status
    
    pipeline_status.update({
        'running': False,
        'step': '',
        'progress': 0,
        'logs': [],
        'completed': False,
        'error': None,
        'completion_time': None
    })
    save_pipeline_status()
    
    return jsonify({'message': 'Pipeline status reset'})

@app.route('/api/cleanup/list')
def list_cleanup_resources():
    """List all AWS resources that will be deleted during cleanup"""
    try:
        config = load_config()
        resources = [
            {'type': 'S3 Bucket', 'name': config['resources']['s3_bucket']},
            {'type': 'S3 Vector Bucket', 'name': config['resources']['s3_vector_bucket']},
            {'type': 'S3 Vector Index', 'name': config['resources']['s3_vector_index']},
            {'type': 'DynamoDB Table', 'name': config['resources']['dynamodb_table']},
            {'type': 'S3 Tables Bucket', 'name': config['resources'].get('s3_tables_bucket', 'N/A')},
            {'type': 'S3 Tables Database', 'name': config['resources'].get('s3_tables_db', 'N/A')},
            {'type': 'S3 Tables Table', 'name': config['resources'].get('s3_tables_table', 'N/A')},
            {'type': 'Glue Job', 'name': config['resources']['glue_job']},
            {'type': 'IAM Role', 'name': f"personlisationdemo{config['project_name']}-glue-role"}
        ]
        return jsonify({'resources': resources})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

app.route('/api/s3tables/choice', methods=['POST'])
def set_s3tables_choice():
    """Set S3 Tables bucket choice for pipeline"""
    try:
        data = request.get_json()
        choice = data.get('choice')
        bucket_choice = data.get('bucket_choice')
        
        # Save choice to file for create_s3tables_bucket.py to read
        if choice:
            with open('s3tables_choice.txt', 'w') as f:
                f.write(str(choice))
        
        if bucket_choice:
            with open('s3tables_bucket_choice.txt', 'w') as f:
                f.write(str(bucket_choice))
        
        return jsonify({'message': 'Choice saved'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/cleanup', methods=['POST'])
def cleanup_resources():
    """Clean up all AWS resources"""
    try:
        # Run cleanup script
        process = subprocess.run(
            ['python3', 'cleanup.py'],
            capture_output=True,
            text=True,
            timeout=300
        )
        
        if process.returncode == 0:
            return jsonify({
                'success': True,
                'message': 'Resources cleaned up successfully',
                'output': process.stdout
            })
        else:
            return jsonify({
                'success': False,
                'message': 'Cleanup completed with warnings',
                'output': process.stdout,
                'error': process.stderr
            })
            
    except subprocess.TimeoutExpired:
        return jsonify({
            'success': False,
            'message': 'Cleanup timed out',
            'error': 'Operation took too long'
        }), 500
    except Exception as e:
        return jsonify({
            'success': False,
            'message': 'Cleanup failed',
            'error': str(e)
        }), 500

def write_step_status(step_name):
    """Write current step to temp file"""
    with open('temppipelinestatusconfig.txt', 'w') as f:
        f.write(step_name)

def run_pipeline():
    """Run the integration pipeline in background"""
    global pipeline_status
    
    steps = [
        ('Configuration Setup', 'python3 config.py', 10),
        ('Data Generation', 'python3 data_generator.py', 20),
        ('DynamoDB Loading', 'python3 dynamodb_loader.py', 30),
        ('Vector Storage', 'python3 fixed_vector_storage.py', 40),
        ('Vector Ingestion', 'python3 ingest_vectors.py', 50),
        ('S3 Tables Setup', 'python3 create_s3tables_bucket.py', 60),
        ('Glue Role Setup', 'python3 create_glue_role.py', 70),
        ('Glue ETL Processing', 'python3 glue_etl_complete.py', 80),

    ]
    
    try:
        for i, (step_name, command, progress) in enumerate(steps):
            pipeline_status['step'] = f'Step {i+1}/8: {step_name}'
            pipeline_status['progress'] = progress
            pipeline_status['logs'].append(f'Starting: {step_name}')
            write_step_status(step_name)
            
            # Skip config step for web-based run - config already saved
            if 'config.py' in command:
                pipeline_status['logs'].append('Using web-provided configuration')
                save_pipeline_status()
                time.sleep(1)
                continue
            

            
            # Run command with timeout
            try:
                process = subprocess.Popen(
                    command, shell=True, 
                    stdout=subprocess.PIPE, 
                    stderr=subprocess.STDOUT,
                    universal_newlines=True
                )
                
                # Capture output and maintain progress
                for line in iter(process.stdout.readline, ''):
                    if line.strip():
                        pipeline_status['logs'].append(line.strip())
                        # Keep only last 50 log lines
                        if len(pipeline_status['logs']) > 50:
                            pipeline_status['logs'] = pipeline_status['logs'][-50:]
                        
                        # Save status more frequently for long-running steps
                        if 'glue_etl_complete' in command:
                            # For Glue jobs, save every 5 lines to prevent UI freezing
                            if len(pipeline_status['logs']) % 5 == 0:
                                save_pipeline_status()
                        else:
                            # Save status after each log line for other steps
                            save_pipeline_status()
                
                # Wait for process with timeout
                try:
                    process.wait(timeout=300)  # 5 minute timeout per step
                except subprocess.TimeoutExpired:
                    pipeline_status['logs'].append(f'⚠️ Step {step_name} timed out after 5 minutes')
                    process.kill()
                    process.wait()
                
                # Always save status after process completion
                save_pipeline_status()
                
            except Exception as e:
                pipeline_status['logs'].append(f'❌ Error in step {step_name}: {str(e)}')
                save_pipeline_status()
                process = type('obj', (object,), {'returncode': 1})()
            
            # Ensure progress is maintained after command completion
            pipeline_status['progress'] = progress
            pipeline_status['logs'].append(f'Completed: {step_name}')
            save_pipeline_status()
            
            if process.returncode != 0:
                # Allow some steps to fail gracefully
                if 'glue_etl_complete' in command:
                    pipeline_status['logs'].append(f'⚠️ {step_name} may have issues but continuing...')
                else:
                    pipeline_status['error'] = f'Failed at step: {step_name}'
                    pipeline_status['running'] = False
                    save_pipeline_status()
                    return
            
            pipeline_status['logs'].append(f'Completed: {step_name}')
        
        # Pipeline completed successfully (vectors ready, Glue job running in background)
        write_step_status('Vectors Ready')
        pipeline_status['completed'] = True
        pipeline_status['running'] = False
        pipeline_status['step'] = 'Vectors ready! Glue job running in background...'
        pipeline_status['logs'].append('🎉 Vectors ready for recommendations!')
        pipeline_status['logs'].append('📊 Glue ETL job running in background for S3 Tables analytics')

        pipeline_status['completion_time'] = time.strftime('%Y-%m-%d %H:%M:%S')
        save_pipeline_status()
        
    except Exception as e:
        pipeline_status['error'] = str(e)
        pipeline_status['running'] = False
        pipeline_status['logs'].append(f'Error: {str(e)}')
        save_pipeline_status()

def get_public_ip():
    """Get EC2 instance public IP"""
    try:
        import subprocess
        # Try IMDSv2 first
        token_result = subprocess.run(
            ["curl", "-s", "-X", "PUT", "--connect-timeout", "2", "--max-time", "3",
             "-H", "X-aws-ec2-metadata-token-ttl-seconds: 21600",
             "http://169.254.169.254/latest/api/token"],
            capture_output=True, text=True
        )
        
        if token_result.returncode == 0 and token_result.stdout.strip():
            # Use IMDSv2
            token = token_result.stdout.strip()
            response = subprocess.run(
                ["curl", "-s", "--connect-timeout", "2", "--max-time", "3",
                 "-H", f"X-aws-ec2-metadata-token: {token}",
                 "http://169.254.169.254/latest/meta-data/public-ipv4"],
                capture_output=True, text=True
            )
        else:
            # Fallback to IMDSv1
            response = subprocess.run(
                ["curl", "-s", "--connect-timeout", "2", "--max-time", "3",
                 "http://169.254.169.254/latest/meta-data/public-ipv4"],
                capture_output=True, text=True
            )
        
        output = response.stdout.strip()

        return output if (
            response.returncode == 0 and 
            output and 
            not output.startswith('<?xml') and  # Avoid XML error pages
            all(part.isdigit() for part in output.split('.'))  # Validate IP format
        ) else None
    except:
        return None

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

def configure_security_group():
    """Configure security group to allow HTTP traffic on port 80"""
    try:
        import requests
        # Get instance metadata
        instance_id = requests.get('http://169.254.169.254/latest/meta-data/instance-id', timeout=2).text
        
        ec2 = boto3.client('ec2')
        
        # Get instance security groups
        response = ec2.describe_instances(InstanceIds=[instance_id])
        security_groups = response['Reservations'][0]['Instances'][0]['SecurityGroups']
        
        # Get IP range from user
        ip_range = get_ip_range()
        print(f"🔒 Using IP range: {ip_range}")
        
        for sg in security_groups:
            sg_id = sg['GroupId']
            
            # Check if port 80 is already open for the specific IP range
            sg_details = ec2.describe_security_groups(GroupIds=[sg_id])
            rules = sg_details['SecurityGroups'][0]['IpPermissions']
            
            port_80_open = any(
                rule.get('FromPort') == 80 and 
                rule.get('ToPort') == 80 and
                any(ip_rule['CidrIp'] == ip_range for ip_rule in rule.get('IpRanges', []))
                for rule in rules
            )
            
            if not port_80_open:
                try:
                    ec2.authorize_security_group_ingress(
                        GroupId=sg_id,
                        IpPermissions=[
                            {
                                'IpProtocol': 'tcp',
                                'FromPort': 80,
                                'ToPort': 80,
                                'IpRanges': [{'CidrIp': ip_range}]
                            }
                        ]
                    )
                    print(f"✅ Opened port 80 in security group {sg_id} for {ip_range}")
                except Exception as e:
                    if "already exists" not in str(e):
                        print(f"⚠️  Could not open port 80 in security group {sg_id}: {e}")
            else:
                print(f"✅ Port 80 already open in security group {sg_id} for {ip_range}")
                
    except Exception as e:
        print(f"⚠️  Could not configure security groups: {e}")
        print("   Please manually ensure port 80 is open in your EC2 security group")

if __name__ == '__main__':
    # Load existing pipeline status on startup
    load_pipeline_status()
    
    # Get public IP and configure security groups
    public_ip = get_public_ip()
    
    if public_ip:
        print("\n🚀 Sports Recommendation System - EC2 Deployment")
        print(f"📊 Recommendations: http://{public_ip}")
        print(f"⚙️  Pipeline Management: http://{public_ip}/pipeline")
        print("\n🔧 Configuring security groups...")
        print("\n🔧 Opening port 80 by configuring the security group. This will open port 80 on all EC2 instances with this Security Group")
        configure_security_group()
        print("\n" + "="*50)
        print(f"🌐 Access your application at: http://{public_ip}")
        print("="*50)
        
        # Run on port 80 for EC2
        app.run(debug=False, host='127.0.0.1', port=80)
    else:
        # Fallback for local development
        import socket
        hostname = socket.getfqdn()
        print("\n🚀 Sports Recommendation System - Local Development")
        print(f"📊 Recommendations: http://{hostname}:8081")
        print(f"⚙️  Pipeline Management: http://{hostname}:8081/pipeline")
        print("\n" + "="*50)
        app.run(debug=True, host='127.0.0.1', port=8081)