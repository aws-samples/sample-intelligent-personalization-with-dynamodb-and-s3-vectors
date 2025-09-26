import boto3
import json
from collections import Counter
from config import load_config

def generate_embeddings(texts):
    """Generate embeddings using Bedrock."""
    config = load_config()
    bedrock = boto3.client('bedrock-runtime', region_name=config['region'])
    embeddings = []
    
    for text in texts:
        try:
            response = bedrock.invoke_model(
                modelId="amazon.titan-embed-text-v2:0",
                body=json.dumps({"inputText": text})
            )
            response_body = json.loads(response["body"].read())
            embedding = response_body["embedding"][:128]
            embeddings.append(embedding)
        except Exception as e:
            print(f"Error generating embedding: {e}")
            return None
    
    return embeddings

def get_user_data_from_dynamodb(user_id, config):
    """Get user betting data from DynamoDB."""
    dynamodb = boto3.resource('dynamodb', region_name=config['region'])
    table = dynamodb.Table(config['resources']['dynamodb_table'])
    
    try:
        response = table.scan(
            FilterExpression=boto3.dynamodb.conditions.Attr('user_id').eq(user_id)
        )
        
        # Convert DynamoDB format to expected format
        player_data = []
        for item in response['Items']:
            player_data.append({
                'player_name': item['user_id'],
                'player_location': item.get('location', 'Unknown'),
                'player_fav_sport': item.get('category', 'Football'),
                'sport_category': item.get('category', 'Football'),
                'game_name': item.get('game_name', 'unknown')
            })
        
        return player_data
    except Exception as e:
        print(f"Error getting user data: {e}")
        return []

def analyze_player_data(player_data):
    """Analyze player data to find most played sport and games."""
    if not player_data:
        return None
    
    sport_counter = Counter()
    game_counter = Counter()
    
    for record in player_data:
        sport_counter[record['sport_category']] += 1
        game_counter[record['game_name']] += 1
    
    most_common_sports = sport_counter.most_common()
    most_played_games = game_counter.most_common()
    
    fav_sport = player_data[0]['player_fav_sport']
    
    total_games = len(player_data)
    sport_percentages = {sport: count/total_games*100 for sport, count in sport_counter.items()}
    
    return {
        'player_name': player_data[0]['player_name'],
        'player_location': player_data[0]['player_location'],
        'favorite_sport': fav_sport,
        'most_played_sport': most_common_sports[0][0],
        'sport_distribution': most_common_sports,
        'sport_percentages': sport_percentages,
        'most_played_games': most_played_games[:10],
        'played_games': list(game_counter.keys()),
        'total_games_played': total_games
    }

def query_vector_index(embedding, bucket_name, index_name, sport_category=None):
    """Query vector index for similar games using boto3 with optional sport filtering."""
    print(f"\n🔍 Searching for {sport_category or 'all'} games...")
    
    try:
        config = load_config()
        s3vectors = boto3.client("s3vectors", region_name=config['region'])
        
        query_params = {
            "vectorBucketName": bucket_name,
            "indexName": index_name,
            "queryVector": {"float32": embedding},
            "topK": 10,  # Change this number (1-30)
            "returnDistance": True,
            "returnMetadata": True
        }
        
        # Add sport category filter if provided
        if sport_category:
            query_params["filter"] = {"category": sport_category}
            print(f"🎯 Filtering for {sport_category} games only")
        
        response = s3vectors.query_vectors(**query_params)
        results = response.get("vectors", [])
        
        print(f"✅ Found {len(results)} similar games")
        return results
    
    except Exception as e:
        print(f"❌ Vector search failed: {str(e)}")
        return []

