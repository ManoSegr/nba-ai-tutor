"""
Collect Training Data from Player Game Logs
-------------------------------------------
Uses player game logs (which have historical data) to create training samples.
This is more reliable than trying to get games by date.

Usage:
    python backend/collect_from_player_gamelogs.py
"""

import json
from pathlib import Path
from datetime import datetime, date
from typing import List, Dict, Optional

def main():
    """Collect training data from player game logs"""
    print("=" * 60)
    print("Collecting Training Data from Player Game Logs")
    print("=" * 60)
    
    # Initialize services
    print("\n🔧 Initializing services...")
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
        # Use top 100 players for better coverage
        player_ids = [str(p['id']) for p in all_players[:100]]
        print(f"✅ Found {len(player_ids)} players to process")
    except Exception as e:
        print(f"❌ Error getting players: {e}")
        return
    
    # Collect training data
    print("\n🔄 Collecting training data from player game logs...")
    print("   (Processing last 20 games for each player)")
    print("   This will take 10-20 minutes...")
    
    training_data = []
    processed_players = 0
    failed_players = 0
    
    for player_id in player_ids:
        try:
            # Get player's game log (last 20 games for more data)
            game_log = nba_service.get_player_game_log(int(player_id), last_n_games=20)
            
            if len(game_log) < 10:  # Need at least 10 games
                failed_players += 1
                continue
            
            # Get player info
            player_info = nba_service.get_player_info(int(player_id))
            if not player_info:
                failed_players += 1
                continue
            
            # Process each game (except the last 5, as we need games before them for features)
            for i in range(5, len(game_log)):
                game = game_log[i]
                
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
                    
                    # Get games before this one for features (last 10 before this game)
                    games_before = game_log[i+1:i+11]  # Games before this game
                    
                    if len(games_before) < 5:
                        continue
                    
                    # Get actual stat value from this game
                    actual_points = float(game.get('points', 0) or 0)
                    
                    # Extract features using ML collector
                    try:
                        # Check if we have enough games
                        if len(games_before) < 5:
                            continue
                        
                        features = ml_collector.extract_features_for_prediction(
                            game_log=games_before,
                            player_info=player_info,
                            game_context={
                                'opponent_team_id': None,
                                'is_home_game': 'vs' in game.get('matchup', '').upper(),
                                'pace': 100.0,  # Default (could improve)
                                'opponent_defensive_rating': 110.0,  # Default
                                'days_rest': 2,  # Default (could calculate)
                                'opponent_rank': 15
                            },
                            injury_status=None,
                            stat_type='points'
                        )
                        
                        if features and isinstance(features, dict) and len(features) > 0:
                            # Add actual result as target
                            features['actual_points'] = actual_points
                            features['actual_points_over_line'] = 1 if actual_points > features.get('player_ppg_last_10', 0) else 0
                            
                            training_data.append(features)
                    except Exception as e:
                        # Skip this game if extraction fails silently
                        continue
                
                except Exception as e:
                    continue
            
            processed_players += 1
            
            if processed_players % 10 == 0:
                print(f"   Processed {processed_players} players, collected {len(training_data)} samples...")
        
        except Exception as e:
            failed_players += 1
            continue
    
    print(f"\n✅ Processing complete!")
    print(f"   Processed players: {processed_players}")
    print(f"   Failed players: {failed_players}")
    print(f"   Training samples: {len(training_data)}")
    
    if not training_data:
        print("\n❌ No training data could be created.")
        return
    
    # Save training data
    output_dir = Path("backend/data/ml_training")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    output_file = output_dir / "training_data_points_from_gamelogs.json"
    
    print(f"\n💾 Saving training data to {output_file}...")
    with open(output_file, 'w') as f:
        json.dump(training_data, f, indent=2, default=str)
    
    print(f"✅ Saved {len(training_data)} training samples")
    print(f"\n📊 Training Data Summary:")
    print(f"   Samples: {len(training_data)}")
    print(f"   Features: {len(training_data[0]) if training_data else 0}")
    
    if len(training_data) >= 100:
        print(f"\n✅ Sufficient data for training! ({len(training_data)} samples)")
        print(f"\n💡 Next step: Train the model with:")
        print(f"   python backend/train_ml_model_auto.py")
        print(f"   or")
        print(f"   POST /api/ml/train-model with stat_type='points'")
    else:
        print(f"\n⚠️  Need more data (current: {len(training_data)}, needed: 100+)")
        print(f"   Consider processing more players or more games per player")

if __name__ == "__main__":
    main()

