"""
Comprehensive Training Data Collection - PARALLEL VERSION
----------------------------------------------------------
Collects training data using multiprocessing for 2-4x speedup.

Usage:
    python backend/create_comprehensive_training_data_parallel.py
"""

import json
from pathlib import Path
from datetime import datetime, date, timedelta
from typing import List, Dict, Optional, Tuple
import numpy as np
import time
import os
from collections import defaultdict
from multiprocessing import Pool, Manager, cpu_count
import multiprocessing
import sys

# Add backend directory to Python path (must be before any imports from services)
backend_dir = Path(__file__).parent.absolute()
backend_dir_str = str(backend_dir)
if backend_dir_str not in sys.path:
    sys.path.insert(0, backend_dir_str)

# Import all helper functions from the original script
# Note: We import the module and access functions via module name for multiprocessing compatibility
import create_comprehensive_training_data as original_script


def process_single_player(args: Tuple) -> Tuple[int, List[Dict], int]:
    """
    Process a single player and return samples.
    This function runs in a separate process.
    
    Returns:
        (player_id, samples_list, error_count)
    """
    player_id, seasons, datasets_dir = args
    
    try:
        # Initialize services for this process (each process has its own)
        from services.nba_data import NBADataService
        from services.dataset_loader import FYPDatasetLoader
        from services.elo_rating import EloRatingSystem
        from services.matchup_analyzer import MatchupAnalyzer
        from services.game_data_extractor import GameDataExtractor
        
        nba_service = NBADataService()
        fyp_loader = FYPDatasetLoader(datasets_dir)
        elo_system = EloRatingSystem()  # Each process has its own Elo system
        matchup_analyzer = MatchupAnalyzer()
        game_extractor = GameDataExtractor(datasets_dir)
        
        player_samples = []
        errors = 0
        
        # Get player info
        player_info = {'id': player_id, 'full_name': f'Player_{player_id}', 'position': 'Unknown'}
        player_name = f'Player_{player_id}'
        
        # Try to get player name from first game
        try:
            for season in seasons[:1]:
                sample_games = fyp_loader.get_player_game_log_from_matchups(
                    player_id=player_id,
                    season=season,
                    include_playoffs=False
                )
                if sample_games and len(sample_games) > 0:
                    player_name = sample_games[0].get('player_name', sample_games[0].get('name', f'Player_{player_id}'))
                    player_info['full_name'] = player_name
                    break
        except:
            pass
        
        # Get all games for this player
        all_games = []
        for season in seasons:
            # Regular season
            season_games = fyp_loader.get_player_game_log_from_matchups(
                player_id=player_id,
                season=season,
                include_playoffs=False
            )
            for game in season_games:
                game['_season'] = season
            all_games.extend(season_games)
            
            # Playoffs
            po_games = fyp_loader.get_player_game_log_from_matchups(
                player_id=player_id,
                season=season,
                include_playoffs=True
            )
            po_games_filtered = [g for g in po_games if g.get('game_id') not in [ag.get('game_id') for ag in all_games]]
            for game in po_games_filtered:
                game['_season'] = season
            all_games.extend(po_games_filtered)
        
        if len(all_games) < 15:
            return (player_id, [], 0)  # Not enough games
        
        # Sort by game_id (most recent first)
        all_games.sort(key=lambda x: x.get('game_id', 0), reverse=True)
        
        # Initialize Elo rating
        if elo_system.get_player_rating(player_id) == elo_system.DEFAULT_RATING:
            recent_points = [float(g.get('points', 0) or 0) for g in all_games[:10] if g.get('points')]
            if recent_points:
                avg_points = np.mean(recent_points)
                initial_rating = 1500 + (avg_points - 15) * 20
                elo_system.player_ratings[player_id] = initial_rating
        
        # Group games by season
        games_by_season = defaultdict(list)
        for i in range(15, len(all_games)):
            game = all_games[i]
            season = game.get('_season')
            if not season:
                season = original_script._determine_season_from_game(game, all_games[i+1:i+21] if i+1 < len(all_games) else [])
            if season:
                games_by_season[season].append((i, game))
        
        if len(games_by_season) == 0:
            return (player_id, [], 0)
        
        # Process games
        for season, season_games in games_by_season.items():
            for game_idx, (i, game) in enumerate(season_games):
                games_before = all_games[i+1:i+21]
                
                if len(games_before) < 10:
                    continue
                
                try:
                    game_id = game.get('game_id')
                    if not game_id:
                        continue
                    
                    # Get game result
                    game_result = game_extractor.get_game_result(game_id, season)
                    if not game_result:
                        continue
                    
                    # Get game date
                    game_date_str = game_extractor.get_game_date(game_id, season)
                    if not game_date_str:
                        continue
                    
                    game['game_date'] = game_date_str
                    
                    # Calculate stats
                    advanced_stats = nba_service.calculate_advanced_player_stats(games_before, player_id)
                    player_averages = nba_service.calculate_player_averages(games_before, use_weighted=True)
                    
                    # Calculate days rest
                    days_rest = original_script._calculate_days_rest(game, games_before)
                    if days_rest is None:
                        continue
                    
                    # Get injury status (simplified for parallel processing)
                    player_injury_status = 0
                    teammates_injured_count = 0
                    key_teammate_out = 0
                    
                    # Get team names
                    team_name = game.get('team', '')
                    opponent_name = game.get('opponent', '')
                    if not team_name or not opponent_name:
                        continue
                    
                    # Get team stats
                    team_stats_exact = game_extractor.get_team_stats_for_game(game_id, season, team_name)
                    if not team_stats_exact:
                        continue
                    
                    # Skip expensive calculations for speed
                    game_pace = None
                    team_ratings = None
                    team_season_ratings = None
                    
                    # Calculate win probability
                    team_win_probability = original_script._calculate_win_probability(
                        game, games_before, elo_system, team_name, opponent_name, game_result
                    )
                    if team_win_probability is None:
                        continue
                    
                    # Get team stats context
                    team_stats_context = original_script._get_team_stats_context(game, games_before, team_name, opponent_name)
                    
                    # Project minutes
                    projected_minutes = original_script._project_minutes(
                        player_averages, days_rest, player_injury_status, key_teammate_out
                    )
                    if projected_minutes is None:
                        continue
                    
                    # Build features
                    features = original_script._build_comprehensive_features(
                        game=game,
                        games_before=games_before,
                        player_info=player_info,
                        player_averages=player_averages,
                        advanced_stats=advanced_stats,
                        elo_system=elo_system,
                        days_rest=days_rest,
                        player_injury_status=player_injury_status,
                        teammates_injured_count=teammates_injured_count,
                        key_teammate_out=key_teammate_out,
                        projected_minutes=projected_minutes,
                        team_win_probability=team_win_probability,
                        team_stats_context=team_stats_context,
                        team_stats_exact=team_stats_exact,
                        game_result=game_result,
                        team_name=team_name,
                        opponent_name=opponent_name,
                        game_pace=game_pace,
                        matchup_analyzer=matchup_analyzer,
                        team_ratings=team_ratings,
                        team_season_ratings=team_season_ratings,
                        debug=False
                    )
                    
                    # Validate features
                    if not original_script._validate_features(features, debug=False):
                        continue
                    
                    # Add to samples
                    player_samples.append(features)
                    
                    # Update Elo (for this process only)
                    if features.get('actual_points', 0) > 0:
                        elo_system.update_player_rating(
                            player_id=player_id,
                            actual_points=features.get('actual_points', 0),
                            expected_points=features.get('player_ppg_last_10', 15),
                            opponent_team_id=game_result.get('away_team_id') if game.get('is_home') else game_result.get('home_team_id'),
                            position=player_info.get('position', 'Unknown'),
                            game_date=datetime.strptime(game_date_str, '%Y-%m-%d').date() if game_date_str else None,
                            game_id=str(game_id)
                        )
                    
                except Exception as e:
                    errors += 1
                    # Debug: Print first few errors to understand what's wrong
                    if errors <= 3:
                        import traceback
                        print(f"[DEBUG] Error processing player {player_id}, game {game.get('game_id')}: {e}")
                        traceback.print_exc()
                    continue
        
        return (player_id, player_samples, errors)
        
    except Exception as e:
        # Debug: Print error for first few players
        import traceback
        if player_id % 100 == 0:  # Print every 100th player to avoid spam
            print(f"[DEBUG] Error in process_single_player for player {player_id}: {e}")
            traceback.print_exc()
        return (player_id, [], 1)


