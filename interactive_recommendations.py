import boto3
import json
from collections import Counter
from config import load_config
from recommendations import get_recommendations_for_user

def get_available_users(config):
    """Get list of available users from DynamoDB."""
    dynamodb = boto3.resource('dynamodb', region_name=config['region'])
    table = dynamodb.Table(config['resources']['dynamodb_table'])
    
    try:
        # Scan to get unique user_ids
        response = table.scan(
            ProjectionExpression='user_id'
        )
        
        users = set()
        for item in response['Items']:
            users.add(item['user_id'])
        
        # Handle pagination if needed
        while 'LastEvaluatedKey' in response:
            response = table.scan(
                ProjectionExpression='user_id',
                ExclusiveStartKey=response['LastEvaluatedKey']
            )
            for item in response['Items']:
                users.add(item['user_id'])
        
        return sorted(list(users))
    
    except Exception as e:
        print(f"Error getting users: {e}")
        return []

def display_users_menu(users):
    """Display available users in a formatted menu."""
    print("\n" + "="*80)
    print("AVAILABLE USERS FOR RECOMMENDATIONS")
    print("="*80)
    
    # Display in columns
    cols = 3
    for i in range(0, len(users), cols):
        row = users[i:i+cols]
        formatted_row = []
        for j, user in enumerate(row):
            formatted_row.append(f"{i+j+1:2d}. {user:<25}")
        print("  ".join(formatted_row))
    
    print("="*80)
    print(f"Total users available: {len(users)}")

def get_user_choice(users):
    """Get user selection interactively."""
    while True:
        try:
            print(f"\nSelect a user (1-{len(users)}), enter name directly, or type 'exit':")
            choice = input("Your choice: ").strip()
            
            # Check for exit
            if choice.lower() == 'exit':
                return 'exit'
            
            # Check if it's a number
            if choice.isdigit():
                idx = int(choice) - 1
                if 0 <= idx < len(users):
                    return users[idx]
                else:
                    print(f"❌ Please enter a number between 1 and {len(users)}")
                    continue
            
            # Check if it's a direct name match
            if choice in users:
                return choice
            
            # Check for partial matches
            matches = [user for user in users if choice.lower() in user.lower()]
            if len(matches) == 1:
                print(f"✅ Found match: {matches[0]}")
                return matches[0]
            elif len(matches) > 1:
                print(f"❌ Multiple matches found: {', '.join(matches[:5])}")
                print("Please be more specific.")
                continue
            else:
                print(f"❌ User '{choice}' not found. Please select from the list above.")
                continue
                
        except KeyboardInterrupt:
            print("\n❌ Cancelled by user")
            return None
        except Exception as e:
            print(f"❌ Error: {e}")
            continue

def main():
    """Interactive recommendations main function."""
    print("\n" + "="*80)
    print("INTERACTIVE SPORTS GAMING RECOMMENDATIONS")
    print("="*80)
    
    # Load configuration
    try:
        config = load_config()
    except Exception as e:
        print(f"❌ Error loading configuration: {e}")
        return
    
    print("🔍 Loading available users from DynamoDB...")
    users = get_available_users(config)
    
    if not users:
        print("❌ No users found in the database.")
        print("💡 Make sure the pipeline has been run and data is loaded to DynamoDB.")
        return
    
    # Display users menu
    display_users_menu(users)
    
    # Continuous recommendation loop
    while True:
        print("\n" + "-"*80)
        print("💡 Enter 'exit' to quit the recommendations system")
        print("-"*80)
        
        # Get user choice
        selected_user = get_user_choice(users)
        
        if not selected_user:
            print("❌ No user selected. Exiting...")
            break
        
        if selected_user.lower() == 'exit':
            print("👋 Exiting recommendations system. Goodbye!")
            break
        
        print(f"\n🎯 Getting recommendations for: {selected_user}")
        print("🔄 Analyzing betting history and querying S3 Vector Index...")
        
        import time
        start_time = time.time()
        
        # Get recommendations
        result = get_recommendations_for_user(selected_user)
        
        end_time = time.time()
        processing_time = end_time - start_time
        
        if not result:
            print(f"❌ No recommendations could be generated for {selected_user}")
            print("💡 This user might not have sufficient betting history.")
        else:
            # Display the recommendations table
            from table_logger import TableLogger
            
            print("\n" + "="*80)
            print(f"GAME RECOMMENDATIONS FOR {selected_user.upper()}")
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
                    "Similarity": 12,
                    "Reason": 30
                })
                rec_logger.print_header()
                
                for i, game in enumerate(recs['most_played'][:5], 1):
                    rec_logger.add_row(
                        rank=f"#{i}",
                        game_name=game['game_name'],
                        sport=game['sport_category'],
                        similarity=f"{game.get('similarity_score', 0):.3f}",
                        reason=f"Similar to your {player['most_played_sport']} games"
                    )
            
            print(f"\n⚡ Processing time: {processing_time:.2f} seconds")
            print("\n" + "="*80)
            print("✅ RECOMMENDATIONS COMPLETE - Ready for betting platform integration!")
            print("="*80)
        
        print(f"\n🎉 Recommendations complete for {selected_user}!")
        
        # Ask if user wants to continue
        print("\n" + "="*80)
        continue_choice = input("🔄 Would you like recommendations for another user? (y/n/exit): ").strip().lower()
        
        if continue_choice in ['n', 'no', 'exit']:
            print("👋 Thank you for using the recommendations system!")
            break
        elif continue_choice in ['y', 'yes', '']:
            continue
        else:
            print("👋 Invalid choice. Exiting...")
            break

if __name__ == "__main__":
    main()
