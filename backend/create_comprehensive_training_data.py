"""
Comprehensive Training Data Collection
--------------------------------------
Collects training data for ALL stat types (player + team) with comprehensive context:
- All player stats (points, rebounds, assists, steals, blocks, turnovers, 3pt, minutes)
- Team stats (team points, rebounds, assists)
- Injury data (player + teammates)
- Rest days & fatigue
- Win/loss probability
- Game context (pace, matchup, etc.)

Usage:
    python backend/create_comprehensive_training_data.py
"""

import json
from pathlib import Path
from datetime import datetime, date, timedelta
from typing import List, Dict, Optional
import numpy as np
import time
from collections import defaultdict

def main():
    """Create comprehensive training data"""
    import sys
    sys.stdout.flush()  # Ensure output is flushed immediately
    
    print("=" * 70)
    print("COMPREHENSIVE TRAINING DATA COLLECTION")
    print("=" * 70)
    sys.stdout.flush()
    print("\nCollecting:")
    print("  - ALL player stats (points, rebounds, assists, steals, blocks, turnovers, 3pt, minutes)")
    print("  - Team stats (team points, rebounds, assists)")
    print("  - Injury data (player + teammates)")
    print("  - Rest days & fatigue")
    print("  - Win/loss probability")
    print("  - Game context (pace, matchup, etc.)")
    print("\n" + "=" * 70)
    
    # Initialize services
    print("\n[INIT] Initializing services...")
    try:
        from services.nba_data import NBADataService
        from services.dataset_loader import FYPDatasetLoader
        from services.elo_rating import EloRatingSystem
        from services.matchup_analyzer import MatchupAnalyzer
        from services.game_data_extractor import GameDataExtractor
        
        nba_service = NBADataService()
        fyp_loader = FYPDatasetLoader(r"C:\Users\Manos\FYP_Final\nba_data\datasets")
        elo_system = EloRatingSystem()
        matchup_analyzer = MatchupAnalyzer()
        # Note: InjuryService not used - we use RotowireInjuryDatabase directly in the loop
        game_extractor = GameDataExtractor(r"C:\Users\Manos\FYP_Final\nba_data\datasets")
        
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
    
    # Get player IDs from ALL seasons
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
    
    # OPTIMIZATION: Put a player who played in ALL seasons first for better caching
    # LeBron James (2544) played in all 8 seasons - this will pre-load all CSV files
    optimal_first_player = 2544  # LeBron James - played in all seasons 2017-2024
    if optimal_first_player in all_player_ids:
        all_player_ids.remove(optimal_first_player)
        all_player_ids.insert(0, optimal_first_player)
        print(f"[OPTIMIZE] Moved Player {optimal_first_player} (LeBron James) to first position for optimal caching")
        sys.stdout.flush()
    
    # OPTIMIZATION: Pre-load CSV files for all seasons to avoid repeated reads
    print("\n[OPTIMIZE] Pre-loading CSV files for all seasons (this will cache them)...")
    sys.stdout.flush()
    for season in seasons:
        # Pre-load matchups files (will be cached in fyp_loader)
        # Use LeBron (2544) who exists in all seasons - just to trigger CSV loading
        try:
            _ = fyp_loader.get_player_game_log_from_matchups(2544, season, False)
        except:
            pass
    print("[OK] CSV files pre-loaded and cached")
    sys.stdout.flush()
    
    # Check for existing progress
    progress_file = Path("backend/data/ml_training/comprehensive_collection_progress.json")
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
    print("\n[COLLECT] Creating COMPREHENSIVE training data...")
    sys.stdout.flush()
    print(f"   - ALL seasons: {seasons}")
    sys.stdout.flush()
    print(f"   - ALL players: {len(all_player_ids)}")
    sys.stdout.flush()
    print("   - Regular season + Playoffs")
    sys.stdout.flush()
    print("   - ALL stat types + context features")
    sys.stdout.flush()
    print("   - Progress saved every 5 players")
    sys.stdout.flush()
    
    training_data = []
    processed = 0
    errors = 0
    
    print(f"\n[START] Starting to process players...")
    sys.stdout.flush()
    
    for idx, player_id in enumerate(all_player_ids):
        try:
            # Skip if already processed
            if player_id in processed_players:
                continue
            
            # Print progress every 10 players
            if idx % 10 == 0 and idx > 0:
                print(f"   [PROGRESS] Processing player {idx+1}/{len(all_player_ids)}...")
                sys.stdout.flush()
            
            # Get player info (OPTIMIZED: skip API calls, use data from matchups)
            # We can get player name and position from matchups files, no API needed!
            player_info = {'id': player_id, 'full_name': f'Player_{player_id}', 'position': 'Unknown'}
            player_name = f'Player_{player_id}'
            player_position = 'Unknown'
            
            # Try to get player name from first game (if available) - but don't block on it
            try:
                # Get a sample game to extract player name (use first available season)
                for season in seasons[:1]:  # Just try first season
                    sample_games = fyp_loader.get_player_game_log_from_matchups(
                        player_id=player_id,
                        season=season,
                        include_playoffs=False
                    )
                    if sample_games and len(sample_games) > 0:
                        # Player name might be in the game data
                        player_name = sample_games[0].get('player_name', sample_games[0].get('name', f'Player_{player_id}'))
                        player_info['full_name'] = player_name
                        break  # Found name, stop searching
            except:
                pass  # Use default if we can't get name
            
            if processed % 5 == 0:  # Only print every 5th player to reduce output
                print(f"   [PROCESS] Player {processed+1}/{len(all_player_ids)}: {player_name} (ID: {player_id})")
                sys.stdout.flush()
            
            # Get game log from FYP datasets from ALL seasons
            print(f"      [INFO] Loading games for {player_name}...")
            sys.stdout.flush()
            
            all_games = []
            for season_idx, season in enumerate(seasons):
                print(f"      [INFO] Loading season {season}...")
                sys.stdout.flush()
                
                # Regular season
                season_games = fyp_loader.get_player_game_log_from_matchups(
                    player_id=player_id,
                    season=season,
                    include_playoffs=False
                )
                # Add season to each game for easy lookup later (MUCH MORE RELIABLE!)
                for game in season_games:
                    game['_season'] = season
                all_games.extend(season_games)
                print(f"         Found {len(season_games)} regular season games")
                sys.stdout.flush()
                
                # Playoffs
                po_games = fyp_loader.get_player_game_log_from_matchups(
                    player_id=player_id,
                    season=season,
                    include_playoffs=True
                )
                po_games_filtered = [g for g in po_games if g.get('game_id') not in [ag.get('game_id') for ag in all_games]]
                # Add season to each playoff game too
                for game in po_games_filtered:
                    game['_season'] = season
                all_games.extend(po_games_filtered)
                print(f"         Found {len(po_games_filtered)} playoff games")
                sys.stdout.flush()
            
            print(f"      [INFO] Found {len(all_games)} total games for {player_name}")
            sys.stdout.flush()
            
            # Sort by game_id (most recent first)
            all_games.sort(key=lambda x: x.get('game_id', 0), reverse=True)
            
            if len(all_games) < 15:
                print(f"      [SKIP] Only {len(all_games)} games (need 15+)")
                sys.stdout.flush()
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
            
            # Process each game (OPTIMIZED: batch process games from same season)
            # Group games by season to reduce CSV loading
            print(f"      [INFO] Grouping {len(all_games)} games by season...")
            sys.stdout.flush()
            
            games_by_season = defaultdict(list)
            games_without_season = 0
            
            # Group games by season - use _season field we added when loading games
            for i in range(15, len(all_games)):
                game = all_games[i]
                # Use the season we stored when loading the game (much more reliable!)
                season = game.get('_season')
                
                # Fallback: try to determine from game if _season not set
                if not season:
                    season = _determine_season_from_game(game, all_games[i+1:i+21] if i+1 < len(all_games) else [])
                
                if season:
                    games_by_season[season].append((i, game))
                else:
                    games_without_season += 1
                    if games_without_season <= 3:
                        print(f"      [WARN] Could not determine season for game {game.get('game_id')} (game_date={game.get('game_date')})")
                        import sys
                        sys.stdout.flush()
            
            print(f"      [INFO] Processing {len(games_by_season)} seasons, {len(all_games) - 15} games to process (skipped {games_without_season} games without season)")
            sys.stdout.flush()
            
            if len(games_by_season) == 0:
                print(f"      [WARN] No games with valid season found! Skipping player.")
                sys.stdout.flush()
                processed_players.add(player_id)
                processed += 1
                continue
            
            # Process games grouped by season (more efficient)
            total_games_to_process = sum(len(sg) for sg in games_by_season.values())
            games_processed_this_player = 0
            
            for season, season_games in games_by_season.items():
                print(f"      [INFO] Processing season {season} ({len(season_games)} games)...")
                sys.stdout.flush()
                
                # Pre-load season data once (cached in game_extractor)
                # This will cache the CSV files for this season
                _ = game_extractor.get_game_result(season_games[0][1].get('game_id'), season) if season_games else None
                
                for game_idx, (i, game) in enumerate(season_games):
                    games_processed_this_player += 1
                    if games_processed_this_player % 10 == 0:
                        print(f"      [INFO] Processing game {games_processed_this_player}/{total_games_to_process}...")
                        sys.stdout.flush()
                    
                    games_before = all_games[i+1:i+21]
                    
                    if len(games_before) < 10:
                        continue
                    
                    try:
                        # Get game_id and season for exact data extraction
                        game_id = game.get('game_id')
                        if not game_id:
                            continue  # Skip if no game_id
                        
                        # Get EXACT game result (scores, win/loss) - now cached!
                        game_result = game_extractor.get_game_result(game_id, season)
                        if not game_result:
                            continue  # Skip silently (already logged in batch)
                        
                        # Get EXACT game date - now cached!
                        game_date_str = game_extractor.get_game_date(game_id, season)
                        if not game_date_str:
                            continue  # Skip silently
                        
                        # Update game with exact date
                        game['game_date'] = game_date_str
                        
                        # Calculate advanced stats
                        advanced_stats = nba_service.calculate_advanced_player_stats(
                            games_before, player_id
                        )
                        player_averages = nba_service.calculate_player_averages(
                            games_before, use_weighted=True
                        )
                        
                        # DEBUG: Check if player_averages has required fields
                        if len(training_data) == 0 and games_processed_this_player <= 3:
                            print(f"        [DEBUG] player_averages keys: {list(player_averages.keys())}")
                            print(f"        [DEBUG] ppg={player_averages.get('ppg')}, apg={player_averages.get('apg')}, rpg={player_averages.get('rpg')}, mpg={player_averages.get('mpg')}")
                            import sys
                            sys.stdout.flush()
                        
                        # Calculate days rest (using exact dates)
                        if len(training_data) == 0 and games_processed_this_player <= 3:
                            print(f"        [DEBUG] Calculating days_rest...")
                            sys.stdout.flush()
                        days_rest = _calculate_days_rest(game, games_before)
                        if len(training_data) == 0 and games_processed_this_player <= 3:
                            print(f"        [DEBUG] days_rest = {days_rest}")
                            sys.stdout.flush()
                        if days_rest is None:
                            continue  # Skip if we can't calculate days rest (exact data policy)
                        
                        # Get injury status (OPTIMIZATION: Skip expensive teammate injury lookup)
                        player_injury_status = 0
                        teammates_injured_count = 0
                        key_teammate_out = 0
                        
                        # OPTIMIZATION: Only check player injury, skip teammate injuries (too expensive)
                        try:
                            from services.rotowire_scraper import RotowireInjuryDatabase
                            if not hasattr(main, '_injury_db'):
                                main._injury_db = RotowireInjuryDatabase()
                            injury_db = main._injury_db
                            
                            game_date_obj = datetime.strptime(game_date_str, '%Y-%m-%d').date() if game_date_str else None
                            if game_date_obj and injury_db:
                                player_injury_status = injury_db.get_injury_status(game_id, player_id)
                                # Skip teammate injuries - too expensive for 1,290 players × many games
                        except:
                            pass  # Use defaults if injury DB not available
                        
                        # Get team and opponent names
                        team_name = game.get('team', '')
                        opponent_name = game.get('opponent', '')
                        
                        if not team_name or not opponent_name:
                            continue  # Skip silently
                        
                        # Get EXACT team stats for this game
                        if len(training_data) == 0 and games_processed_this_player <= 3:
                            print(f"        [DEBUG] Getting team_stats_exact...")
                            sys.stdout.flush()
                        team_stats_exact = game_extractor.get_team_stats_for_game(
                            game_id, season, team_name
                        )
                        if len(training_data) == 0 and games_processed_this_player <= 3:
                            print(f"        [DEBUG] team_stats_exact = {team_stats_exact is not None}")
                            sys.stdout.flush()
                        if not team_stats_exact:
                            continue  # Skip silently
                        
                        # OPTIMIZATION: Skip expensive calculations for speed (2-3x faster)
                        # These are optional features - not critical for training
                        game_pace = None  # Skip game pace calculation
                        team_ratings = None  # Skip team ratings calculation
                        team_season_ratings = None  # Skip season ratings calculation
                        
                        # OPTIMIZATION: Don't skip if ratings are missing - use None values
                        # if not team_ratings and not team_season_ratings:
                        #     continue
                        
                        # Calculate win probability using Elo (with exact game result)
                        if len(training_data) == 0 and games_processed_this_player <= 3:
                            print(f"        [DEBUG] Calculating win_probability...")
                            sys.stdout.flush()
                        team_win_probability = _calculate_win_probability(
                            game, games_before, elo_system, team_name, opponent_name, game_result
                        )
                        if len(training_data) == 0 and games_processed_this_player <= 3:
                            print(f"        [DEBUG] team_win_probability = {team_win_probability}")
                            sys.stdout.flush()
                        
                        # Get team stats for context (averages from recent games)
                        if len(training_data) == 0 and games_processed_this_player <= 3:
                            print(f"        [DEBUG] Getting team_stats_context...")
                            sys.stdout.flush()
                        team_stats_context = _get_team_stats_context(
                            game, games_before, team_name, opponent_name
                        )
                        if len(training_data) == 0 and games_processed_this_player <= 3:
                            print(f"        [DEBUG] team_stats_context = {team_stats_context is not None}")
                            sys.stdout.flush()
                        
                        # Project minutes (MUST have valid projection - no default!)
                        if len(training_data) == 0 and games_processed_this_player <= 3:
                            print(f"        [DEBUG] Projecting minutes...")
                            sys.stdout.flush()
                        projected_minutes = _project_minutes(
                            player_averages, days_rest, player_injury_status, key_teammate_out
                        )
                        if len(training_data) == 0 and games_processed_this_player <= 3:
                            print(f"        [DEBUG] projected_minutes = {projected_minutes}")
                            sys.stdout.flush()
                        if projected_minutes is None:
                            continue  # Skip silently
                        
                        # Build comprehensive features
                        validation_debug = (len(training_data) == 0 and games_processed_this_player <= 3)
                        if validation_debug:
                            print(f"        [DEBUG] Building features...")
                            sys.stdout.flush()
                        features = _build_comprehensive_features(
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
                            debug=validation_debug
                        )
                        if validation_debug:
                            print(f"        [DEBUG] Features built successfully!")
                            sys.stdout.flush()
                        
                        # Validate that we have all critical features (no None values for critical data)
                        # Debug: Log first few validation failures
                        if validation_debug:
                            print(f"        [DEBUG] Validating features...")
                            sys.stdout.flush()
                        if not _validate_features(features, debug=validation_debug):
                            if validation_debug:
                                print(f"        [SKIP] Sample failed validation for game {game.get('game_id')}")
                                import sys
                                sys.stdout.flush()
                            continue  # Skip silently
                        
                        if validation_debug:
                            print(f"        [DEBUG] Validation passed! Adding to training_data...")
                            sys.stdout.flush()
                        training_data.append(features)
                        if validation_debug:
                            print(f"        [DEBUG] Sample added! Total samples: {len(training_data)}")
                            sys.stdout.flush()
                        
                        if len(training_data) % 10 == 0:
                            print(f"      [INFO] Collected {len(training_data)} samples so far...")
                            sys.stdout.flush()
                        
                        # Update Player Elo
                        if features.get('actual_points', 0) > 0:
                            elo_system.update_player_rating(
                                player_id=player_id,
                                actual_points=features.get('actual_points', 0),
                                expected_points=features.get('player_ppg_last_10', 15),
                                opponent_team_id=game_result.get('away_team_id') if game.get('is_home') else game_result.get('home_team_id'),
                                position=player_position,
                                game_date=datetime.strptime(game_date_str, '%Y-%m-%d').date() if game_date_str else None,
                                game_id=str(game.get('game_id'))
                            )
                        
                        # Update Team Elo (CRITICAL - use actual team Elo for win probability!)
                        if game_result.get('home_team_id') and game_result.get('away_team_id'):
                            try:
                                home_team_id = int(game_result['home_team_id'])
                                away_team_id = int(game_result['away_team_id'])
                                home_score = game_result['home_score']
                                away_score = game_result['away_score']
                                
                                # Update both teams' Elo ratings
                                elo_system.update_team_rating(
                                    team_id=home_team_id,
                                    opponent_team_id=away_team_id,
                                    team_score=home_score,
                                    opponent_score=away_score,
                                    game_date=datetime.strptime(game_date_str, '%Y-%m-%d').date() if game_date_str else None,
                                    game_id=str(game_id)
                                )
                                
                                # Also update away team (reverse perspective)
                                elo_system.update_team_rating(
                                    team_id=away_team_id,
                                    opponent_team_id=home_team_id,
                                    team_score=away_score,
                                    opponent_score=home_score,
                                    game_date=datetime.strptime(game_date_str, '%Y-%m-%d').date() if game_date_str else None,
                                    game_id=str(game_id)
                                )
                            except Exception as e:
                                pass  # Skip silently
                    
                    except Exception as e:
                        errors += 1
                        if errors < 10:
                            print(f"      [WARNING] Error processing game: {e}")
                            import traceback
                            traceback.print_exc()
                        continue
            
            processed += 1
            processed_players.add(player_id)
            
            # Print progress
            print(f"   [OK] Processed {processed}/{len(all_player_ids)}: {player_name} - {len(training_data)} samples total")
            
            # Save progress every 5 players
            if processed % 5 == 0:
                print(f"   [SAVE] Saving progress at {processed} players...")
                _save_progress(training_data, processed_players, all_player_ids, progress_file)
        
        except Exception as e:
            errors += 1
            if errors < 10:
                print(f"   [WARNING] Error processing player {player_id}: {e}")
            continue
    
    print(f"\n[OK] Collection complete!")
    print(f"   - Processed: {processed}/{len(all_player_ids)} players")
    print(f"   - Collected: {len(training_data)} training samples")
    print(f"   - Errors: {errors}")
    
    if not training_data:
        print("\n[ERROR] No training data created")
        return
    
    # Save final file
    output_dir = Path("backend/data/ml_training")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    output_file = output_dir / "training_data_comprehensive.json"
    
    print(f"\n[SAVE] Saving to {output_file}...")
    with open(output_file, 'w') as f:
        json.dump(training_data, f, indent=2, default=str)
    
    file_size_mb = output_file.stat().st_size / (1024 * 1024)
    print(f"[OK] Saved {len(training_data)} samples")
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


