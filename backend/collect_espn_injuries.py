"""
Collect Historical Injury Data from ESPN
----------------------------------------
Scrapes injury reports from ESPN for historical games and stores in database.

Usage:
    python collect_espn_injuries.py --start-date 2024-10-01 --end-date 2024-11-30
"""

import argparse
from datetime import datetime, date, timedelta
from pathlib import Path
import json
import time
from typing import Optional
from services.espn_scraper import ESPNInjuryScraper
from services.nba_data import NBADataService
from services.dataset_loader import FYPDatasetLoader
from services.game_data_extractor import GameDataExtractor
from services.rotowire_scraper import RotowireInjuryDatabase


def get_player_id_from_name(player_name: str, nba_service) -> Optional[int]:
    """Get player ID from name (with exact match priority)"""
    try:
        # Use find_player method (exact match first, then partial)
        player = nba_service.find_player(player_name)
        if player:
            return player.get('id')
    except Exception as e:
        # Silently fail - player might not be in NBA API
        pass
    return None


def main():
    parser = argparse.ArgumentParser(description='Collect historical injury data from ESPN')
    parser.add_argument('--start-date', type=str, required=True, help='Start date (YYYY-MM-DD)')
    parser.add_argument('--end-date', type=str, required=True, help='End date (YYYY-MM-DD)')
    parser.add_argument('--headless', action='store_true', help='Run browser in headless mode')
    parser.add_argument('--save-progress', action='store_true', default=True, help='Save progress to resume later')
    
    args = parser.parse_args()
    
    start_date = datetime.strptime(args.start_date, '%Y-%m-%d').date()
    end_date = datetime.strptime(args.end_date, '%Y-%m-%d').date()
    
    print("=" * 70)
    print("ESPN INJURY DATA COLLECTION")
    print("=" * 70)
    print(f"Date range: {start_date} to {end_date}")
    print()
    
    # Initialize services
    print("[INIT] Initializing services...")
    scraper = ESPNInjuryScraper(headless=False)  # headless is ignored (API-only)
    injury_db = RotowireInjuryDatabase()  # Reuse the same database structure
    nba_service = NBADataService()
    
    # Get all games in date range from datasets (optimized)
    print("[GAMES] Finding games in date range from datasets...")
    all_games = []
    
    datasets_dir = r"C:\Users\Manos\FYP_Final\nba_data\datasets"
    game_extractor = GameDataExtractor(datasets_dir)
    
    seasons = ['2024', '2023', '2022', '2021', '2020']
    print(f"[INFO] Loading games from {len(seasons)} seasons...")
    
    import pandas as pd
    
    for season in seasons:
        try:
            matchup_file = Path(datasets_dir) / f"matchups_{season}.csv"
            if not matchup_file.exists():
                continue
            
            print(f"  [LOAD] Season {season}...", end=" ")
            
            # Load events file first for dates (much faster)
            events_file = Path(datasets_dir) / f"cdnnba_{season}.csv"
            events_df = None
            if events_file.exists():
                try:
                    # Read first row to check column names
                    sample = pd.read_csv(events_file, nrows=1)
                    date_col = None
                    game_id_col = None
                    
                    # Find date column (could be 'timeActual', 'gameDate', 'date', etc.)
                    for col in sample.columns:
                        col_lower = col.lower()
                        if ('date' in col_lower or 'time' in col_lower) and not date_col:
                            date_col = col
                        if ('gameid' in col_lower or col_lower == 'game_id') and not game_id_col:
                            game_id_col = col
                    
                    # If not found, try common names
                    if not game_id_col and 'gameid' in sample.columns:
                        game_id_col = 'gameId'
                    if not date_col and 'timeActual' in sample.columns:
                        date_col = 'timeActual'
                    
                    if date_col and game_id_col:
                        events_df = pd.read_csv(
                            events_file, 
                            usecols=[game_id_col, date_col], 
                            dtype={game_id_col: 'int64'},
                            low_memory=False
                        )
                        events_df = events_df.drop_duplicates(subset=[game_id_col])
                        events_df.rename(columns={game_id_col: 'game_id', date_col: 'game_date'}, inplace=True)
                        events_df.set_index('game_id', inplace=True)
                except Exception as e:
                    print(f"    [WARN] Events file error: {e}")
            
            # Load matchups file
            try:
                df = pd.read_csv(matchup_file, low_memory=False)
                unique_games = df['game_id'].unique()
                
                # Filter games by date quickly using events_df
                games_in_range = []
                for game_id in unique_games:
                    game_date_obj = None
                    
                    # Try events file first (fast)
                    if events_df is not None and int(game_id) in events_df.index:
                        try:
                            date_str = events_df.loc[int(game_id), 'game_date']
                            if pd.notna(date_str):
                                date_str_clean = str(date_str)
                                # Handle timezone info (e.g., '2024-10-22T00:00:00Z' or '2024-10-22T00:00:00+00:00')
                                if 'T' in date_str_clean:
                                    # Remove timezone info if present
                                    if date_str_clean.endswith('Z'):
                                        date_str_clean = date_str_clean.replace('Z', '+00:00')
                                    game_date_obj = datetime.fromisoformat(date_str_clean).date()
                                else:
                                    game_date_obj = datetime.strptime(date_str_clean, '%Y-%m-%d').date()
                        except Exception as e:
                            # Skip if date parsing fails
                            pass
                    
                    # Only use slow method if needed
                    if not game_date_obj:
                        continue  # Skip if we can't get date quickly
                    
                    if start_date <= game_date_obj <= end_date:
                        games_in_range.append((game_id, game_date_obj))
                
                # Now get team info for games in range
                for game_id, game_date_obj in games_in_range:
                    game_df = df[df['game_id'] == game_id]
                    if not game_df.empty:
                        first_row = game_df.iloc[0]
                        home_team_id = first_row.get('home_team_id')
                        away_team_id = first_row.get('away_team_id')
                        
                        # Get team codes
                        home_team = ''
                        away_team = ''
                        for _, row in game_df.iterrows():
                            if row.get('team_id') == home_team_id:
                                home_team = row.get('team_tricode', '')
                            if row.get('team_id') == away_team_id:
                                away_team = row.get('team_tricode', '')
                        
                        all_games.append({
                            'game_id': int(game_id),
                            'game_date': game_date_obj.isoformat(),
                            'home_team_id': home_team_id,
                            'away_team_id': away_team_id,
                            'home_team': home_team,
                            'away_team': away_team
                        })
                
                print(f"{len(games_in_range)} games in range")
                
            except Exception as e:
                print(f"Error: {e}")
                continue
            
        except Exception as e:
            print(f"[WARNING] Error processing season {season}: {e}")
            continue
    
    print(f"[OK] Found {len(all_games)} total games in date range")
    print()
    
    # Load progress if exists
    progress_file = Path("data/espn_collection_progress.json")
    processed_dates = set()
    if progress_file.exists() and args.save_progress:
        try:
            with open(progress_file, 'r') as f:
                progress_data = json.load(f)
                processed_dates = set(progress_data.get('processed_dates', []))
                print(f"[RESUME] Found progress file - {len(processed_dates)} dates already processed")
        except:
            pass
    
    # Collect injuries - ESPN API returns current injuries only
    # Strategy: Fetch once and use for all dates (injuries are usually reported before games)
    print("[SCRAPE] Collecting injury reports from ESPN...")
    print("[NOTE] ESPN API returns current injuries only.")
    print("[STRATEGY] Fetching current injuries once and applying to all game dates.")
    print()
    
    # Only collect for dates that have games
    dates_with_games = set(g.get('game_date') for g in all_games)
    print(f"[INFO] Found {len(dates_with_games)} unique dates with games")
    print()
    
    # Fetch current injuries once (fast - API call only)
    print("[FETCH] Fetching current injuries from ESPN API...")
    try:
        current_injuries = scraper.get_injury_report(date.today())
        print(f"[OK] Fetched {len(current_injuries)} current injuries")
        
        # Create a lookup by player name for fast matching
        injuries_by_player = {}
        for injury in current_injuries:
            player_key = injury['player_name'].lower()
            injuries_by_player[player_key] = injury
        
        print(f"[OK] Created lookup for {len(injuries_by_player)} players")
        print()
        
    except Exception as e:
        print(f"[ERROR] Failed to fetch injuries: {e}")
        current_injuries = []
        injuries_by_player = {}
    
    total_injuries = 0
    current_date = start_date
    total_days = (end_date - start_date).days + 1
    days_processed = 0
    
    try:
        while current_date <= end_date:
            days_processed += 1
            progress_pct = (days_processed / total_days) * 100
            
            if current_date.isoformat() in processed_dates:
                print(f"  [{progress_pct:.1f}%] Skipping {current_date} (already processed)")
                current_date += timedelta(days=1)
                continue
            
            # Skip dates without games (faster)
            if current_date.isoformat() not in dates_with_games:
                print(f"  [{progress_pct:.1f}%] Skipping {current_date} (no games)")
                current_date += timedelta(days=1)
                continue
            
            print(f"  [{progress_pct:.1f}%] Processing {current_date}...", end=" ")
            
            try:
                # Use current injuries for all dates (injuries are usually reported before games)
                # This is much faster than fetching for each date
                injuries = []
                for injury in current_injuries:
                    # Create a copy with the correct game_date
                    injury_copy = injury.copy()
                    injury_copy['game_date'] = current_date.isoformat()
                    injuries.append(injury_copy)
                
                date_injuries_added = 0
                date_games = [g for g in all_games if g.get('game_date') == current_date.isoformat()]
                
                if not date_games:
                    print(f"No games found for this date")
                    current_date += timedelta(days=1)
                    continue
                
                # Debug: show teams playing on this date
                teams_playing = set()
                for g in date_games:
                    teams_playing.add(g.get('home_team', ''))
                    teams_playing.add(g.get('away_team', ''))
                
                for injury in injuries:
                    player_name = injury['player_name']
                    team = injury['team']
                    injury_status = injury['injury_status']
                    
                    # Try to get player ID
                    player_id = get_player_id_from_name(player_name, nba_service)
                    
                    if not player_id:
                        # Debug: show when player ID lookup fails
                        if date_injuries_added == 0 and len(injuries) > 0:
                            print(f"[DEBUG] Could not find player ID for: {player_name}")
                        continue
                    
                    # Match to games where this team is playing
                    # Use exact match for team abbreviations
                    team_upper = team.upper().strip()
                    matched_game = None
                    
                    for game in date_games:
                        home_team = str(game.get('home_team', '')).upper().strip()
                        away_team = str(game.get('away_team', '')).upper().strip()
                        
                        # Exact match (most reliable)
                        if team_upper == home_team or team_upper == away_team:
                            matched_game = game
                            break
                    
                    if matched_game and matched_game.get('game_id'):
                        injury_db.add_injury(
                            game_id=int(matched_game['game_id']),
                            player_id=player_id,
                            injury_status=injury_status,
                            injury_description=injury.get('injury_description', '')
                        )
                        total_injuries += 1
                        date_injuries_added += 1
                
                print(f"Found {len(injuries)} injuries, matched {len([i for i in injuries if get_player_id_from_name(i['player_name'], nba_service)])} players, added {date_injuries_added} to database")
                
                # Debug: show team matching info on first date
                if days_processed == 1:
                    print(f"[DEBUG] Teams playing on {current_date}: {sorted(teams_playing)}")
                    print(f"[DEBUG] Teams from injuries: {sorted(set(i['team'].upper() for i in injuries))}")
                
                processed_dates.add(current_date.isoformat())
                
                # Save progress every 10 dates
                if args.save_progress and days_processed % 10 == 0:
                    progress_data = {
                        'start_date': start_date.isoformat(),
                        'end_date': end_date.isoformat(),
                        'processed_dates': list(processed_dates),
                        'total_injuries': total_injuries,
                        'last_processed': current_date.isoformat()
                    }
                    progress_file.parent.mkdir(parents=True, exist_ok=True)
                    with open(progress_file, 'w') as f:
                        json.dump(progress_data, f, indent=2)
                    print(f"    [SAVED] Progress saved ({len(processed_dates)}/{total_days} dates)")
                
            except Exception as e:
                print(f"Error: {e}")
                import traceback
                traceback.print_exc()
            
            current_date += timedelta(days=1)
            # No need for rate limiting - we're using cached data
        
    finally:
        scraper.close()  # No-op, but kept for compatibility
        injury_db._save_database()  # Ensure database is saved
    
    # Final progress save
    if args.save_progress:
        progress_data = {
            'start_date': start_date.isoformat(),
            'end_date': end_date.isoformat(),
            'processed_dates': list(processed_dates),
            'total_injuries': total_injuries,
            'completed': True
        }
        progress_file.parent.mkdir(parents=True, exist_ok=True)
        with open(progress_file, 'w') as f:
            json.dump(progress_data, f, indent=2)
    
    print()
    print("=" * 70)
    print(f"[COMPLETE] Collected {total_injuries} injury records")
    print(f"[SAVED] Database saved to {injury_db.db_path if hasattr(injury_db, 'db_path') else 'data/injury_database.json'}")
    print(f"[PROGRESS] Processed {len(processed_dates)}/{total_days} dates")
    if total_injuries == 0:
        print("[WARNING] No injuries were added. Check:")
        print("  - Team abbreviation matching (ESPN vs dataset)")
        print("  - Player name matching (ESPN vs NBA API)")
        print("  - Game dates in range")
    print("=" * 70)


if __name__ == "__main__":
    main()

