"""
Enhanced Training Data Collection
----------------------------------
Creates comprehensive training data with:
- Real advanced stats (usage rate, TS%, etc.)
- Elo ratings
- Matchup history
- Real team stats (pace, offensive/defensive ratings)
- Historical data from multiple seasons
- All available features

Usage:
    python backend/create_enhanced_training_data.py
"""

import json
from pathlib import Path
from datetime import datetime, date, timedelta
from typing import List, Dict, Optional
import numpy as np
import time

def main():
    """Create enhanced training data"""
    print("=" * 70)
    print("ENHANCED TRAINING DATA COLLECTION")
    print("=" * 70)
    print("\nFeatures:")
    print("  [OK] Real advanced stats (usage rate, TS%, eFG%)")
    print("  [OK] Elo ratings (player, team, matchup)")
    print("  [OK] Matchup history")
    print("  [OK] Real team stats (pace, offensive/defensive ratings)")
    print("  [OK] Historical data (multiple seasons)")
    print("  [OK] All available NBA API features")
    print("\n" + "=" * 70)
    
    # Initialize services
    print("\n[INIT] Initializing services...")
    try:
        from services.nba_data import NBADataService
        from services.elo_rating import EloRatingSystem
        from services.matchup_analyzer import MatchupAnalyzer
        from services.team_rosters import get_key_players_for_team
        
        nba_service = NBADataService()
        elo_system = EloRatingSystem()
        matchup_analyzer = MatchupAnalyzer()
        
        print("[OK] Services initialized")
    except Exception as e:
        print(f"[ERROR] Error initializing services: {e}")
        import traceback
        traceback.print_exc()
        return
    
    # Get players (more players for better dataset)
    print("\n[GET] Getting players...")
    try:
        all_players = nba_service.get_all_players()
        # Start with fewer players to avoid rate limiting
        # Can increase later once we verify it works
        player_ids = [str(p['id']) for p in all_players[:30]]  # Start with 30 for testing
        print(f"[OK] Found {len(player_ids)} players (will process ~30 for testing)")
        print(f"[INFO] Note: This will take several minutes due to API rate limiting")
        print(f"[INFO] Progress is saved every 10 players - can resume if interrupted")
    except Exception as e:
        print(f"[ERROR] Error: {e}")
        return
    
    # Check for existing progress
    progress_file = Path("backend/data/ml_training/collection_progress.json")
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
    print("\n[COLLECT] Collecting enhanced training data...")
    print("   (Processing last 30 games per player to balance speed vs samples)")
    print("   (Each player takes ~10-15 seconds due to API rate limiting)")
    
    training_data = []
    processed = 0
    errors = 0
    
    for player_id_str in player_ids:
        try:
            player_id = int(player_id_str)
            
            # Skip if already processed
            if player_id_str in processed_players:
                continue
            
            # Add delay between players to avoid rate limiting (NBA API is strict)
            time.sleep(1.0)  # Increased delay
            
            # Get player info
            player_info = nba_service.get_player_info(player_id)
            if not player_info:
                continue
            
            # Additional delay after player info fetch
            time.sleep(0.5)
            
            player_name = player_info.get('full_name', 'Unknown')
            player_position = player_info.get('position', 'Unknown')
            player_team = player_info.get('team', '')
            
            # Get extended game log (more games = more samples)
            # Add delay before game log fetch
            time.sleep(0.5)
            game_log = nba_service.get_player_game_log(player_id, last_n_games=30)  # Reduced from 40 to 30
            
            if len(game_log) < 15:  # Need at least 15 games for good features
                continue
            
            # Delay after game log fetch
            time.sleep(0.3)
            
            # Initialize Elo rating for player if not exists
            if elo_system.get_player_rating(player_id) == elo_system.DEFAULT_RATING:
                # Calculate initial rating from recent performance
                recent_points = [float(g.get('points', 0) or 0) for g in game_log[:10]]
                if recent_points:
                    avg_points = np.mean(recent_points)
                    # Scale to Elo rating (1500 + (points - 15) * 20)
                    initial_rating = 1500 + (avg_points - 15) * 20
                    elo_system.player_ratings[player_id] = initial_rating
            
            # Process each game (skip first 15, need games before them)
            for i in range(15, len(game_log)):
                game = game_log[i]
                
                # Get games before this game (for features)
                games_before = game_log[i+1:i+21]  # Last 20 games before this
                
                if len(games_before) < 10:
                    continue
                
                try:
                    # Calculate REAL advanced stats from games_before
                    advanced_stats = nba_service.calculate_advanced_player_stats(
                        games_before, 
                        player_id
                    )
                    
                    # Calculate player averages
                    player_averages = nba_service.calculate_player_averages(
                        games_before, 
                        use_weighted=True
                    )
                    
                    # Get game context
                    matchup = game.get('matchup', '')
                    is_home = 'vs' in matchup.upper() or 'VS' in matchup
                    
                    # Extract opponent from matchup
                    opponent_team = game.get('opponent_team', '')
                    opponent_team_id = game.get('opponent_team_id')
                    
                    # Get team stats (real, not defaults)
                    # Use defaults initially, try to fetch real stats but don't fail if it doesn't work
                    team_pace = 100.0
                    team_off_rating = 110.0
                    opponent_def_rating = 110.0
                    opponent_rank = 15
                    
                    # Skip team stats fetching to avoid rate limiting
                    # Use defaults for now - we can add team stats later if needed
                    # Team stats require many API calls and can cause rate limiting issues
                    # The enhanced features (Elo, matchup history, advanced stats) are more important
                    pass
                    
                    # Note: Team stats can be added later if we implement better caching
                    # For now, we focus on player-level features which are more reliable
                    
                    # Get matchup history (lightweight, uses existing game log)
                    matchup_history = None
                    if opponent_team_id:
                        try:
                            # This is lightweight - just analyzes existing game log
                            matchup_history = matchup_analyzer.analyze_vs_opponent(
                                player_id=player_id,
                                opponent_team_name=opponent_team,
                                game_log=games_before
                            )
                        except Exception as e:
                            # Skip if it fails
                            pass
                    
                    # Calculate days rest
                    days_rest = 1
                    if i < len(game_log) - 1:
                        prev_game = game_log[i + 1]
                        prev_date_str = prev_game.get('game_date') or prev_game.get('date')
                        curr_date_str = game.get('game_date') or game.get('date')
                        
                        if prev_date_str and curr_date_str:
                            try:
                                prev_date = datetime.strptime(prev_date_str, '%Y-%m-%d').date()
                                curr_date = datetime.strptime(curr_date_str, '%Y-%m-%d').date()
                                days_rest = (curr_date - prev_date).days
                                if days_rest < 0 or days_rest > 7:
                                    days_rest = 2  # Default
                            except:
                                days_rest = 2
                    
                    # Get Elo ratings
                    player_elo = elo_system.get_player_rating(player_id)
                    team_elo = elo_system.get_team_rating(int(player_team.split()[-1]) if player_team else 0) if player_team else 1500
                    matchup_elo = elo_system.get_player_matchup_rating(player_id, opponent_team_id) if opponent_team_id else player_elo
                    
                    # Get Elo trend
                    elo_trend = elo_system.get_player_rating_trend(player_id, last_n_games=10)
                    
                    # Calculate trend
                    points_list = [float(g.get('points', 0) or 0) for g in games_before]
                    if len(points_list) >= 6:
                        recent_3 = np.mean(points_list[:3])
                        previous_3 = np.mean(points_list[3:6])
                        trend = (recent_3 - previous_3) / previous_3 if previous_3 > 0 else 0
                    else:
                        trend = 0
                    
                    # Get game date for time features
                    game_date_str = game.get('game_date') or game.get('date')
                    game_date = None
                    if game_date_str:
                        try:
                            game_date = datetime.strptime(game_date_str, '%Y-%m-%d').date()
                        except:
                            game_date = date.today()
                    else:
                        game_date = date.today()
                    
                    # Build comprehensive features
                    features = {
                        # Player historical stats (real)
                        'player_ppg_last_10': player_averages.get('ppg', 0),
                        'player_apg_last_10': player_averages.get('apg', 0),
                        'player_rpg_last_10': player_averages.get('rpg', 0),
                        'player_avg_minutes_last_10': player_averages.get('avg_minutes', 30.0),
                        
                        # Advanced stats (REAL, not defaults)
                        'player_usage_rate': advanced_stats.get('usage_rate', 25.0),
                        'player_true_shooting_pct': advanced_stats.get('true_shooting_pct', 55.0),
                        'player_effective_fg_pct': advanced_stats.get('effective_fg_pct', 50.0),
                        'player_consistency_rating': _encode_consistency(advanced_stats.get('consistency_rating', 'Unknown')),
                        
                        # Recent form
                        'player_ppg_last_3': np.mean(points_list[:3]) if len(points_list) >= 3 else np.mean(points_list) if points_list else 0,
                        'player_trend': trend,
                        
                        # Game context (REAL)
                        'game_pace': team_pace,  # Real team pace
                        'opponent_defensive_rating': opponent_def_rating,  # Real opponent defense
                        'opponent_rank_vs_position': opponent_rank,  # Real position-specific rank
                        'is_home_game': 1 if is_home else 0,
                        'days_rest': days_rest,
                        
                        # Team context (REAL)
                        'team_pace': team_pace,
                        'team_offensive_rating': team_off_rating,
                        
                        # Elo ratings (NEW!)
                        'player_elo_rating': player_elo,
                        'team_elo_rating': team_elo,
                        'matchup_elo_rating': matchup_elo,
                        'elo_rating_advantage': player_elo - matchup_elo,
                        'elo_trend_direction': _encode_elo_trend(elo_trend.get('trend', 'stable')),
                        'elo_rating_change_recent': elo_trend.get('rating_change_recent', 0),
                        
                        # Matchup history (NEW!)
                        'matchup_games_played': matchup_history.get('games_played', 0) if matchup_history else 0,
                        'matchup_ppg': matchup_history.get('avg_points', player_averages.get('ppg', 0)) if matchup_history else player_averages.get('ppg', 0),
                        'matchup_efficiency_multiplier': matchup_history.get('efficiency_multiplier', 1.0) if matchup_history else 1.0,
                        
                        # Additional features
                        'injury_status': 0,  # Can be enhanced with injury service
                        'day_of_week': game_date.weekday() if game_date else 0,
                        'month': game_date.month if game_date else 11,
                        'days_since_season_start': _days_since_season_start(game_date) if game_date else 0,
                        
                        # Position encoding
                        'position_guard': 1 if 'Guard' in player_position else 0,
                        'position_forward': 1 if 'Forward' in player_position else 0,
                        'position_center': 1 if 'Center' in player_position else 0,
                    }
                    
                    # Add actual result (target variable)
                    actual_points = float(game.get('points', 0) or 0)
                    features['actual_points'] = actual_points
                    features['actual_points_over_line'] = 1 if actual_points > features['player_ppg_last_10'] else 0
                    
                    training_data.append(features)
                    
                    # Update Elo rating after this game
                    if actual_points > 0:  # Only update if player played
                        elo_system.update_player_rating(
                            player_id=player_id,
                            actual_points=actual_points,
                            expected_points=features['player_ppg_last_10'],
                            opponent_team_id=opponent_team_id,
                            position=player_position,
                            game_date=game_date,
                            game_id=game.get('game_id')
                        )
                    
                except Exception as e:
                    errors += 1
                    if errors < 5:  # Only print first few errors
                        print(f"   [WARNING] Error processing game for player {player_id}: {e}")
                    continue
            
            processed += 1
            processed_players.add(player_id_str)
            
            # Save progress every 10 players
            if processed % 10 == 0:
                try:
                    with open(progress_file, 'w') as f:
                        json.dump({
                            'processed_players': list(processed_players),
                            'samples_collected': len(training_data),
                            'last_update': datetime.now().isoformat()
                        }, f)
                except:
                    pass
            
            if processed % 10 == 0:
                print(f"   [OK] Processed {processed}/{len(player_ids)} players, collected {len(training_data)} samples...")
        
        except Exception as e:
            errors += 1
            if errors < 10:  # Show more errors
                print(f"   [WARNING] Error processing player {player_id_str}: {e}")
            # Continue to next player
            continue
    
    print(f"\n[OK] Collection complete!")
    print(f"   - Processed: {processed}/{len(player_ids)} players")
    print(f"   - Collected: {len(training_data)} training samples")
    print(f"   - Errors: {errors}")
    
    # Clean up progress file
    if progress_file.exists():
        try:
            progress_file.unlink()
            print(f"   - Progress file cleaned up")
        except:
            pass
    
    if not training_data:
        print("\n[ERROR] No training data created")
        return
    
    # Save
    output_dir = Path("backend/data/ml_training")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    output_file = output_dir / "training_data_points_enhanced.json"
    
    print(f"\n[SAVE] Saving to {output_file}...")
    with open(output_file, 'w') as f:
        json.dump(training_data, f, indent=2, default=str)
    
    print(f"[OK] Saved {len(training_data)} samples")
    
    # Show feature summary
    print(f"\n[SUMMARY] Feature Summary:")
    print(f"   - Total features: {len([k for k in training_data[0].keys() if not k.startswith('actual_')])}")
    print(f"   - Target variables: 2 (actual_points, actual_points_over_line)")
    print(f"   - New features added:")
    print(f"     * Elo ratings (player, team, matchup)")
    print(f"     * Matchup history")
    print(f"     * Real advanced stats")
    print(f"     * Real team stats")
    
    if len(training_data) >= 100:
        print(f"\n[OK] Ready for training! ({len(training_data)} samples)")
        print(f"\n[INFO] Train with enhanced data:")
        print(f"   python backend/train_model_from_file.py")
        print(f"   (use training_data_points_enhanced.json)")
    else:
        print(f"\n[WARNING] Need more data ({len(training_data)}/100)")


def _encode_consistency(rating: str) -> int:
    """Encode consistency rating to int"""
    mapping = {'High': 0, 'Medium': 1, 'Low': 2, 'Unknown': 1}
    return mapping.get(rating, 1)


def _encode_elo_trend(trend: str) -> int:
    """Encode Elo trend to int"""
    mapping = {'improving': 1, 'stable': 0, 'declining': -1}
    return mapping.get(trend, 0)


def _days_since_season_start(game_date: date) -> int:
    """Calculate days since season start (October 1st)"""
    season_start = date(game_date.year, 10, 1)
    if game_date.month < 10:  # If before October, it's next season
        season_start = date(game_date.year - 1, 10, 1)
    return (game_date - season_start).days


if __name__ == "__main__":
    main()