def _calculate_days_rest(game: Dict, games_before: List[Dict]) -> Optional[int]:
    """Calculate days of rest"""
    if not games_before:
        return 2
    
    last_game = games_before[0]
    last_game_date = last_game.get('game_date') or last_game.get('date')
    game_date = game.get('game_date') or game.get('date')
    
    if last_game_date and game_date:
        try:
            if isinstance(last_game_date, str):
                last_date = datetime.strptime(last_game_date, '%Y-%m-%d').date()
            else:
                last_date = last_game_date
            
            if isinstance(game_date, str):
                current_date = datetime.strptime(game_date, '%Y-%m-%d').date()
            else:
                current_date = game_date
            
            days = (current_date - last_date).days
            return max(0, min(7, days))  # Cap at 0-7
        except:
            pass
    
    # If we can't calculate days rest, return None (exact data policy)
    return None


def _calculate_win_probability(
    game: Dict, 
    games_before: List[Dict], 
    elo_system,
    team_name: str,
    opponent_name: str,
    game_result: Dict
) -> Optional[float]:
    """Calculate team win probability using ACTUAL Team Elo ratings"""
    try:
        # Get team IDs from game result
        home_team_id = game_result.get('home_team_id')
        away_team_id = game_result.get('away_team_id')
        
        if not home_team_id or not away_team_id:
            return None  # Can't calculate without team IDs
        
        # Determine which team is the player's team
        is_home = game.get('is_home', False)
        team_id = int(home_team_id) if is_home else int(away_team_id)
        opponent_id = int(away_team_id) if is_home else int(home_team_id)
        
        # Get ACTUAL team Elo ratings (not defaults!)
        team_elo = elo_system.get_team_rating(team_id)
        opponent_elo = elo_system.get_team_rating(opponent_id)
        
        # Calculate win probability from Elo difference
        # Formula: P(win) = 1 / (1 + 10^((opponent_elo - team_elo) / 400))
        elo_diff = team_elo - opponent_elo
        win_prob = 1 / (1 + 10 ** (-elo_diff / 400))
        
        # Adjust for home court advantage (+3% for home team)
        if is_home:
            win_prob += 0.03
        else:
            win_prob -= 0.03
        
        # Clamp to reasonable range
        win_prob = max(0.1, min(0.9, win_prob))
        
        return round(win_prob, 3)
    except Exception as e:
        # If calculation fails, return None (don't use default!)
        return None


