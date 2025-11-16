"""
Create Training Data from FYP Datasets
---------------------------------------
Uses the FYP_Final datasets directory to create training data.
MUCH faster than NBA API - all data is local!

Usage:
    python backend/create_training_data_from_fyp_datasets.py
"""

import json
from pathlib import Path
from datetime import datetime, date
from typing import List, Dict
import numpy as np
import time

def main():
    """Create training data from FYP datasets"""
    print("=" * 70)
    print("TRAINING DATA FROM FYP DATASETS")
    print("=" * 70)
    print("\nUsing local datasets - NO API CALLS!")
    print("  Location: C:\\Users\\Manos\\FYP_Final\\nba_data\\datasets")
    print("\n" + "=" * 70)
    
    # Initialize services
    print("\n[INIT] Initializing services...")
    try:
        from services.nba_data import NBADataService
        from services.dataset_loader import FYPDatasetLoader
        from services.elo_rating import EloRatingSystem
        from services.matchup_analyzer import MatchupAnalyzer
        
        nba_service = NBADataService()
        fyp_loader = FYPDatasetLoader(r"C:\Users\Manos\FYP_Final\nba_data\datasets")
        elo_system = EloRatingSystem()
        matchup_analyzer = MatchupAnalyzer()
        
        print("[OK] Services initialized")
    except Exception as e:
        print(f"[ERROR] Error initializing services: {e}")
        import traceback
        traceback.print_exc()
        return
    
    # Get available seasons
    seasons = fyp_loader.get_all_seasons()
    print(f"\n[SEASONS] Available seasons: {seasons}")
    
    # Use ALL seasons for maximum data!
    print(f"[SEASONS] Using ALL available seasons: {seasons}")
    print(f"[INFO] This will take time but will give us the BEST dataset!")
    
    # Get player IDs from ALL seasons
    print("\n[GET] Getting player IDs from ALL seasons...")
    all_player_ids = []
    for season in seasons:
        print(f"   Loading players from season {season}...")
        player_ids = fyp_loader.get_player_ids_from_matchups(season)
        all_player_ids.extend(player_ids)
        print(f"   Found {len(player_ids)} players in {season}")
    
    # Remove duplicates
    all_player_ids = list(set(all_player_ids))
    print(f"\n[OK] Found {len(all_player_ids)} unique players across ALL seasons")
    
    # Process ALL players - no limits!
    player_ids = all_player_ids
    print(f"[INFO] Processing ALL {len(player_ids)} players")
    print(f"[INFO] This will take several hours but will create the BEST training dataset!")
    
    # Check for existing progress
    progress_file = Path("backend/data/ml_training/fyp_collection_progress.json")
    processed_players = set()
    if progress_file.exists():
        try:
            with open(progress_file, 'r') as f:
                progress = json.load(f)
                processed_players = set(progress.get('processed_players', []))
                print(f"[RESUME] Resuming from previous run: {len(processed_players)} players already processed")
        except:
            pass
    
    # Collect training data
    print("\n[COLLECT] Creating COMPLETE training data...")
    print(f"   - ALL seasons: {seasons}")
    print(f"   - ALL players: {len(player_ids)}")
    print("   - Regular season + Playoffs")
    print("   - This will take several hours but will create the BEST dataset!")
    print("   - Progress is saved every 10 players - can resume if interrupted")
    
    training_data = []
    processed = 0
    errors = 0
    
    for player_id in player_ids:
        try:
            # Skip if already processed
            if player_id in processed_players:
                continue
            
            # Get player info (one API call per player, but cached)
            try:
                player_info = nba_service.get_player_info(player_id)
                if not player_info:
                    print(f"   [SKIP] No info for player {player_id}")
                    processed_players.add(player_id)
                    continue
            except Exception as e:
                print(f"   [ERROR] Failed to get info for player {player_id}: {e}")
                processed_players.add(player_id)
                continue
            
            player_name = player_info.get('full_name', 'Unknown')
            player_position = player_info.get('position', 'Unknown')
            
            print(f"   [PROCESS] Player {processed+1}/{len(player_ids)}: {player_name} (ID: {player_id})")
            
            # Get game log from FYP datasets from ALL seasons (FAST - no API!)
            all_games = []
            for season in seasons:
                # Regular season
                season_games = fyp_loader.get_player_game_log_from_matchups(
                    player_id=player_id,
                    season=season,
                    include_playoffs=False
                )
                all_games.extend(season_games)
                
                # Playoffs too (more data!)
                po_games = fyp_loader.get_player_game_log_from_matchups(
                    player_id=player_id,
                    season=season,
                    include_playoffs=True
                )
                # Filter to only playoff games (not duplicates)
                po_games_filtered = [g for g in po_games if g.get('game_id') not in [ag.get('game_id') for ag in all_games]]
                all_games.extend(po_games_filtered)
            
            # Sort by game_id (most recent first)
            all_games.sort(key=lambda x: x.get('game_id', 0), reverse=True)
            
            if len(all_games) < 15:
                print(f"      [SKIP] Only {len(all_games)} games (need 15+)")
                processed_players.add(player_id)
                processed += 1
                continue
            
            # Initialize Elo rating
            if elo_system.get_player_rating(player_id) == elo_system.DEFAULT_RATING:
                recent_points = [float(g.get('points', 0) or 0) for g in all_games[:10] if g.get('points')]
                if recent_points:
                    avg_points = np.mean(recent_points)
                    initial_rating = 1500 + (avg_points - 15) * 20
                    elo_system.player_ratings[player_id] = initial_rating
            
            # Process each game
            for i in range(15, len(all_games)):
                game = all_games[i]
                games_before = all_games[i+1:i+21]
                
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
                    
                    # Build features
                    points_list = [float(g.get('points', 0) or 0) for g in games_before]
                    
                    if len(points_list) >= 6:
                        recent_3 = np.mean(points_list[:3])
                        previous_3 = np.mean(points_list[3:6])
                        trend = (recent_3 - previous_3) / previous_3 if previous_3 > 0 else 0
                    else:
                        trend = 0
                    
                    # Get Elo ratings
                    player_elo = elo_system.get_player_rating(player_id)
                    elo_trend = elo_system.get_player_rating_trend(player_id, last_n_games=10)
                    
                    # Build comprehensive features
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
                        'is_home_game': 1 if game.get('is_home', False) else 0,
                        'days_rest': 2,
                        'team_pace': 100.0,
                        'team_offensive_rating': 110.0,
                        'player_elo_rating': player_elo,
                        'matchup_elo_rating': player_elo,
                        'elo_rating_advantage': 0.0,
                        'elo_trend_direction': _encode_elo_trend(elo_trend.get('trend', 'stable')),
                        'elo_rating_change_recent': elo_trend.get('rating_change_recent', 0),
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
                    
                    # Update Elo
                    if features['actual_points'] > 0:
                        elo_system.update_player_rating(
                            player_id=player_id,
                            actual_points=features['actual_points'],
                            expected_points=features['player_ppg_last_10'],
                            opponent_team_id=None,
                            position=player_position,
                            game_date=None,
                            game_id=str(game.get('game_id'))
                        )
                    
                except Exception as e:
                    errors += 1
                    continue
            
            processed += 1
            processed_players.add(player_id)
            
            # Print progress for every player (to see what's happening)
            print(f"   [OK] Processed {processed}/{len(player_ids)}: {player_name} - {len(training_data)} samples total")
            
            # Save progress every 5 players (more frequent for debugging)
            if processed % 5 == 0:
                print(f"   [SAVE] Saving progress at {processed} players...")
                # Save partial progress
                if len(training_data) > 0:
                    output_dir = Path("backend/data/ml_training")
                    output_dir.mkdir(parents=True, exist_ok=True)
                    
                    # Save temp file
                    temp_file = output_dir / "training_data_points_fyp_datasets_temp.json"
                    try:
                        with open(temp_file, 'w') as f:
                            json.dump(training_data, f, indent=2, default=str)
                        print(f"   [SAVE] Saved {len(training_data)} samples to temp file")
                    except Exception as e:
                        print(f"   [WARNING] Could not save temp file: {e}")
                    
                    # Save progress
                    try:
                        with open(progress_file, 'w') as f:
                            json.dump({
                                'processed_players': list(processed_players),
                                'samples_collected': len(training_data),
                                'last_update': datetime.now().isoformat(),
                                'total_players': len(player_ids),
                                'progress_pct': round((processed / len(player_ids)) * 100, 2)
                            }, f, indent=2)
                    except:
                        pass
        
        except Exception as e:
            errors += 1
            if errors < 10:
                print(f"   [WARNING] Error processing player {player_id}: {e}")
            continue
    
    print(f"\n[OK] Collection complete!")
    print(f"   - Processed: {processed}/{len(player_ids)} players")
    print(f"   - Collected: {len(training_data)} training samples")
    print(f"   - Errors: {errors}")
    print(f"   - Progress: {round((processed / len(player_ids)) * 100, 2)}%")
    
    if not training_data:
        print("\n[ERROR] No training data created")
        return
    
    # Save final file
    output_dir = Path("backend/data/ml_training")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    output_file = output_dir / "training_data_points_fyp_datasets.json"
    
    print(f"\n[SAVE] Saving to {output_file}...")
    print(f"   This may take a minute for large datasets...")
    with open(output_file, 'w') as f:
        json.dump(training_data, f, indent=2, default=str)
    
    file_size_mb = output_file.stat().st_size / (1024 * 1024)
    print(f"[OK] Saved {len(training_data)} samples")
    print(f"[OK] File size: {file_size_mb:.2f} MB")
    
    # Clean up temp and progress files
    temp_file = output_dir / "training_data_points_fyp_datasets_temp.json"
    if temp_file.exists():
        try:
            temp_file.unlink()
            print(f"[OK] Cleaned up temp file")
        except:
            pass
    
    if progress_file.exists():
        try:
            progress_file.unlink()
            print(f"[OK] Cleaned up progress file")
        except:
            pass
    
    print(f"\n[INFO] COMPLETE DATASET CREATED!")
    print(f"[INFO] Train with: python backend/train_model_from_file.py")
    print(f"[INFO] Use file: training_data_points_fyp_datasets.json")


def _encode_consistency(rating: str) -> int:
    """Encode consistency rating to int"""
    mapping = {'High': 0, 'Medium': 1, 'Low': 2, 'Unknown': 1}
    return mapping.get(rating, 1)


def _encode_elo_trend(trend: str) -> int:
    """Encode Elo trend to int"""
    mapping = {'improving': 1, 'stable': 0, 'declining': -1}
    return mapping.get(trend, 0)


if __name__ == "__main__":
    main()