def recommend_games(player_summary, played_games, bucket_name, index_name, include_other_sports=False):
    """Recommend games based on player's playing history - simplified version."""
    if not player_summary:
        return {}
    
    recommendations = {}
    most_played_sport = player_summary['most_played_sport']
    favorite_sport = player_summary['favorite_sport']
    
    print(f"\n🧠 ANALYZING YOUR GAMING PREFERENCES")
    print("=" * 60)
    print(f"🏆 Most played sport: {most_played_sport}")
    print(f"❤️  Favorite sport: {favorite_sport}")
    print(f"📈 Total games played: {player_summary['total_games_played']}")
    
    # Get played game names
    played_game_names = set(game for game, _ in player_summary['most_played_games'])
    
    # 1. Most Played Sport Recommendations
    print(f"\n🎯 Finding {most_played_sport} games (most played sport)...")
    query_text = f"Games similar to {most_played_sport} sports that are exciting and engaging"
    embeddings = generate_embeddings([query_text])
    
    if embeddings:
        results = query_vector_index(embeddings[0], bucket_name, index_name, most_played_sport)
        most_played_recs = []
        seen_games = set()
        
        for result in results:
            game_name = result.get("metadata", {}).get("game_name")
            if game_name and game_name not in played_game_names and game_name not in seen_games:
                seen_games.add(game_name)
                most_played_recs.append({
                    "game_name": game_name,
                    "sport_category": result.get("metadata", {}).get("category"),
                    "distance_score": result.get("distance", 1.0),
                    "similarity_score": 1.0 - result.get("distance", 1.0)
                })
        
        recommendations['most_played'] = most_played_recs
        print(f"✅ Found {len(most_played_recs)} {most_played_sport} recommendations")
    
    # 2. Favorite Sport Recommendations (if different)
    if favorite_sport != most_played_sport:
        print(f"\n❤️  Finding {favorite_sport} games (favorite sport)...")
        query_text = f"Games similar to {favorite_sport} sports that are exciting and engaging"
        embeddings = generate_embeddings([query_text])
        
        if embeddings:
            results = query_vector_index(embeddings[0], bucket_name, index_name, favorite_sport)
            favorite_recs = []
            seen_games = set()
            
            for result in results:
                game_name = result.get("metadata", {}).get("game_name")
                if game_name and game_name not in played_game_names and game_name not in seen_games:
                    seen_games.add(game_name)
                    favorite_recs.append({
                        "game_name": game_name,
                        "sport_category": result.get("metadata", {}).get("category"),
                        "distance_score": result.get("distance", 1.0),
                        "similarity_score": 1.0 - result.get("distance", 1.0)
                    })
            
            recommendations['favorite'] = favorite_recs
            print(f"✅ Found {len(favorite_recs)} {favorite_sport} recommendations")
    
    # 3. Location-based Recommendations
    player_location = player_summary['player_location']
    print(f"\n🌍 Finding popular games in {player_location}...")
    query_text = f"Popular and trending sports games played in {player_location}"
    embeddings = generate_embeddings([query_text])
    
    if embeddings:
        results = query_vector_index(embeddings[0], bucket_name, index_name)  # No sport filter
        location_recs = []
        seen_games = set()
        
        for result in results:
            game_name = result.get("metadata", {}).get("game_name")
            if game_name and game_name not in played_game_names and game_name not in seen_games:
                seen_games.add(game_name)
                location_recs.append({
                    "game_name": game_name,
                    "sport_category": result.get("metadata", {}).get("category"),
                    "distance_score": result.get("distance", 1.0),
                    "similarity_score": 1.0 - result.get("distance", 1.0)
                })
        
        recommendations['location'] = location_recs[:5]  # Top 5 location-based
        print(f"✅ Found {len(location_recs)} popular games in {player_location}")
    
    # 4. Other Sports Recommendations (only if requested)
    if include_other_sports:
        other_sports = [sport for sport, _ in player_summary['sport_distribution'] 
                       if sport != most_played_sport and sport != favorite_sport]
        
        if other_sports:
            other_recommendations = {}
            
            for sport in other_sports:
                sport_percentage = player_summary['sport_percentages'][sport]
                if sport_percentage >= 5.0:  # At least 5% of games
                    print(f"\n🎮 Finding {sport} games ({sport_percentage:.1f}% of your games)...")
                    query_text = f"Games similar to {sport} sports that are exciting and engaging"
                    embeddings = generate_embeddings([query_text])
                    
                    if embeddings:
                        results = query_vector_index(embeddings[0], bucket_name, index_name, sport)
                        sport_recs = []
                        seen_games = set()
                        
                        for result in results:
                            game_name = result.get("metadata", {}).get("game_name")
                            if game_name and game_name not in played_game_names and game_name not in seen_games:
                                seen_games.add(game_name)
                                sport_recs.append({
                                    "game_name": game_name,
                                    "sport_category": result.get("metadata", {}).get("category"),
                                    "distance_score": result.get("distance", 1.0),
                                    "similarity_score": 1.0 - result.get("distance", 1.0)
                                })
                        
                        if sport_recs:
                            other_recommendations[sport] = sport_recs
                            print(f"✅ Found {len(sport_recs)} {sport} recommendations")
            
            if other_recommendations:
                recommendations['other'] = other_recommendations
    
    return recommendations