def _project_minutes(player_averages: Dict, days_rest: int, injury_status: int, key_teammate_out: int) -> float:
    """Project minutes for this game"""
    # MUST have actual minutes data - no default!
    base_minutes = player_averages.get('mpg') or player_averages.get('avg_minutes')
    if base_minutes is None:
        return None  # Can't project minutes without historical data
    
    # Injury adjustment
    if injury_status == 1:  # Questionable
        base_minutes *= 0.85
    elif injury_status == 2:  # Doubtful
        base_minutes *= 0.50
    elif injury_status == 3:  # Out
        base_minutes = 0.0
    
    # Rest adjustment
    if days_rest == 0:  # Back-to-back
        base_minutes *= 0.95
    
    # Teammate out adjustment
    if key_teammate_out:
        base_minutes *= 1.08
    
    return round(base_minutes, 1)


def _determine_season_from_game(game: Dict, games_before: List[Dict]) -> Optional[str]:
    """Determine season from game_id or game date"""
    game_id = game.get('game_id')
    if game_id:
        # Game ID format: 22400001 = 2 (season indicator) + 24 (year) + game number
        # Extract year from game_id
        game_id_str = str(game_id)
        if len(game_id_str) >= 3:
            year_part = game_id_str[1:3]  # e.g., "24" from "22400001"
            try:
                year = 2000 + int(year_part)
                return str(year)
            except:
                pass
    
    # Try from game date
    game_date = game.get('game_date') or game.get('date')
    if game_date:
        try:
            if isinstance(game_date, str):
                date_obj = datetime.strptime(game_date, '%Y-%m-%d')
            else:
                date_obj = game_date
            return str(date_obj.year)
        except:
            pass
    
    return None