def main():
    """Create comprehensive training data using parallel processing"""
    import sys
    sys.stdout.flush()
    
    print("=" * 70)
    print("COMPREHENSIVE TRAINING DATA COLLECTION - PARALLEL VERSION")
    print("=" * 70)
    sys.stdout.flush()
    print("\nCollecting with MULTIPROCESSING for 2-4x speedup!")
    print("  - ALL player stats")
    print("  - Team stats")
    print("  - Comprehensive context features")
    print("\n" + "=" * 70)
    
    # Get number of CPU cores
    num_cores = cpu_count()
    print(f"\n[INFO] Detected {num_cores} CPU cores")
    
    # Allow manual override via environment variable or use all cores - 1
    import os
    manual_cores = os.environ.get('PARALLEL_CORES')
    if manual_cores:
        try:
            num_processes = int(manual_cores)
            if num_processes < 1 or num_processes > num_cores:
                print(f"[WARNING] Invalid PARALLEL_CORES={manual_cores}, using {num_cores - 1} instead")
                num_processes = max(1, num_cores - 1)
            else:
                print(f"[INFO] Using {num_processes} processes (manual override via PARALLEL_CORES)")
        except ValueError:
            print(f"[WARNING] Invalid PARALLEL_CORES={manual_cores}, using {num_cores - 1} instead")
            num_processes = max(1, num_cores - 1)
    else:
        # Default: use all cores - 1 (leave 1 free for system)
        num_processes = max(1, num_cores - 1)
        print(f"[INFO] Will use {num_processes} processes (leaving 1 core free)")
        print(f"[INFO] To use all {num_cores} cores, set: $env:PARALLEL_CORES={num_cores}")
    
    sys.stdout.flush()
    
    # Initialize services (for getting player list)
    print("\n[INIT] Initializing services...")
    try:
        from services.dataset_loader import FYPDatasetLoader
        
        # Use environment variable or default path
        datasets_dir = os.environ.get('NBA_DATA_DIR', os.path.expanduser('~/FYP_Final/nba_data/datasets'))
        fyp_loader = FYPDatasetLoader(datasets_dir)
        
        print("[OK] Services initialized")
        sys.stdout.flush()
    except Exception as e:
        print(f"[ERROR] Error initializing services: {e}")
        import traceback
        traceback.print_exc()
        sys.stdout.flush()
        return
    
    # Get available seasons
    seasons = fyp_loader.get_all_seasons()
    print(f"\n[SEASONS] Available seasons: {seasons}")
    sys.stdout.flush()
    
    # Get player IDs
    print("\n[GET] Getting player IDs from ALL seasons...")
    sys.stdout.flush()
    all_player_ids = []
    for season in seasons:
        print(f"   Loading players from season {season}...")
        sys.stdout.flush()
        player_ids = fyp_loader.get_player_ids_from_matchups(season)
        all_player_ids.extend(player_ids)
        print(f"   Found {len(player_ids)} players in {season}")
        sys.stdout.flush()
    
    # Remove duplicates
    all_player_ids = list(set(all_player_ids))
    print(f"\n[OK] Found {len(all_player_ids)} unique players across ALL seasons")
    sys.stdout.flush()
    
    # Check for existing progress (use absolute path from script location)
    script_dir = Path(__file__).parent.absolute()
    progress_file = script_dir / "data" / "ml_training" / "comprehensive_collection_progress.json"
    progress_file.parent.mkdir(parents=True, exist_ok=True)  # Create directory if needed
    processed_players = set()
    if progress_file.exists():
        try:
            with open(progress_file, 'r') as f:
                progress = json.load(f)
                processed_players = set(progress.get('processed_players', []))
                print(f"[RESUME] Resuming from previous run: {len(processed_players)} players already processed")
        except:
            pass
    
    # Filter out already processed players
    players_to_process = [pid for pid in all_player_ids if pid not in processed_players]
    print(f"[INFO] Will process {len(players_to_process)} players (skipping {len(processed_players)} already processed)")
    sys.stdout.flush()
    
    if not players_to_process:
        print("[INFO] All players already processed!")
        return
    
    # Prepare arguments for parallel processing
    args_list = [(player_id, seasons, datasets_dir) for player_id in players_to_process]
    
    # Collect training data using multiprocessing
    print(f"\n[COLLECT] Processing {len(players_to_process)} players with {num_processes} processes...")
    print(f"[INFO] This will be 2-4x faster than sequential processing!")
    sys.stdout.flush()
    
    all_training_data = []
    total_errors = 0
    processed_count = 0
    
    # Use multiprocessing Pool
    with Pool(processes=num_processes) as pool:
        # Process players in batches for progress updates
        batch_size = 50
        for batch_start in range(0, len(args_list), batch_size):
            batch = args_list[batch_start:batch_start + batch_size]
            batch_results = pool.map(process_single_player, batch)
            
            # Collect results
            for player_id, samples, errors in batch_results:
                all_training_data.extend(samples)
                total_errors += errors
                processed_count += 1
                processed_players.add(player_id)
            
            # Save progress
            print(f"\n[PROGRESS] Processed {processed_count}/{len(players_to_process)} players")
            print(f"   - Samples collected: {len(all_training_data)}")
            print(f"   - Errors: {total_errors}")
            sys.stdout.flush()
            
            # Save progress to file
            try:
                output_dir = progress_file.parent
                output_dir.mkdir(parents=True, exist_ok=True)
                
                temp_file = output_dir / "training_data_comprehensive_temp.json"
                with open(temp_file, 'w') as f:
                    json.dump(all_training_data, f, indent=2, default=str)
                
                with open(progress_file, 'w') as f:
                    json.dump({
                        'processed_players': list(processed_players),
                        'samples_collected': len(all_training_data),
                        'last_update': datetime.now().isoformat(),
                        'total_players': len(all_player_ids),
                        'progress_pct': round((len(processed_players) / len(all_player_ids)) * 100, 2)
                    }, f, indent=2)
            except Exception as e:
                print(f"   [WARNING] Could not save progress: {e}")
    
    print(f"\n[OK] Collection complete!")
    print(f"   - Processed: {processed_count}/{len(players_to_process)} players")
    print(f"   - Collected: {len(all_training_data)} training samples")
    print(f"   - Errors: {total_errors}")
    
    if not all_training_data:
        print("\n[ERROR] No training data created")
        return
    
    # Save final file (use absolute path from script location)
    script_dir = Path(__file__).parent.absolute()
    output_dir = script_dir / "data" / "ml_training"
    output_dir.mkdir(parents=True, exist_ok=True)
    
    output_file = output_dir / "training_data_comprehensive.json"
    
    print(f"\n[SAVE] Saving to {output_file}...")
    with open(output_file, 'w') as f:
        json.dump(all_training_data, f, indent=2, default=str)
    
    file_size_mb = output_file.stat().st_size / (1024 * 1024)
    print(f"[OK] Saved {len(all_training_data)} samples")
    print(f"[OK] File size: {file_size_mb:.2f} MB")
    
    # Clean up temp and progress files
    if progress_file.exists():
        try:
            progress_file.unlink()
            print(f"[OK] Cleaned up progress file")
        except:
            pass
    
    print(f"\n[INFO] COMPREHENSIVE DATASET CREATED!")
    print(f"[INFO] Ready for multi-stat model training")


if __name__ == "__main__":
    # Required for Windows multiprocessing
    multiprocessing.freeze_support()
    main()

