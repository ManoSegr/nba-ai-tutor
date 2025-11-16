"""
Create Training Data from Recent Games
--------------------------------------
Creates ML training data from recent games that have actual results.
This is simpler than trying to convert predictions.

Usage:
    python backend/create_training_data_from_recent_games.py
"""

import json
from pathlib import Path
from datetime import datetime, date, timedelta
from typing import List, Dict, Optional

def main():
    """Create training data from recent games"""
    print("=" * 60)
    print("Creating Training Data from Recent Games")
    print("=" * 60)
    
    # Initialize NBA service
    print("\n🔧 Initializing NBA service...")
    try:
        from services.nba_data import NBADataService
        from services.ml_data_collector import MLDataCollector
        nba_service = NBADataService()
        ml_collector = MLDataCollector(nba_service=nba_service)
        print("✅ Services initialized")
    except Exception as e:
        print(f"❌ Error initializing services: {e}")
        import traceback
        traceback.print_exc()
        return
    
    # Get list of active players
    print("\n📊 Getting active players...")
    try:
        all_players = nba_service.get_all_players()
        # Limit to top 50 players for faster processing
        player_ids = [str(p['id']) for p in all_players[:50]]
        print(f"✅ Found {len(player_ids)} players to process")
    except Exception as e:
        print(f"❌ Error getting players: {e}")
        return
    
    # Collect training data for recent games
    print("\n🔄 Collecting training data from recent games...")
    print("   (This will collect data from the last 30 days)")
    
    end_date = date.today()
    start_date = end_date - timedelta(days=30)
    
    training_data = []
    processed = 0
    
    # For each player, get their recent games
    for player_id in player_ids:
        try:
            # Get recent game log
            game_log = nba_service.get_player_game_log(int(player_id), last_n_games=10)
            
            if len(game_log) < 5:
                continue
            
            # Get player info
            player_info = nba_service.get_player_info(int(player_id))
            if not player_info:
                continue
            
            # Process each game (except the most recent one, as we need historical data)
            for i, game in enumerate(game_log[1:], 1):  # Skip most recent game
                try:
                    # Get game date
                    game_date_str = game.get('date', '')
                    if not game_date_str:
                        continue
                    
                    # Parse date
                    try:
                        game_date = datetime.strptime(game_date_str.split(' ')[0], '%Y-%m-%d').date()
                    except:
                        continue
                    
                    # Skip if game is too recent (we need games before it for features)
                    if game_date > end_date - timedelta(days=1):
                        continue
                    
                    # Get games before this one for features
                    games_before = game_log[i:]  # Games before this game
                    
                    if len(games_before) < 5:
                        continue
                    
                    # Extract features using ML collector
                    features = ml_collector.extract_features_for_prediction(
                        game_log=games_before,
                        player_info=player_info,
                        game_context={
                            'opponent_team_id': None,  # We don't have this easily
                            'is_home_game': True,  # Default
                            'pace': 100.0,  # Default
                            'opponent_defensive_rating': 110.0,  # Default
                            'days_rest': 2,  # Default
                            'opponent_rank': 15  # Default
                        },
                        injury_status=None,
                        stat_type='points'
                    )
                    
                    if features:
                        # Add actual result as target
                        actual_points = float(game.get('points', 0) or 0)
                        features['actual_points'] = actual_points
                        features['actual_points_over_line'] = 1 if actual_points > features.get('player_ppg_last_10', 0) else 0
                        
                        training_data.append(features)
                        processed += 1
                        
                        if processed % 10 == 0:
                            print(f"   Processed {processed} samples...")
                
                except Exception as e:
                    continue
        
        except Exception as e:
            continue
    
    print(f"\n✅ Created {len(training_data)} training samples")
    
    if not training_data:
        print("\n❌ No training data could be created.")
        print("   This might be because:")
        print("   - Not enough historical games")
        print("   - Games are too recent")
        print("   - Need to wait for more games to be played")
        return
    
    # Save training data
    output_dir = Path("backend/data/ml_training")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    output_file = output_dir / "training_data_points_from_recent_games.json"
    
    print(f"\n💾 Saving training data to {output_file}...")
    with open(output_file, 'w') as f:
        json.dump(training_data, f, indent=2, default=str)
    
    print(f"✅ Saved {len(training_data)} training samples")
    print(f"\n📊 Training Data Summary:")
    print(f"   Samples: {len(training_data)}")
    print(f"   Features: {len(training_data[0]) if training_data else 0}")
    print(f"\n💡 Next step: Train the model with:")
    print(f"   python backend/train_ml_model_auto.py")
    print(f"   or")
    print(f"   POST /api/ml/train-model with stat_type='points'")

if __name__ == "__main__":
    main()