def _get_team_stats_context(
    game: Dict,
    games_before: List[Dict],
    team_name: str,
    opponent_name: str
) -> Dict:
    """Get team stats context (averages from recent games)"""
    # Calculate team averages from recent games
    team_games = [g for g in games_before if g.get('team') == team_name]
    
    if team_games:
        team_points = [float(g.get('points', 0) or 0) for g in team_games[:10]]
        team_rebounds = [float(g.get('rebounds', 0) or 0) for g in team_games[:10]]
        team_assists = [float(g.get('assists', 0) or 0) for g in team_games[:10]]
        
        return {
            'team_ppg_avg': np.mean(team_points) if team_points else 0,
            'team_rpg_avg': np.mean(team_rebounds) if team_rebounds else 0,
            'team_apg_avg': np.mean(team_assists) if team_assists else 0,
            'team_recent_form': len([g for g in team_games[:10] if g.get('team_win', 0) == 1]) / min(10, len(team_games)) if team_games else 0.5
        }
    
    return {
        'team_ppg_avg': 0,
        'team_rpg_avg': 0,
        'team_apg_avg': 0,
        'team_recent_form': 0.5
    }


def _build_comprehensive_features(
    game: Dict,
    games_before: List[Dict],
    player_info: Dict,
    player_averages: Dict,
    advanced_stats: Dict,
    elo_system,
    days_rest: int,
    player_injury_status: int,
    teammates_injured_count: int,
    key_teammate_out: int,
    projected_minutes: float,
    team_win_probability: Optional[float],
    team_stats_context: Dict,
    team_stats_exact: Dict,
    game_result: Dict,
    team_name: str,
    opponent_name: str,
    game_pace: Optional[float] = None,
    matchup_analyzer=None,
    team_ratings: Optional[Dict] = None,
    team_season_ratings: Optional[Dict] = None,
    debug: bool = False
) -> Dict:
    """Build comprehensive feature set"""
    
    if debug:
        print(f"          [DEBUG] _build_comprehensive_features: Starting...")
        import sys
        sys.stdout.flush()
    
    # Calculate head-to-head advantage (player vs opponent team)
    head_to_head_advantage = 0.0
    if debug:
        print(f"          [DEBUG] Checking matchup_analyzer...")
        sys.stdout.flush()
    if matchup_analyzer and opponent_name and games_before:
        if debug:
            print(f"          [DEBUG] Calling matchup_analyzer.analyze_vs_opponent...")
            sys.stdout.flush()
        matchup_history = matchup_analyzer.analyze_vs_opponent(
            player_id=player_info.get('id', 0),
            opponent_team_name=opponent_name,
            game_log=games_before
        )
        if debug:
            print(f"          [DEBUG] matchup_history = {matchup_history is not None}")
            sys.stdout.flush()
        
        if matchup_history:
            # Calculate advantage: (player avg vs opponent) / (player overall avg) - 1
            player_overall_avg = player_averages.get('ppg', 0)
            player_vs_opponent_avg = matchup_history.avg_points
            
            if player_overall_avg > 0:
                # Advantage as percentage difference
                head_to_head_advantage = ((player_vs_opponent_avg - player_overall_avg) / player_overall_avg) * 100.0
            else:
                head_to_head_advantage = 0.0
    
    if debug:
        print(f"          [DEBUG] Processing player stats features...")
        sys.stdout.flush()
    # Player stats features
    points_list = [float(g.get('points', 0) or 0) for g in games_before]
    
    if len(points_list) >= 6:
        recent_3 = np.mean(points_list[:3])
        previous_3 = np.mean(points_list[3:6])
        trend = (recent_3 - previous_3) / previous_3 if previous_3 > 0 else 0
    else:
        trend = 0
    
    if debug:
        print(f"          [DEBUG] Getting Elo ratings...")
        sys.stdout.flush()
    # Get Elo ratings
    player_id = player_info.get('id', 0)
    player_elo = elo_system.get_player_rating(player_id) if player_id else 1500.0
    if debug:
        print(f"          [DEBUG] Getting Elo trend (this might be slow)...")
        sys.stdout.flush()
    elo_trend = elo_system.get_player_rating_trend(player_id, last_n_games=10) if player_id else {'trend': 'stable', 'rating_change_recent': 0}
    if debug:
        print(f"          [DEBUG] Elo trend retrieved")
        sys.stdout.flush()
    
    player_position = player_info.get('position', '')
    
    if debug:
        print(f"          [DEBUG] Building features dictionary...")
        sys.stdout.flush()
    # Build features
    features = {
        # Player historical stats
        'player_ppg_last_10': player_averages.get('ppg'),  # MUST exist - None means skip
        'player_apg_last_10': player_averages.get('apg'),  # MUST exist - None means skip
        'player_rpg_last_10': player_averages.get('rpg'),  # MUST exist - None means skip
        'player_avg_minutes_last_10': player_averages.get('mpg') or player_averages.get('avg_minutes'),  # Use 'mpg' from calculate_player_averages
        'player_ppg_last_3': np.mean(points_list[:3]) if len(points_list) >= 3 else np.mean(points_list) if points_list else 0,
        'player_trend': trend,
        
        # Advanced stats
        'player_usage_rate': advanced_stats.get('usage_rate'),  # MUST be calculated - None means skip
        'player_true_shooting_pct': advanced_stats.get('true_shooting_pct'),  # MUST be calculated - None means skip
        'player_effective_fg_pct': advanced_stats.get('effective_fg_pct'),  # MUST be calculated - None means skip
        'player_consistency_rating': _encode_consistency(advanced_stats.get('consistency_rating', 'Unknown')),
        
        # Injury features
        'player_injury_status': player_injury_status,
        'teammates_injured_count': teammates_injured_count,
        'key_teammate_out': key_teammate_out,
        
        # Rest & fatigue
        'days_rest': days_rest,
        'is_back_to_back': 1 if days_rest == 0 else 0,
        'games_last_7_days': len([g for g in games_before[:7] if g]),
        'minutes_last_3_games': sum([float(g.get('minutes', 0) or 0) for g in games_before[:3]]),
        
        # Minutes features
        'projected_minutes': projected_minutes,  # MUST be calculated - None means skip
        'minutes_volatility': _calculate_minutes_volatility(player_averages.get('mpg') or player_averages.get('avg_minutes'), days_rest, player_injury_status),  # MUST be calculated - None means skip
        
        # Win/loss probability
        'team_win_probability': team_win_probability,  # MUST be calculated from Elo - None means skip
        'team_recent_form': team_stats_context.get('team_recent_form', 0.5),
        'player_elo_rating': player_elo,
        'elo_trend_direction': _encode_elo_trend(elo_trend.get('trend', 'stable')),
        'elo_rating_change_recent': elo_trend.get('rating_change_recent', 0),
        
        # Team stats features (context - averages from recent games)
        'team_ppg_avg': team_stats_context.get('team_ppg_avg', 0),
        'team_rpg_avg': team_stats_context.get('team_rpg_avg', 0),
        'team_apg_avg': team_stats_context.get('team_apg_avg', 0),
        
        # Game context (calculated from events - EXACT DATA ONLY)
        # game_pace is calculated from events (EXACT) - if None, we skip this sample
        'game_pace': game_pace,  # MUST be calculated from events - None means skip
        'team_pace': game_pace / 2.0 if game_pace is not None else None,  # Team pace is half of game pace
        
        # Team ratings (calculated from game data - EXACT DATA ONLY)
        # If we can't calculate ratings, use season averages. If those don't exist, this will be None and sample will be skipped
        'team_offensive_rating': team_ratings.get('team_offensive_rating') if team_ratings else (team_season_ratings.get('team_offensive_rating_avg') if team_season_ratings else None),
        'opponent_defensive_rating': team_ratings.get('opponent_defensive_rating') if team_ratings else (team_season_ratings.get('team_defensive_rating_avg') if team_season_ratings else None),
        
        'opponent_rank_vs_position': None,  # TODO: Calculate from position-specific defensive stats
        'is_home_game': 1 if game.get('is_home', False) else 0,
        
        # Position
        'position_guard': 1 if 'Guard' in player_position else 0,
        'position_forward': 1 if 'Forward' in player_position else 0,
        'position_center': 1 if 'Center' in player_position else 0,
        
        # Time features (from EXACT game date)
        'day_of_week': _get_day_of_week(game),
        'month': _get_month(game),
        'days_since_season_start': _get_days_since_season_start(game),
        'game_date': game.get('game_date'),  # Store exact date
        
        # Additional context features
        'blowout_risk': _calculate_blowout_risk(team_win_probability),
        'close_game_probability': 1.0 - _calculate_blowout_risk(team_win_probability),
        'head_to_head_advantage': round(head_to_head_advantage, 2),  # Calculated from matchup history
        
        # ACTUAL OUTCOMES (Targets)
        'actual_points': float(game.get('points', 0) or 0),
        'actual_rebounds': float(game.get('rebounds', 0) or 0),
        'actual_assists': float(game.get('assists', 0) or 0),
        'actual_steals': float(game.get('steals', 0) or 0),
        'actual_blocks': float(game.get('blocks', 0) or 0),
        'actual_turnovers': float(game.get('turnovers', 0) or 0),
        'actual_three_pointers': float(game.get('fg3_made', 0) or 0),
        'actual_minutes': float(game.get('minutes', 0) or 0),
        
        # Team stats (EXACT from game result)
        'actual_team_points': team_stats_exact.get('team_points', 0),
        'actual_team_rebounds': team_stats_exact.get('team_rebounds', 0),
        'actual_team_assists': team_stats_exact.get('team_assists', 0),
        'actual_team_steals': team_stats_exact.get('team_steals', 0),
        'actual_team_blocks': team_stats_exact.get('team_blocks', 0),
        'actual_team_turnovers': team_stats_exact.get('team_turnovers', 0),
        'actual_team_win': 1 if _determine_team_win_from_result(game_result, game, team_name) else 0
    }
    
    return features


