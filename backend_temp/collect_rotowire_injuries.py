"""
Collect Historical Injury Data from Rotowire
---------------------------------------------
Scrapes injury reports from Rotowire for historical games and stores in database.

Usage:
    python collect_rotowire_injuries.py --start-date 2024-10-01 --end-date 2024-11-30
"""

import argparse
from datetime import datetime, date, timedelta
from pathlib import Path
import json
import time
from typing import Optional
from services.rotowire_scraper import RotowireScraper, RotowireInjuryDatabase
from services.nba_data import NBADataService
from services.dataset_loader import FYPDatasetLoader
from services.game_data_extractor import GameDataExtractor


def get_player_id_from_name(player_name: str, nba_service) -> Optional[int]:
    """Get player ID from name"""
    try:
        players = nba_service.search_players(player_name)
        if players:
            return players[0].get('id')
    except:
        pass
    return None


def main():
    parser = argparse.ArgumentParser(description='Collect historical injury data from Rotowire')
    parser.add_argument('--start-date', type=str, required=True, help='Start date (YYYY-MM-DD)')
    parser.add_argument('--end-date', type=str, required=True, help='End date (YYYY-MM-DD)')
    parser.add_argument('--username', type=str, help='Rotowire username (or set ROTOWIRE_USERNAME env var)')
    parser.add_argument('--password', type=str, help='Rotowire password (or set ROTOWIRE_PASSWORD env var)')
    parser.add_argument('--headless', action='store_true', help='Run browser in headless mode')
    parser.add_argument('--save-progress', action='store_true', default=True, help='Save progress to resume later')
    
    args = parser.parse_args()
    
    start_date = datetime.strptime(args.start_date, '%Y-%m-%d').date()
    end_date = datetime.strptime(args.end_date, '%Y-%m-%d').date()
    
    print("=" * 70)
    print("ROTOWIRE INJURY DATA COLLECTION")
    print("=" * 70)
    print(f"Date range: {start_date} to {end_date}")
    print()
    
    # Initialize services
    print("[INIT] Initializing services...")
    cookies_file = r"C:\Users\Manos\nba-ai-tutor\rotowire_cookies.json"
    scraper = RotowireScraper(
        username=args.username,
        password=args.password,
        cookies_file=cookies_file if Path(cookies_file).exists() else None,
        headless=args.headless if args.headless else False
    )
    
    injury_db = RotowireInjuryDatabase()
    nba_service = NBADataService()
    
    # Login to Rotowire
    print("[LOGIN] Logging into Rotowire...")
    if not scraper._login():
        print("[ERROR] Failed to login to Rotowire. Check credentials.")
        return
    
    # Get all games in date range from datasets (faster, no API calls)
    print("[GAMES] Finding games in date range from datasets...")
    all_games = []
    
    # Get games from FYP datasets
    datasets_dir = r"C:\Users\Manos\FYP_Final\nba_data\datasets"
    fyp_loader = FYPDatasetLoader(datasets_dir)
    game_extractor = GameDataExtractor(datasets_dir)
    
    # Get all available seasons
    seasons = ['2024', '2023', '2022', '2021', '2020']
    
    print(f"[INFO] Loading games from {len(seasons)} seasons...")
    
    for season in seasons:
        try:
            # Load matchups to get game IDs
            matchup_file = Path(datasets_dir) / f"matchups_{season}.csv"
            if not matchup_file.exists():
                print(f"  [SKIP] Season {season}: matchups file not found")
                continue
            
            print(f"  [LOAD] Processing season {season}...", end=" ")
            import pandas as pd
            df = pd.read_csv(matchup_file)
            
            # Get unique game IDs
            unique_games = df['game_id'].unique()
            print(f"{len(unique_games)} games found")
            
            # Extract date from game_id or try to get from events file (faster)
            # Game IDs often contain date info, or we can check events file
            events_file = Path(datasets_dir) / f"cdnnba_{season}.csv"
            events_df = None
            if events_file.exists():
                try:
                    # Only load date column for speed
                    events_df = pd.read_csv(events_file, usecols=['game_id', 'game_date'], dtype={'game_id': 'int64'})
                    events_df = events_df.drop_duplicates(subset=['game_id'])
                    events_df.set_index('game_id', inplace=True)
                    print(f"    [OK] Loaded game dates from events file")
                except Exception as e:
                    print(f"    [WARN] Could not load events file: {e}")
            
            games_this_season = 0
            for game_id in unique_games:
                game_date_obj = None
                
                # Try to get date from events file first (much faster)
                if events_df is not None and int(game_id) in events_df.index:
                    try:
                        date_str = events_df.loc[int(game_id), 'game_date']
                        if pd.notna(date_str):
                            game_date_obj = datetime.fromisoformat(str(date_str)).date()
                    except:
                        pass
                
                # Fallback: get from game_extractor (slower)
                if not game_date_obj:
                    game_result = game_extractor.get_game_result(int(game_id), season)
                    if game_result and game_result.get('game_date'):
                        try:
                            game_date_obj = datetime.fromisoformat(game_result['game_date']).date()
                        except:
                            continue
                
                if game_date_obj and start_date <= game_date_obj <= end_date:
                    # Get team info from matchups
                    game_df = df[df['game_id'] == game_id]
                    if not game_df.empty:
                        first_row = game_df.iloc[0]
                        # Get both teams properly
                        home_team_id = first_row.get('home_team_id')
                        away_team_id = first_row.get('away_team_id')
                        
                        # Find home and away team codes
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
                        games_this_season += 1
            
            print(f"    [OK] Found {games_this_season} games in date range for season {season}")
            
        except Exception as e:
            print(f"[WARNING] Error processing season {season}: {e}")
            import traceback
            traceback.print_exc()
            continue
    
    print(f"[OK] Found {len(all_games)} total games in date range")
    print()
    
    # Load progress if exists
    progress_file = Path("data/rotowire_collection_progress.json")
    processed_dates = set()
    if progress_file.exists() and args.save_progress:
        try:
            with open(progress_file, 'r') as f:
                progress_data = json.load(f)
                processed_dates = set(progress_data.get('processed_dates', []))
                print(f"[RESUME] Found progress file - {len(processed_dates)} dates already processed")
        except:
            pass
    
    # Collect injuries for each date
    print("[SCRAPE] Collecting injury reports...")
    total_injuries = 0
    current_date = start_date
    total_days = (end_date - start_date).days + 1
    days_processed = 0
    
    while current_date <= end_date:
        days_processed += 1
        progress_pct = (days_processed / total_days) * 100
        
        # Skip if already processed
        if current_date.isoformat() in processed_dates:
            print(f"  [{progress_pct:.1f}%] Skipping {current_date} (already processed)")
            current_date += timedelta(days=1)
            continue
        
        print(f"  [{progress_pct:.1f}%] Processing {current_date}...", end=" ")
        
        try:
            injuries = scraper.get_injury_report(current_date)
            
            # Match injuries to games and players
            date_injuries_added = 0
            for injury in injuries:
                player_name = injury['player_name']
                team = injury['team']
                injury_status = injury['injury_status']
                
                # Find games for this date
                date_games = [g for g in all_games if g.get('game_date') == current_date.isoformat()]
                
                if not date_games:
                    continue
                
                # Try to get player ID (do this once per player)
                player_id = get_player_id_from_name(player_name, nba_service)
                
                if not player_id:
                    # Try fuzzy matching or skip
                    continue
                
                # Match to games where this team is playing
                for game in date_games:
                    # Check if player's team matches (team is usually abbreviation like "LAL", "GSW")
                    home_team = str(game.get('home_team', '')).upper()
                    away_team = str(game.get('away_team', '')).upper()
                    team_upper = team.upper()
                    
                    if team_upper in home_team or team_upper in away_team or \
                       home_team in team_upper or away_team in team_upper:
                        
                        if game.get('game_id'):
                            injury_db.add_injury(
                                game_id=int(game['game_id']),
                                player_id=player_id,
                                injury_status=injury_status,
                                injury_description=injury.get('injury_description', '')
                            )
                            total_injuries += 1
                            date_injuries_added += 1
                            break  # Only add once per player per date
            
            print(f"Found {len(injuries)} injuries, added {date_injuries_added} to database")
            
            # Mark date as processed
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
        time.sleep(2)  # Rate limiting
    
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
    print(f"[SAVED] Database saved to {injury_db.db_path}")
    print(f"[PROGRESS] Processed {len(processed_dates)}/{total_days} dates")
    print("=" * 70)
    
    # Cleanup
    scraper.close()


if __name__ == "__main__":
    main()