def get_all_game_vectors():
    """Get all game vectors from the vector database for visualization."""
    config = load_config()
    
    try:
        s3vectors = boto3.client("s3vectors", region_name=config['region'])
        bucket_name = config['resources']['s3_vector_bucket']
        index_name = config['resources']['s3_vector_index']
        
        # Query with a generic embedding to get all vectors
        query_text = "sports games"
        embeddings = generate_embeddings([query_text])
        
        if not embeddings:
            return []
        
        response = s3vectors.query_vectors(
            vectorBucketName=bucket_name,
            indexName=index_name,
            queryVector={"float32": embeddings[0]},
            topK=30,  # Get more vectors for visualization
            returnDistance=True,
            returnMetadata=True
        )
        
        vectors = []
        for result in response.get("vectors", []):
            metadata = result.get("metadata", {})
            vectors.append({
                "game_name": metadata.get("game_name", "Unknown"),
                "sport_category": metadata.get("category", "Unknown"),
                "distance": result.get("distance", 1.0),
                "vector": result.get("vector", [])
            })
        
        return vectors
        
    except Exception as e:
        print(f"Error getting all vectors: {e}")
        return []

def get_recommendations_for_user(user_id):
    """Main function to get recommendations for a specific user."""
    config = load_config()
    
    print(f"Getting recommendations for user: {user_id}")
    
    # Get user data from DynamoDB
    player_data = get_user_data_from_dynamodb(user_id, config)
    
    if not player_data:
        print(f"No data found for user: {user_id}")
        return None
    
    # Analyze player data
    player_summary = analyze_player_data(player_data)
    
    if not player_summary:
        print("Could not analyze player data")
        return None
    
    print(f"Player Summary:")
    print(f"  Name: {player_summary['player_name']}")
    print(f"  Most played sport: {player_summary['most_played_sport']}")
    print(f"  Favorite sport: {player_summary['favorite_sport']}")
    print(f"  Total games played: {player_summary['total_games_played']}")
    
    # Get recommendations
    bucket_name = config['resources']['s3_vector_bucket']
    index_name = config['resources']['s3_vector_index']
    
    recommendations = recommend_games(
        player_summary, 
        player_summary['played_games'], 
        bucket_name, 
        index_name,
        include_other_sports=False  # Only show main recommendations initially
    )
    
    # Store additional data for potential other sport recommendations
    other_sports = [sport for sport, _ in player_summary['sport_distribution'] 
                   if sport != player_summary['most_played_sport'] and sport != player_summary['favorite_sport']]
    
    recommendations['available_other_sports'] = [
        {'sport': sport, 'percentage': player_summary['sport_percentages'][sport]}
        for sport in other_sports if player_summary['sport_percentages'][sport] >= 5.0
    ]
    
    return {
        'player_summary': player_summary,
        'recommendations': recommendations
    }

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) != 2:
        print("Usage: python3 recommendations.py <user_id>")
        print("Example: python3 recommendations.py user_123")
        sys.exit(1)
    
    user_id = sys.argv[1]
    result = get_recommendations_for_user(user_id)
    
    if result:
        from table_logger import TableLogger
        
        print("\n" + "="*80)
        print(f"GAME RECOMMENDATIONS FOR {user_id.upper()}")
        print("="*80)
        
        # Player summary table
        summary_logger = TableLogger("PLAYER PROFILE", {
            "Attribute": 20,
            "Value": 25,
            "Details": 30
        })
        summary_logger.print_header()
        
        player = result['player_summary']
        summary_logger.add_row(
            attribute="Name",
            value=player['player_name'],
            details=f"Location: {player['player_location']}"
        )
        summary_logger.add_row(
            attribute="Most Played Sport",
            value=player['most_played_sport'],
            details=f"{player['sport_percentages'][player['most_played_sport']]:.1f}% of games"
        )
        summary_logger.add_row(
            attribute="Favorite Sport",
            value=player['favorite_sport'],
            details="Personal preference"
        )
        summary_logger.add_row(
            attribute="Total Games",
            value=str(player['total_games_played']),
            details=f"Across {len(player['sport_distribution'])} sports"
        )
        
        recs = result['recommendations']
        
        # Most played sport recommendations
        if 'most_played' in recs and recs['most_played']:
            rec_logger = TableLogger(f"RECOMMENDATIONS - {player['most_played_sport'].upper()} (Most Played)", {
                "Rank": 6,
                "Game Name": 15,
                "Sport": 12,
                "Distance": 10,
                "Similarity": 12,
                "Reason": 25
            })
            rec_logger.print_header()
            
            for i, game in enumerate(recs['most_played'][:5], 1):
                rec_logger.add_row(
                    rank=f"#{i}",
                    game_name=game['game_name'],
                    sport=game['sport_category'],
                    distance=f"{game.get('distance_score', 0):.3f}",
                    similarity=f"{game.get('similarity_score', 0):.3f}",
                    reason=f"Most played sport match"
                )
        
        # Favorite sport recommendations
        if 'favorite' in recs and recs['favorite'] and player['favorite_sport'] != player['most_played_sport']:
            fav_logger = TableLogger(f"RECOMMENDATIONS - {player['favorite_sport'].upper()} (Favorite)", {
                "Rank": 6,
                "Game Name": 15,
                "Sport": 12,
                "Distance": 10,
                "Similarity": 12,
                "Reason": 25
            })
            fav_logger.print_header()
            
            for i, game in enumerate(recs['favorite'][:5], 1):
                fav_logger.add_row(
                    rank=f"#{i}",
                    game_name=game['game_name'],
                    sport=game['sport_category'],
                    distance=f"{game.get('distance_score', 0):.3f}",
                    similarity=f"{game.get('similarity_score', 0):.3f}",
                    reason=f"Favorite sport match"
                )
        
        # Other sports recommendations
        if 'other' in recs and recs['other']:
            for sport, sport_recs in recs['other'].items():
                other_logger = TableLogger(f"RECOMMENDATIONS - {sport.upper()} (Other Sport)", {
                    "Rank": 6,
                    "Game Name": 15,
                    "Sport": 12,
                    "Distance": 10,
                    "Similarity": 12,
                    "Reason": 25
                })
                other_logger.print_header()
                
                for i, game in enumerate(sport_recs[:3], 1):
                    other_logger.add_row(
                        rank=f"#{i}",
                        game_name=game['game_name'],
                        sport=game['sport_category'],
                        distance=f"{game.get('distance_score', 0):.3f}",
                        similarity=f"{game.get('similarity_score', 0):.3f}",
                        reason=f"You've played {sport}"
                    )
        
        # Cross-sport recommendations
        if 'cross_sport' in recs and recs['cross_sport']:
            cross_logger = TableLogger("RECOMMENDATIONS - CROSS-SPORT (Discover New)", {
                "Rank": 6,
                "Game Name": 15,
                "Sport": 12,
                "Distance": 10,
                "Similarity": 12,
                "Reason": 25
            })
            cross_logger.print_header()
            
            for i, game in enumerate(recs['cross_sport'][:5], 1):
                cross_logger.add_row(
                    rank=f"#{i}",
                    game_name=game['game_name'],
                    sport=game['sport_category'],
                    distance=f"{game.get('distance_score', 0):.3f}",
                    similarity=f"{game.get('similarity_score', 0):.3f}",
                    reason=f"New sport to explore"
                )
        
        print("\n" + "="*80)
        print("✅ DETAILED RECOMMENDATIONS COMPLETE")
        print("="*80)
        print("\n📊 RECOMMENDATION SUMMARY:")
        if 'most_played' in recs:
            print(f"  🏆 {player['most_played_sport']}: {len(recs['most_played'])} games")
        if 'favorite' in recs:
            print(f"  ❤️  {player['favorite_sport']}: {len(recs['favorite'])} games")
        if 'other' in recs:
            for sport, sport_recs in recs['other'].items():
                print(f"  🎮 {sport}: {len(sport_recs)} games")
        if 'cross_sport' in recs:
            print(f"  🌐 Cross-sport: {len(recs['cross_sport'])} games")
        print("\n📝 Distance = cosine distance (lower = more similar)")
        print("📝 Similarity = 1 - distance (higher = more similar)")
    else:
        print("\n" + "="*80)
        print(f"❌ NO DATA FOUND FOR USER: {user_id.upper()}")
        print("="*80)
        print("\nPossible reasons:")
        print("  • User has no gaming history in DynamoDB")
        print("  • User ID doesn't exist in the dataset")
        print("  • Database connection issues")
        print("\n💡 Try with available users from the dataset")