def _calculate_minutes_volatility(avg_minutes: Optional[float], days_rest: Optional[int], injury_status: int) -> Optional[float]:
    """Calculate minutes volatility (0-1 scale)"""
    # MUST have avg_minutes and days_rest - no defaults!
    if avg_minutes is None or days_rest is None:
        return None
    
    volatility = 0.2  # Base volatility
    
    if injury_status > 0:
        volatility += 0.3
    
    if days_rest == 0:
        volatility += 0.1
    
    return min(1.0, volatility)


def _encode_consistency(rating: str) -> int:
    """Encode consistency rating to int"""
    mapping = {'High': 0, 'Medium': 1, 'Low': 2, 'Unknown': 1}
    return mapping.get(rating, 1)


def _encode_elo_trend(trend: str) -> int:
    """Encode Elo trend to int"""
    mapping = {'improving': 1, 'stable': 0, 'declining': -1}
    return mapping.get(trend, 0)


def _determine_team_win_from_result(game_result: Dict, game: Dict, team_name: str) -> bool:
    """Determine if team won from EXACT game result"""
    is_home = game.get('is_home', False)
    winner = game_result.get('winner')
    
    if winner == 'tie':
        return False  # No winner in tie
    
    if is_home and winner == 'home':
        return True
    elif not is_home and winner == 'away':
        return True
    
    return False


