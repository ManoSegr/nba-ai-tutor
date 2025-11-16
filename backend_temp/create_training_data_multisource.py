"""
Multi-Source Training Data Collection
--------------------------------------
Uses multiple data sources (Basketball Reference, Kaggle, pre-collected)
to collect training data MUCH faster than NBA API alone.

Usage:
    python backend/create_training_data_multisource.py
"""

import json
from pathlib import Path
from datetime import datetime, date
from typing import List, Dict
import numpy as np
import time

def main():
    """Create training data using multiple sources"""
    print("=" * 70)
    print("MULTI-SOURCE TRAINING DATA COLLECTION")
    print("=" * 70)
    print("\nSources:")
    print("  [1] Basketball Reference (scraping - no rate limits!)")
    print("  [2] Pre-collected datasets")
    print("  [3] Kaggle datasets (if available)")
    print("  [4] NBA API (fallback only)")
    print("\n" + "=" * 70)
    
    # Initialize services
    print("\n[INIT] Initializing services...")
    try:
        from services.nba_data import NBADataService
        from services.multi_source_data import MultiSourceDataService
        from services.elo_rating import EloRatingSystem
        from services.matchup_analyzer import MatchupAnalyzer
        
        nba_service = NBADataService()
        # Use FYP datasets directory
        multi_source = MultiSourceDataService(
            nba_api_service=nba_service,
            fyp_datasets_dir=r"C:\Users\Manos\FYP_Final\nba_data\datasets"
        )
        elo_system = EloRatingSystem()
        matchup_analyzer = MatchupAnalyzer()
        
        print("[OK] Services initialized")
    except Exception as e:
        print(f"[ERROR] Error initializing services: {e}")
        import traceback
        traceback.print_exc()
        return
    
    # Get players
    print("\n[GET] Getting players...")
    try:
        all_players = nba_service.get_all_players()
        player_ids = [str(p['id']) for p in all_players[:100]]  # Can use more players now!
        print(f"[OK] Found {len(player_ids)} players")
    except Exception as e:
        print(f"[ERROR] Error: {e}")
        return
    
    # Option 1: Bulk collect from Basketball Reference first
    print("\n[OPTION] Choose collection method:")
    print("  1. Bulk collect from Basketball Reference (fast, no rate limits)")
    print("  2. Use existing pre-collected data")
    print("  3. Use NBA API (slow, rate limited)")
    
    choice = input("\nEnter choice (1-3, default=1): ").strip() or "1"
    
    if choice == "1":
        print("\n[BREF] Collecting from Basketball Reference...")
        player_dicts = [p for p in all_players[:100] if str(p['id']) in player_ids]
        bref_results = multi_source.bulk_collect_from_bref(player_dicts, season="2024-25")
        print(f"[OK] Collected {len(bref_results)} player game logs")
    
    # Collect training data
    print("\n[COLLECT] Creating training data...")
    
    training_data = []
    processed = 0
    errors = 0
    
    for player_id_str in player_ids:
        try:
            player_id = int(player_id_str)
            
            # Get player info
            player_info = nba_service.get_player_info(player_id)
            if not player_info:
                continue
            
            player_name = player_info.get('full_name', 'Unknown')
            player_position = player_info.get('position', 'Unknown')
            
            # Get game log using multi-source (fast!)
            game_log = multi_source.get_player_game_log(
                player_id=player_id,
                player_name=player_name,
                season="2024-25",
                last_n_games=30
            )
            
            if len(game_log) < 15:
                continue
            
            # Process games (same logic as before)
            for i in range(15, len(game_log)):
                game = game_log[i]
                games_before = game_log[i+1:i+21]
                
                if len(games_before) < 10:
                    continue
                
                try:
                    # Calculate advanced stats
                    advanced_stats = nba_service.calculate_advanced_player_stats(
                        games_before, player_id
                    )
                    player_averages = nba_service.calculate_player_averages(
                        games_before, use_weighted=True
                    )
                    
                    # Build features (same as enhanced version)
                    points_list = [float(g.get('points', 0) or 0) for g in games_before]
                    
                    if len(points_list) >= 6:
                        recent_3 = np.mean(points_list[:3])
                        previous_3 = np.mean(points_list[3:6])
                        trend = (recent_3 - previous_3) / previous_3 if previous_3 > 0 else 0
                    else:
                        trend = 0
                    
                    # Get Elo ratings
                    player_elo = elo_system.get_player_rating(player_id)
                    
                    features = {
                        'player_ppg_last_10': player_averages.get('ppg', 0),
                        'player_apg_last_10': player_averages.get('apg', 0),
                        'player_rpg_last_10': player_averages.get('rpg', 0),
                        'player_avg_minutes_last_10': player_averages.get('avg_minutes', 30.0),
                        'player_usage_rate': advanced_stats.get('usage_rate', 25.0),
                        'player_true_shooting_pct': advanced_stats.get('true_shooting_pct', 55.0),
                        'player_effective_fg_pct': advanced_stats.get('effective_fg_pct', 50.0),
                        'player_consistency_rating': _encode_consistency(advanced_stats.get('consistency_rating', 'Unknown')),
                        'player_ppg_last_3': np.mean(points_list[:3]) if len(points_list) >= 3 else np.mean(points_list) if points_list else 0,
                        'player_trend': trend,
                        'game_pace': 100.0,
                        'opponent_defensive_rating': 110.0,
                        'opponent_rank_vs_position': 15,
                        'is_home_game': 1 if 'vs' in str(game.get('opponent', '')).upper() else 0,
                        'days_rest': 2,
                        'team_pace': 100.0,
                        'team_offensive_rating': 110.0,
                        'player_elo_rating': player_elo,
                        'matchup_elo_rating': player_elo,
                        'elo_rating_advantage': 0.0,
                        'elo_trend_direction': 0,
                        'elo_rating_change_recent': 0.0,
                        'matchup_games_played': 0,
                        'matchup_ppg': player_averages.get('ppg', 0),
                        'matchup_efficiency_multiplier': 1.0,
                        'injury_status': 0,
                        'day_of_week': 0,
                        'month': 11,
                        'days_since_season_start': 0,
                        'position_guard': 1 if 'Guard' in player_position else 0,
                        'position_forward': 1 if 'Forward' in player_position else 0,
                        'position_center': 1 if 'Center' in player_position else 0,
                        'actual_points': float(game.get('points', 0) or 0),
                        'actual_points_over_line': 1 if float(game.get('points', 0) or 0) > player_averages.get('ppg', 0) else 0
                    }
                    
                    training_data.append(features)
                    
                except Exception as e:
                    errors += 1
                    continue
            
            processed += 1
            if processed % 10 == 0:
                print(f"   [OK] Processed {processed}/{len(player_ids)} players, collected {len(training_data)} samples...")
        
        except Exception as e:
            errors += 1
            continue
    
    print(f"\n[OK] Collection complete!")
    print(f"   - Processed: {processed} players")
    print(f"   - Collected: {len(training_data)} training samples")
    print(f"   - Errors: {errors}")
    
    if not training_data:
        print("\n[ERROR] No training data created")
        return
    
    # Save
    output_dir = Path("backend/data/ml_training")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    output_file = output_dir / "training_data_points_multisource.json"
    
    print(f"\n[SAVE] Saving to {output_file}...")
    with open(output_file, 'w') as f:
        json.dump(training_data, f, indent=2, default=str)
    
    print(f"[OK] Saved {len(training_data)} samples")
    print(f"\n[INFO] This is MUCH faster than NBA API alone!")
    print(f"[INFO] Train with: python backend/train_model_from_file.py")


def _encode_consistency(rating: str) -> int:
    """Encode consistency rating to int"""
    mapping = {'High': 0, 'Medium': 1, 'Low': 2, 'Unknown': 1}
    return mapping.get(rating, 1)


if __name__ == "__main__":
    main()

