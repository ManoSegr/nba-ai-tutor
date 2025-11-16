"""
Simple Training Data Creation from Game Logs
--------------------------------------------
Creates basic training data directly from player game logs.
Simpler approach that should work reliably.

Usage:
    python backend/create_simple_training_data.py
"""

import json
from pathlib import Path
from datetime import datetime, date
from typing import List, Dict
import numpy as np

def calculate_simple_features(game_log: List[Dict], current_game_idx: int) -> Dict:
    """Calculate simple features from game log"""
    # Get games before current game (for features)
    games_before = game_log[current_game_idx+1:current_game_idx+11]  # Last 10 before this
    
    if len(games_before) < 5:
        return None
    
    # Calculate averages
    points = [float(g.get('points', 0) or 0) for g in games_before]
    assists = [float(g.get('assists', 0) or 0) for g in games_before]
    rebounds = [float(g.get('rebounds', 0) or 0) for g in games_before]
    minutes = [float(g.get('minutes', 0) or 0) for g in games_before]
    
    # Simple features
    features = {
        'player_ppg_last_10': np.mean(points) if points else 0,
        'player_apg_last_10': np.mean(assists) if assists else 0,
        'player_rpg_last_10': np.mean(rebounds) if rebounds else 0,
        'player_avg_minutes_last_10': np.mean(minutes) if minutes else 30.0,
        'player_usage_rate': 25.0,  # Default
        'player_true_shooting_pct': 55.0,  # Default
        'player_effective_fg_pct': 50.0,  # Default
        'player_consistency_rating': 1,  # Default (Medium)
        'player_ppg_last_3': np.mean(points[:3]) if len(points) >= 3 else np.mean(points) if points else 0,
        'player_trend': (np.mean(points[:3]) - np.mean(points[3:6])) / np.mean(points[3:6]) if len(points) >= 6 and np.mean(points[3:6]) > 0 else 0,
        'game_pace': 100.0,
        'opponent_defensive_rating': 110.0,
        'opponent_rank_vs_position': 15,
        'is_home_game': 1 if 'vs' in game_log[current_game_idx].get('matchup', '').upper() else 0,
        'days_rest': 2,  # Default
        'team_pace': 100.0,
        'team_offensive_rating': 110.0,
        'injury_status': 0,
        'day_of_week': 0,  # Default
        'month': 11,  # Default
        'days_since_season_start': 0  # Default
    }
    
    return features

def main():
    """Create simple training data"""
    print("=" * 60)
    print("Creating Simple Training Data from Game Logs")
    print("=" * 60)
    
    # Initialize NBA service
    print("\n🔧 Initializing NBA service...")
    try:
        from services.nba_data import NBADataService
        nba_service = NBADataService()
        print("✅ NBA service initialized")
    except Exception as e:
        print(f"❌ Error: {e}")
        return
    
    # Get players
    print("\n📊 Getting players...")
    try:
        all_players = nba_service.get_all_players()
        player_ids = [str(p['id']) for p in all_players[:100]]
        print(f"✅ Found {len(player_ids)} players")
    except Exception as e:
        print(f"❌ Error: {e}")
        return
    
    # Collect training data
    print("\n🔄 Collecting training data...")
    print("   (Processing last 20 games per player)")
    
    training_data = []
    processed = 0
    
    for player_id in player_ids:
        try:
            # Get game log
            game_log = nba_service.get_player_game_log(int(player_id), last_n_games=20)
            
            if len(game_log) < 10:
                continue
            
            # Process each game (skip last 5, need games before them)
            for i in range(5, len(game_log)):
                game = game_log[i]
                
                # Calculate features
                features = calculate_simple_features(game_log, i)
                
                if features:
                    # Add actual result
                    actual_points = float(game.get('points', 0) or 0)
                    features['actual_points'] = actual_points
                    features['actual_points_over_line'] = 1 if actual_points > features['player_ppg_last_10'] else 0
                    
                    training_data.append(features)
            
            processed += 1
            if processed % 10 == 0:
                print(f"   Processed {processed} players, collected {len(training_data)} samples...")
        
        except Exception as e:
            continue
    
    print(f"\n✅ Collected {len(training_data)} training samples from {processed} players")
    
    if not training_data:
        print("\n❌ No training data created")
        return
    
    # Save
    output_dir = Path("backend/data/ml_training")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    output_file = output_dir / "training_data_points_simple.json"
    
    print(f"\n💾 Saving to {output_file}...")
    with open(output_file, 'w') as f:
        json.dump(training_data, f, indent=2, default=str)
    
    print(f"✅ Saved {len(training_data)} samples")
    
    if len(training_data) >= 100:
        print(f"\n✅ Ready for training! ({len(training_data)} samples)")
        print(f"\n💡 Train with: python backend/train_ml_model_auto.py")
    else:
        print(f"\n⚠️  Need more data ({len(training_data)}/100)")

if __name__ == "__main__":
    main()