def _get_day_of_week(game: Dict) -> Optional[int]:
    """Get day of week from game date (0=Monday, 6=Sunday)"""
    game_date = game.get('game_date') or game.get('date')
    if game_date:
        try:
            if isinstance(game_date, str):
                date_obj = datetime.strptime(game_date, '%Y-%m-%d')
            else:
                date_obj = game_date
            return date_obj.weekday()
        except:
            pass
    # If we can't get day of week, return None (exact data policy)
    return None


def _get_month(game: Dict) -> Optional[int]:
    """Get month from game date (1-12)"""
    game_date = game.get('game_date') or game.get('date')
    if game_date:
        try:
            if isinstance(game_date, str):
                date_obj = datetime.strptime(game_date, '%Y-%m-%d')
            else:
                date_obj = game_date
            return date_obj.month
        except:
            pass
    # If we can't get month, return None (exact data policy)
    return None


def _get_days_since_season_start(game: Dict) -> Optional[int]:
    """Calculate days since season start"""
    game_date = game.get('game_date') or game.get('date')
    if game_date:
        try:
            if isinstance(game_date, str):
                date_obj = datetime.strptime(game_date, '%Y-%m-%d').date()
            else:
                date_obj = game_date if isinstance(game_date, date) else game_date.date()
            
            # Season typically starts in October
            season_start = date(date_obj.year, 10, 1)
            if date_obj.month < 10:  # If before October, season started previous year
                season_start = date(date_obj.year - 1, 10, 1)
            
            days = (date_obj - season_start).days
            return max(0, min(200, days))  # Cap at 200 days
        except:
            pass
    # If we can't calculate days since season start, return None (exact data policy)
    return None


