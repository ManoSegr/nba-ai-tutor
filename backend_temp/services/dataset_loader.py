"""
Dataset Loader for FYP_Final NBA Data
--------------------------------------
Loads and aggregates data from the FYP_Final datasets directory.
Converts events/matchups into player game logs for ML training.
"""

from typing import List, Dict, Optional
from pathlib import Path
from datetime import datetime, date
import pandas as pd
import numpy as np
from collections import defaultdict


class FYPDatasetLoader:
    """
    Loads NBA data from FYP_Final datasets directory
    """
    
    def __init__(self, datasets_dir: str = r"C:\Users\Manos\FYP_Final\nba_data\datasets"):
        self.datasets_dir = Path(datasets_dir)
        # OPTIMIZATION: Cache loaded CSV files to avoid repeated reads
        self._csv_cache = {}  # filename -> DataFrame
        self._game_logs_cache = {}  # (player_id, season, include_playoffs) -> List[Dict]
    
    def get_player_game_log_from_matchups(
        self,
        player_id: int,
        season: str = "2024",
        include_playoffs: bool = False
    ) -> List[Dict]:
        """Get player game log from matchups - with progress logging"""
        # Removed logging here - too verbose during pre-loading
        """
        Get player game log by aggregating matchup data
        
        Args:
            player_id: NBA player ID
            season: Season year (e.g., "2024")
            include_playoffs: Include playoff games
            
        Returns:
            List of game dicts (our format)
        """
        cache_key = (player_id, season, include_playoffs)
        if cache_key in self._game_logs_cache:
            return self._game_logs_cache[cache_key]
        
        # Load matchups file
        matchup_files = []
        matchup_file = self.datasets_dir / f"matchups_{season}.csv"
        if matchup_file.exists():
            matchup_files.append(matchup_file)
        
        if include_playoffs:
            po_file = self.datasets_dir / f"matchups_po_{season}.csv"
            if po_file.exists():
                matchup_files.append(po_file)
        
        if not matchup_files:
            return []
        
        # Aggregate matchups into games
        games_dict = defaultdict(lambda: {
            'player_id': player_id,
            'game_id': None,
            'game_date': None,
            'points': 0,
            'rebounds': 0,
            'assists': 0,
            'minutes': 0,
            'fg_made': 0,
            'fg_attempted': 0,
            'fg3_made': 0,
            'fg3_attempted': 0,
            'ft_made': 0,
            'ft_attempted': 0,
            'turnovers': 0,
            'steals': 0,
            'blocks': 0,
            'team': None,
            'opponent': None,
            'is_home': False
        })
        
        files_processed = 0
        for matchup_file in matchup_files:
            try:
                files_processed += 1
                # OPTIMIZATION: Check cache first
                if matchup_file.name in self._csv_cache:
                    df = self._csv_cache[matchup_file.name]
                    if files_processed % 5 == 0:
                        print(f"      [DATASET] Using cached {matchup_file.name}...")
                        import sys
                        sys.stdout.flush()
                else:
                    print(f"      [DATASET] Loading {matchup_file.name}...")
                    import sys
                    sys.stdout.flush()
                    df = pd.read_csv(matchup_file, low_memory=False)
                    self._csv_cache[matchup_file.name] = df  # Cache it
                    print(f"      [DATASET] Loaded {len(df):,} rows from {matchup_file.name}")
                    sys.stdout.flush()
                
                # Filter for this player
                player_df = df[df['person_id'] == player_id].copy()
                
                if player_df.empty:
                    # Player not in this file - skip silently (this is normal)
                    continue
                
                # Found player data - log it
                print(f"      [DATASET] Found {len(player_df)} rows for player {player_id} in {matchup_file.name}")
                import sys
                sys.stdout.flush()
                
                # Group by game_id and aggregate
                unique_games = player_df['game_id'].unique()
                print(f"      [DATASET] Processing {len(unique_games)} unique games from {len(player_df)} rows...")
                import sys
                sys.stdout.flush()
                
                games_processed = 0
                for game_id, game_df in player_df.groupby('game_id'):
                    games_processed += 1
                    if games_processed % 20 == 0:
                        print(f"      [DATASET] Processed {games_processed}/{len(unique_games)} games...")
                        sys.stdout.flush()
                    
                    game_key = int(game_id)
                    
                    # Get game info (from first row)
                    first_row = game_df.iloc[0]
                    games_dict[game_key]['game_id'] = int(game_id)
                    games_dict[game_key]['team'] = first_row.get('team_tricode', '')
                    games_dict[game_key]['is_home'] = first_row.get('team_id') == first_row.get('home_team_id')
                    
                    # Get opponent (from matchup - check opponent team)
                    # The opponent is the team that the player is matched up against
                    if 'matchups_person_id' in game_df.columns and not game_df.empty:
                        # Get opponent team from home/away team IDs
                        first_row = game_df.iloc[0]
                        home_team_id = first_row.get('home_team_id')
                        away_team_id = first_row.get('away_team_id')
                        team_id = first_row.get('team_id')
                        
                        # Determine opponent
                        if team_id == home_team_id:
                            # Player is on home team, opponent is away
                            opponent_team = first_row.get('away_team_id')
                            # Try to get opponent team name
                            opponent_rows = df[(df['game_id'] == game_id) & (df['team_id'] == opponent_team)]
                            if not opponent_rows.empty:
                                games_dict[game_key]['opponent'] = opponent_rows.iloc[0].get('team_tricode', '')
                        elif team_id == away_team_id:
                            # Player is on away team, opponent is home
                            opponent_team = first_row.get('home_team_id')
                            opponent_rows = df[(df['game_id'] == game_id) & (df['team_id'] == opponent_team)]
                            if not opponent_rows.empty:
                                games_dict[game_key]['opponent'] = opponent_rows.iloc[0].get('team_tricode', '')
                    
                    # Aggregate stats
                    games_dict[game_key]['points'] += game_df['player_points'].sum() if 'player_points' in game_df.columns else 0
                    games_dict[game_key]['assists'] += game_df['matchup_assists'].sum() if 'matchup_assists' in game_df.columns else 0
                    
                    # Minutes (from matchup_minutes_sort - convert to float)
                    if 'matchup_minutes_sort' in game_df.columns:
                        total_seconds = game_df['matchup_minutes_sort'].sum()
                        games_dict[game_key]['minutes'] = total_seconds / 60.0
                    
                    # Field goals
                    if 'matchup_field_goals_made' in game_df.columns:
                        games_dict[game_key]['fg_made'] += game_df['matchup_field_goals_made'].sum()
                    if 'matchup_field_goals_attempted' in game_df.columns:
                        games_dict[game_key]['fg_attempted'] += game_df['matchup_field_goals_attempted'].sum()
                    
                    # 3-pointers
                    if 'matchup_three_pointers_made' in game_df.columns:
                        games_dict[game_key]['fg3_made'] += game_df['matchup_three_pointers_made'].sum()
                    if 'matchup_three_pointers_attempted' in game_df.columns:
                        games_dict[game_key]['fg3_attempted'] += game_df['matchup_three_pointers_attempted'].sum()
                    
                    # Free throws
                    if 'matchup_free_throws_made' in game_df.columns:
                        games_dict[game_key]['ft_made'] += game_df['matchup_free_throws_made'].sum()
                    if 'matchup_free_throws_attempted' in game_df.columns:
                        games_dict[game_key]['ft_attempted'] += game_df['matchup_free_throws_attempted'].sum()
                    
                    # Turnovers
                    if 'matchup_turnovers' in game_df.columns:
                        games_dict[game_key]['turnovers'] += game_df['matchup_turnovers'].sum()
                    
                    # Blocks
                    if 'matchup_blocks' in game_df.columns:
                        games_dict[game_key]['blocks'] += game_df['matchup_blocks'].sum()
                
            except Exception as e:
                print(f"[DATASET] Error loading {matchup_file.name}: {e}")
                continue
        
        # Convert to list and get rebounds/steals from events (EXACT data only!)
        games = []
        total_games = len(games_dict)
        games_processed = 0
        
        print(f"      [DATASET] Getting rebounds/steals for {total_games} games...")
        import sys
        sys.stdout.flush()
        
        # Pre-load events file once (cache it)
        events_file = self.datasets_dir / f"cdnnba_{season}.csv"
        if not events_file.exists():
            events_file = self.datasets_dir / f"cdnnba_po_{season}.csv"
        
        events_df = None
        if events_file.exists():
            if events_file.name in self._csv_cache:
                events_df = self._csv_cache[events_file.name]
                print(f"      [DATASET] Using cached {events_file.name}")
                sys.stdout.flush()
            else:
                print(f"      [DATASET] Loading {events_file.name} for rebounds/steals...")
                sys.stdout.flush()
                events_df = pd.read_csv(events_file, low_memory=False)
                self._csv_cache[events_file.name] = events_df
                print(f"      [DATASET] Loaded {len(events_df):,} events")
                sys.stdout.flush()
        
        for game_key, game_dict in games_dict.items():
            games_processed += 1
            if games_processed % 10 == 0:
                print(f"      [DATASET] Processing rebounds/steals: {games_processed}/{total_games} games...")
                sys.stdout.flush()
            
            # Get rebounds and steals from events (cdnnba) - NO approximations!
            game_id = game_dict.get('game_id')
            if game_id and events_df is not None:
                rebounds = self._get_player_rebounds_from_events_cached(game_id, season, player_id, events_df)
                steals = self._get_player_steals_from_events_cached(game_id, season, player_id, events_df)
                
                if rebounds is not None:
                    game_dict['rebounds'] = rebounds
                else:
                    # If we can't find rebounds, skip this game (no approximation!)
                    continue
                
                if steals is not None:
                    game_dict['steals'] = steals
                else:
                    # If we can't find steals, skip this game (no approximation!)
                    continue
            elif game_id:
                # Try old method if events_df not available
                rebounds = self._get_player_rebounds_from_events(game_id, season, player_id)
                steals = self._get_player_steals_from_events(game_id, season, player_id)
                
                if rebounds is not None and steals is not None:
                    game_dict['rebounds'] = rebounds
                    game_dict['steals'] = steals
                else:
                    continue
            
            # Format date (if available)
            if game_dict['game_id']:
                # Try to get date from game_id or other sources
                game_dict['game_date'] = self._get_game_date_from_id(game_dict['game_id'], season)
            
            games.append(game_dict)
        
        # Sort by game_id (most recent first)
        games.sort(key=lambda x: x['game_id'] or 0, reverse=True)
        
        # Cache result
        self._game_logs_cache[cache_key] = games
        
        return games
    
    def get_player_game_log_from_events(
        self,
        player_id: int,
        season: str = "2024",
        include_playoffs: bool = False
    ) -> List[Dict]:
        """
        Get player game log by aggregating play-by-play events
        
        More accurate but slower - aggregates all events for a player
        """
        # Load events files
        event_files = []
        event_file = self.datasets_dir / f"cdnnba_{season}.csv"
        if event_file.exists():
            event_files.append(event_file)
        
        if include_playoffs:
            po_file = self.datasets_dir / f"cdnnba_po_{season}.csv"
            if po_file.exists():
                event_files.append(po_file)
        
        if not event_files:
            return []
        
        games_dict = defaultdict(lambda: {
            'player_id': player_id,
            'game_id': None,
            'game_date': None,
            'points': 0,
            'rebounds': 0,
            'assists': 0,
            'minutes': 0,
            'fg_made': 0,
            'fg_attempted': 0,
            'fg3_made': 0,
            'fg3_attempted': 0,
            'ft_made': 0,
            'ft_attempted': 0,
            'turnovers': 0,
            'steals': 0,
            'blocks': 0,
            'team': None,
            'opponent': None,
            'is_home': False
        })
        
        for event_file in event_files:
            try:
                print(f"[DATASET] Loading events from {event_file.name}...")
                df = pd.read_csv(event_file)
                
                # Filter for this player
                player_df = df[df['personId'] == player_id].copy()
                
                if player_df.empty:
                    continue
                
                # Group by gameId and aggregate
                for game_id, game_df in player_df.groupby('gameId'):
                    game_key = int(game_id)
                    games_dict[game_key]['game_id'] = int(game_id)
                    
                    # Aggregate stats from events
                    # Points
                    if 'pointsTotal' in game_df.columns:
                        games_dict[game_key]['points'] = game_df['pointsTotal'].max()  # Total points
                    
                    # Assists
                    if 'assistTotal' in game_df.columns:
                        games_dict[game_key]['assists'] = game_df['assistTotal'].max()
                    
                    # Field goals (from isFieldGoal)
                    if 'isFieldGoal' in game_df.columns:
                        games_dict[game_key]['fg_made'] = game_df['isFieldGoal'].sum()
                    
                    # Get team from events
                    if 'teamTricode' in game_df.columns:
                        teams = game_df['teamTricode'].dropna().unique()
                        if len(teams) > 0:
                            games_dict[game_key]['team'] = teams[0]
                
            except Exception as e:
                print(f"[DATASET] Error loading {event_file.name}: {e}")
                continue
        
        games = list(games_dict.values())
        games.sort(key=lambda x: x['game_id'] or 0, reverse=True)
        
        return games
    
    def _get_player_rebounds_from_events_cached(self, game_id: int, season: str, player_id: int, events_df: pd.DataFrame) -> Optional[int]:
        """Get EXACT player rebounds from cached events DataFrame - FAST!"""
        try:
            game_df = events_df[events_df['gameId'] == game_id]
            
            if game_df.empty:
                return None
            
            # Filter for this player
            player_events = game_df[game_df['personId'] == player_id]
            
            if player_events.empty:
                return None
            
            # Get rebounds from reboundTotal (cumulative, so max is total)
            if 'reboundTotal' in player_events.columns:
                rebound_values = player_events['reboundTotal'].dropna()
                if not rebound_values.empty:
                    max_rebounds = rebound_values.max()
                    if pd.notna(max_rebounds):
                        return int(max_rebounds)
            
            return None  # Can't find rebounds - return None
        except Exception as e:
            return None  # Error - return None
    
    def _get_player_rebounds_from_events(self, game_id: int, season: str, player_id: int) -> Optional[int]:
        """Get EXACT player rebounds from cdnnba events - NO approximations! (SLOW - loads file each time)"""
        cdnnba_file = self.datasets_dir / f"cdnnba_{season}.csv"
        if not cdnnba_file.exists():
            cdnnba_file = self.datasets_dir / f"cdnnba_po_{season}.csv"
        
        if not cdnnba_file.exists():
            return None  # Can't find file - return None
        
        try:
            # Check cache first
            if cdnnba_file.name in self._csv_cache:
                df = self._csv_cache[cdnnba_file.name]
            else:
                df = pd.read_csv(cdnnba_file, low_memory=False)
                self._csv_cache[cdnnba_file.name] = df
            
            game_df = df[df['gameId'] == game_id]
            
            if game_df.empty:
                return None
            
            # Filter for this player
            player_events = game_df[game_df['personId'] == player_id]
            
            if player_events.empty:
                return None
            
            # Get rebounds from reboundTotal (cumulative, so max is total)
            if 'reboundTotal' in player_events.columns:
                rebound_values = player_events['reboundTotal'].dropna()
                if not rebound_values.empty:
                    max_rebounds = rebound_values.max()
                    if pd.notna(max_rebounds):
                        return int(max_rebounds)
            
            return None  # Can't find rebounds - return None
        except Exception as e:
            return None  # Error - return None
    
    def _get_player_steals_from_events_cached(self, game_id: int, season: str, player_id: int, events_df: pd.DataFrame) -> Optional[int]:
        """Get EXACT player steals from cached events DataFrame - FAST!"""
        try:
            game_df = events_df[events_df['gameId'] == game_id]
            
            if game_df.empty:
                return None
            
            # Filter for this player
            player_events = game_df[game_df['personId'] == player_id]
            
            if player_events.empty:
                return None
            
            # Count steals (stealPersonId == player_id)
            if 'stealPersonId' in game_df.columns:
                steals = game_df[game_df['stealPersonId'] == player_id]
                if not steals.empty:
                    return len(steals)
            
            return None  # Can't find steals - return None
        except Exception as e:
            return None  # Error - return None
    
    def _get_player_steals_from_events(self, game_id: int, season: str, player_id: int) -> Optional[int]:
        """Get EXACT player steals from cdnnba events - NO approximations! (SLOW - loads file each time)"""
        cdnnba_file = self.datasets_dir / f"cdnnba_{season}.csv"
        if not cdnnba_file.exists():
            cdnnba_file = self.datasets_dir / f"cdnnba_po_{season}.csv"
        
        if not cdnnba_file.exists():
            return None  # Can't find file - return None
        
        try:
            # Check cache first
            if cdnnba_file.name in self._csv_cache:
                df = self._csv_cache[cdnnba_file.name]
            else:
                df = pd.read_csv(cdnnba_file, low_memory=False)
                self._csv_cache[cdnnba_file.name] = df
            
            game_df = df[df['gameId'] == game_id]
            
            if game_df.empty:
                return None
            
            # Filter for this player
            player_events = game_df[game_df['personId'] == player_id]
            
            if player_events.empty:
                return None
            
            # Count steals (stealPersonId == player_id)
            if 'stealPersonId' in game_df.columns:
                steals = game_df[game_df['stealPersonId'] == player_id]
                if not steals.empty:
                    return len(steals)
            
            return None  # Can't find steals - return None
        except Exception as e:
            return None  # Error - return None
    
    def _get_game_date_from_id(self, game_id: int, season: str) -> Optional[str]:
        """Try to extract game date from game ID"""
        # Game ID format: 22400001 = 2 (season) + 240 (game number)
        # This is approximate - may need to look up from other sources
        try:
            # Season starts around October
            year = int(season)
            # Approximate date calculation (not perfect)
            return f"{year}-10-01"  # Default to season start
        except:
            return None
    
    def get_all_seasons(self) -> List[str]:
        """Get list of available seasons from all data types"""
        seasons = set()
        
        # Check matchups files (2017-2024)
        for file in self.datasets_dir.glob("matchups_*.csv"):
            if file.stem.startswith("matchups_po_"):
                season = file.stem.replace("matchups_po_", "")
            else:
                season = file.stem.replace("matchups_", "")
            seasons.add(season)
        
        # Check play-by-play files (2010-2024) - cdnnba, datanba, etc.
        for pattern in ["cdnnba_*.csv", "datanba_*.csv", "nbastats_*.csv"]:
            for file in self.datasets_dir.glob(pattern):
                # Extract season from filename (e.g., cdnnba_2010.csv -> 2010)
                parts = file.stem.split("_")
                if len(parts) >= 2:
                    season = parts[-1]
                    # Remove 'po' suffix if present (e.g., cdnnba_po_2010 -> 2010)
                    if season.startswith("po"):
                        season = season[2:]
                    if season.isdigit() and len(season) == 4:
                        seasons.add(season)
        
        return sorted(list(seasons))
    
    def get_player_ids_from_matchups(self, season: str = "2024") -> List[int]:
        """Get all player IDs from matchups dataset, or from play-by-play files if matchups don't exist"""
        player_ids = set()
        
        # Try matchups first (2017-2024)
        matchup_file = self.datasets_dir / f"matchups_{season}.csv"
        if matchup_file.exists():
            try:
                # OPTIMIZATION: Check cache first
                if matchup_file.name in self._csv_cache:
                    df = self._csv_cache[matchup_file.name]
                else:
                    df = pd.read_csv(matchup_file, low_memory=False)
                    self._csv_cache[matchup_file.name] = df  # Cache it
                if 'person_id' in df.columns:
                    player_ids.update([int(pid) for pid in df['person_id'].unique() if pd.notna(pid)])
            except Exception as e:
                print(f"[DATASET] Error getting player IDs from matchups: {e}")
        
        # If no matchups, try play-by-play files (2010-2016)
        if not player_ids:
            # Try cdnnba files
            cdnnba_file = self.datasets_dir / f"cdnnba_{season}.csv"
            if not cdnnba_file.exists():
                cdnnba_file = self.datasets_dir / f"cdnnba_po_{season}.csv"
            
            if cdnnba_file.exists():
                try:
                    if cdnnba_file.name in self._csv_cache:
                        df = self._csv_cache[cdnnba_file.name]
                    else:
                        df = pd.read_csv(cdnnba_file, low_memory=False)
                        self._csv_cache[cdnnba_file.name] = df
                    
                    # Try different column names for player ID
                    for col in ['personId', 'person_id', 'playerId', 'player_id']:
                        if col in df.columns:
                            player_ids.update([int(pid) for pid in df[col].unique() if pd.notna(pid)])
                            break
                except Exception as e:
                    print(f"[DATASET] Error getting player IDs from cdnnba: {e}")
            
            # Try datanba files
            if not player_ids:
                datanba_file = self.datasets_dir / f"datanba_{season}.csv"
                if not datanba_file.exists():
                    datanba_file = self.datasets_dir / f"datanba_po_{season}.csv"
                
                if datanba_file.exists():
                    try:
                        if datanba_file.name in self._csv_cache:
                            df = self._csv_cache[datanba_file.name]
                        else:
                            df = pd.read_csv(datanba_file, low_memory=False)
                            self._csv_cache[datanba_file.name] = df
                        
                        # Try different column names for player ID
                        for col in ['personId', 'person_id', 'playerId', 'player_id']:
                            if col in df.columns:
                                player_ids.update([int(pid) for pid in df[col].unique() if pd.notna(pid)])
                                break
                    except Exception as e:
                        print(f"[DATASET] Error getting player IDs from datanba: {e}")
        
        return sorted(list(player_ids))