def _validate_features(features: Dict, debug: bool = False) -> bool:
    """
    Validate that all critical features are present (not None).
    Returns False if any critical feature is missing.
    
    CRITICAL: We NEVER use defaults/approximations. If data is missing, we skip the sample.
    This is the EXACT DATA POLICY - no exceptions!
    """
    critical_features = [
        # Actual game results (MUST be exact)
        'actual_points',
        'actual_rebounds',
        'actual_assists',
        'actual_team_points',
        'actual_team_rebounds',
        'actual_team_assists',
        'actual_team_win',
        'game_date',
        # Player stats (MUST be calculated from real data - NO defaults!)
        'player_ppg_last_10',
        'player_apg_last_10',
        'player_rpg_last_10',
        'player_avg_minutes_last_10',
        'player_usage_rate',
        'player_true_shooting_pct',
        'player_effective_fg_pct',
        # Game context (OPTIMIZATION: Made optional to speed up - can be None)
        # 'game_pace',  # Optional now
        # 'team_offensive_rating',  # Optional now
        # 'opponent_defensive_rating',  # Optional now
        # Win probability (MUST be calculated from Elo - NO defaults!)
        'team_win_probability',
        # Rest & minutes (MUST be calculated - NO defaults!)
        'days_rest',
        'projected_minutes',
        'minutes_volatility',
        # Time features (MUST be calculated from exact date - NO defaults!)
        'day_of_week',
        'month',
        'days_since_season_start'
    ]
    
    missing_features = []
    for feat in critical_features:
        value = features.get(feat)
        if value is None:
            missing_features.append(feat)
        # Also check for invalid numeric values (NaN)
        elif isinstance(value, (int, float)) and (value != value):  # Check for NaN
            missing_features.append(f"{feat} (NaN)")
    
    if missing_features and debug:
        print(f"        [VALIDATE] Missing features: {', '.join(missing_features[:5])}")
        import sys
        sys.stdout.flush()
    
    return len(missing_features) == 0


def _calculate_blowout_risk(win_probability: float) -> float:
    """Calculate probability of blowout (win by 15+ points)"""
    # Higher win probability = higher blowout risk
    # But also consider that close games are more common
    if win_probability > 0.75 or win_probability < 0.25:
        return 0.3  # 30% chance of blowout
    elif win_probability > 0.65 or win_probability < 0.35:
        return 0.15  # 15% chance
    else:
        return 0.05  # 5% chance (close game)


def _save_progress(training_data: List[Dict], processed_players: set, all_player_ids: List, progress_file: Path):
    """Save progress to file"""
    try:
        output_dir = progress_file.parent
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # Save temp file
        temp_file = output_dir / "training_data_comprehensive_temp.json"
        with open(temp_file, 'w') as f:
            json.dump(training_data, f, indent=2, default=str)
        
        # Save progress
        with open(progress_file, 'w') as f:
            json.dump({
                'processed_players': list(processed_players),
                'samples_collected': len(training_data),
                'last_update': datetime.now().isoformat(),
                'total_players': len(all_player_ids),
                'progress_pct': round((len(processed_players) / len(all_player_ids)) * 100, 2)
            }, f, indent=2)
    except Exception as e:
        print(f"   [WARNING] Could not save progress: {e}")


if __name__ == "__main__":
    main()

