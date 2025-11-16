"""
NBA Data Service
Fetches live NBA data from multiple sources
"""

from typing import List, Dict, Optional
from datetime import datetime, timedelta
from nba_api.stats.endpoints import (
    playergamelog,
    commonplayerinfo,
    scoreboardv2,
    leaguedashteamstats,
    teamgamelog
)
from nba_api.stats.static import players, teams
import pandas as pd
import numpy as np
import time
import requests

class NBADataService:
    """
    Service for fetching NBA data
    Handles rate limiting and caching
    """
    
    def __init__(self):
        self.rate_limit_delay = 0.6  # NBA API rate limit
        self.last_request_time = 0
        self._cached_players = None
        self._cached_teams = None
        
        # Player data cache (5 minute TTL for player data, 1 hour for team stats)
        self.player_data_cache = {}
        self.cache_ttl = 300  # 5 minutes for player data
        self.team_stats_cache_ttl = 3600  # 1 hour for team stats
        
    def _rate_limit(self, delay: float = None):
        """Ensure we don't exceed rate limits"""
        if delay is None:
            delay = self.rate_limit_delay
        current_time = time.time()
        time_since_last = current_time - self.last_request_time
        if time_since_last < delay:
            time.sleep(delay - time_since_last)
        self.last_request_time = time.time()
    
    def _retry_api_call(self, func, max_retries: int = 3, delay: float = 1.0):
        """Retry API call with exponential backoff"""
        for attempt in range(max_retries):
            try:
                return func()
            except Exception as e:
                if attempt == max_retries - 1:
                    raise e
                wait_time = delay * (2 ** attempt)
                print(f"[RETRY] API call failed (attempt {attempt + 1}/{max_retries}), retrying in {wait_time:.1f}s...")
                time.sleep(wait_time)
        return None
    
    def get_all_players(self) -> List[Dict]:
        """Get all active NBA players"""
        if not self._cached_players:
            self._cached_players = players.get_active_players()
        return self._cached_players
    
    def get_all_teams(self) -> List[Dict]:
        """Get all NBA teams"""
        if not self._cached_teams:
            self._cached_teams = teams.get_teams()
        return self._cached_teams
    
    def find_player(self, name: str) -> Optional[Dict]:
        """Find player by name"""
        all_players = self.get_all_players()
        
        # Try exact match first
        for player in all_players:
            if player['full_name'].lower() == name.lower():
                return player
        
        # Try partial match
        for player in all_players:
            if name.lower() in player['full_name'].lower():
                return player
        
        return None
    
    def get_player_info(self, player_id: int) -> Dict:
        """Get detailed player information with caching"""
        # Check cache first
        cache_key = f"info_{player_id}"
        if cache_key in self.player_data_cache:
            cached_data, timestamp = self.player_data_cache[cache_key]
            if time.time() - timestamp < self.cache_ttl:
                print(f"[CACHE] Using cached info for player {player_id}")
                return cached_data
        
        self._rate_limit()
        
        try:
            print(f"[FETCH] Fetching fresh info for player {player_id}")
            # Use retry logic for API calls
            def fetch_player_info():
                player_info = commonplayerinfo.CommonPlayerInfo(player_id=player_id)
                return player_info.get_data_frames()[0]
            
            df = self._retry_api_call(fetch_player_info, max_retries=3, delay=1.0)
            if df is None or df.empty:
                result = {}
            else:
                row = df.iloc[0]
                # Calculate age from birthdate
                birthdate_str = row.get('BIRTHDATE', '')
                age = None
                if birthdate_str:
                    try:
                        # Parse birthdate (format: "YYYY-MM-DD" or "YYYY-MM-DDTHH:MM:SS")
                        birthdate = datetime.strptime(birthdate_str.split('T')[0], '%Y-%m-%d').date()
                        today = datetime.now().date()
                        age = today.year - birthdate.year - ((today.month, today.day) < (birthdate.month, birthdate.day))
                    except:
                        pass
                
                result = {
                    'player_id': player_id,
                    'name': row['DISPLAY_FIRST_LAST'],
                    'full_name': row['DISPLAY_FIRST_LAST'],
                    'team': row['TEAM_NAME'],
                    'team_id': row['TEAM_ID'],
                    'position': row['POSITION'],
                    'height': row['HEIGHT'],
                    'weight': row['WEIGHT'],
                    'jersey': row['JERSEY'],
                    'age': age,  # Player age
                    'birthdate': birthdate_str if birthdate_str else None
                }
            
            # Cache the result
            self.player_data_cache[cache_key] = (result, time.time())
            return result
        except Exception as e:
            print(f"Error fetching player info for {player_id}: {e}")
            return {}
    
    def get_player_game_log(
        self,
        player_id: int,
        season: str = "2024-25",
        last_n_games: int = 10
    ) -> List[Dict]:
        """Get recent game log for a player with caching"""
        # Check cache first
        cache_key = f"gamelog_{player_id}_{last_n_games}"
        if cache_key in self.player_data_cache:
            cached_data, timestamp = self.player_data_cache[cache_key]
            if time.time() - timestamp < self.cache_ttl:
                print(f"📦 Using cached game log for player {player_id}")
                return cached_data
        
        self._rate_limit()
        
        try:
            print(f"[FETCH] Fetching fresh game log for player {player_id}")
            # Use retry logic for API calls
            def fetch_game_log():
                gamelog = playergamelog.PlayerGameLog(
                    player_id=player_id,
                    season=season
                )
                return gamelog.get_data_frames()[0]
            
            df = self._retry_api_call(fetch_game_log, max_retries=3, delay=1.0)
            if df is None or df.empty:
                result = []
            else:
                # Get last N games
                recent_games = df.head(last_n_games)
                
                result = []
                for _, row in recent_games.iterrows():
                    matchup_str = str(row['MATCHUP'])
                    # Extract opponent team from matchup (format: "LAL vs. GSW" or "LAL @ GSW")
                    opponent_team = None
                    if ' vs. ' in matchup_str or ' @ ' in matchup_str:
                        parts = matchup_str.split(' vs. ') if ' vs. ' in matchup_str else matchup_str.split(' @ ')
                        if len(parts) == 2:
                            # Player's team is first, opponent is second
                            opponent_team = parts[1].strip()
                    
                    result.append({
                        'game_id': row['Game_ID'],
                        'date': row['GAME_DATE'],
                        'matchup': matchup_str,
                        'opponent_team': opponent_team,  # Extracted opponent team name
                        'result': row['WL'],
                        'minutes': row['MIN'],
                        'points': row['PTS'],
                        'rebounds': row['REB'],
                        'assists': row['AST'],
                        'steals': row['STL'],
                        'blocks': row['BLK'],
                        'turnovers': row['TOV'],
                        'fg_attempted': row.get('FGA', 0),  # Add for usage rate
                        'ft_attempted': row.get('FTA', 0),  # Add for usage rate
                        'fg_pct': row['FG_PCT'],
                        'fg3_pct': row['FG3_PCT'],
                        'ft_pct': row['FT_PCT'],
                    })
            
            # Cache the result
            self.player_data_cache[cache_key] = (result, time.time())
            return result
        except Exception as e:
            print(f"Error fetching game log for player {player_id}: {e}")
            return []
    
    def calculate_advanced_player_stats(self, game_log: List[Dict], player_id: int) -> Dict:
        """
        Calculate advanced stats including usage rate, TS%, etc.
        Returns comprehensive stats for projection engine
        """
        if not game_log:
            return {}
        
        # Basic stats
        stats = self.calculate_player_averages(game_log)
        
        # Calculate advanced metrics (handle missing fields gracefully)
        total_fga = sum(float(g.get('fg_attempted', 0) or 0) for g in game_log)
        total_fta = sum(float(g.get('ft_attempted', 0) or 0) for g in game_log)
        total_fg = sum(float(g.get('fg_made', 0) or 0) for g in game_log)
        total_fg3 = sum(float(g.get('fg3_made', 0) or 0) for g in game_log)
        total_tov = sum(float(g.get('turnovers', 0) or 0) for g in game_log)
        total_minutes = sum(float(g.get('minutes', 0) or 0) for g in game_log)
        
        # True Shooting % = Points / (2 × (FGA + 0.44 × FTA))
        if total_fga + (0.44 * total_fta) > 0:
            ts_pct = stats['ppg'] / (2 * ((total_fga / len(game_log)) + 0.44 * (total_fta / len(game_log)))) * 100
        else:
            ts_pct = 55.0  # Default
        
        # Effective FG% = (FG + 0.5 × 3P) / FGA
        if total_fga > 0:
            efg_pct = ((total_fg + 0.5 * total_fg3) / total_fga) * 100
        else:
            efg_pct = 50.0
        
        # Usage Rate calculation
        # Full formula: USG% = 100 × ((FGA + 0.44 × FTA + TOV) × (Tm MP / 5)) / (MP × (Tm FGA + 0.44 × Tm FTA + Tm TOV))
        # Since we don't have team data per game, we use weighted recent form with improved approximation
        
        if total_minutes > 0:
            # Calculate weighted usage rate from recent games (more accurate)
            if len(game_log) >= 3:
                # Use weighted average for more recent games
                n = min(len(game_log), 10)
                decay = 0.85
                weights = np.array([decay ** (n - 1 - i) for i in range(n)])
                weights = weights / weights.sum()
                
                # Calculate weighted averages (handle missing fields)
                weighted_fga = np.average([float(g.get('fg_attempted', 0) or 0) for g in game_log[:n] if g], weights=weights) if game_log[:n] else 0
                weighted_fta = np.average([float(g.get('ft_attempted', 0) or 0) for g in game_log[:n] if g], weights=weights) if game_log[:n] else 0
                weighted_tov = np.average([float(g.get('turnovers', 0) or 0) for g in game_log[:n] if g], weights=weights) if game_log[:n] else 0
                weighted_min = np.average([float(g.get('minutes', 0) or 0) for g in game_log[:n] if g], weights=weights) if game_log[:n] else 0
                
                # Improved approximation using league average team pace
                # League average: ~100 possessions per game, ~240 total team minutes (5 players × 48 min)
                # Average team FGA per game: ~88, FTA: ~24, TOV: ~14
                league_avg_team_fga = 88.0
                league_avg_team_fta = 24.0
                league_avg_team_tov = 14.0
                league_avg_team_min = 240.0  # 5 players × 48 minutes
                
                # Player possessions per game
                player_possessions = weighted_fga + (0.44 * weighted_fta) + weighted_tov
                # Team possessions per game (estimated)
                team_possessions = league_avg_team_fga + (0.44 * league_avg_team_fta) + league_avg_team_tov
                
                # Usage rate formula
                if weighted_min > 0:
                    usage_rate = 100 * ((player_possessions * (league_avg_team_min / 5)) / 
                                      (weighted_min * team_possessions))
                else:
                    usage_rate = 25.0
            else:
                # Fallback to simple approximation
                usage_approx = ((total_fga + 0.44 * total_fta + total_tov) / total_minutes) * 48 * 5
                usage_rate = usage_approx / 100.0  # Convert to percentage
                usage_rate = usage_rate * 100  # Scale appropriately
        else:
            usage_rate = 25.0  # Average
        
        # Add to stats
        stats['true_shooting_pct'] = round(ts_pct, 1)
        stats['effective_fg_pct'] = round(efg_pct, 1)
        stats['usage_rate'] = round(min(usage_rate, 40.0), 1)  # Cap at 40%
        stats['avg_minutes'] = round(total_minutes / len(game_log), 1) if len(game_log) > 0 else 30.0
        
        # Consistency (coefficient of variation)
        points_list = [g.get('points', 0) for g in game_log]
        if len(points_list) > 1:
            std = np.std(points_list)
            mean = np.mean(points_list)
            cv = std / mean if mean > 0 else 0
            stats['consistency_rating'] = 'High' if cv < 0.15 else 'Medium' if cv < 0.25 else 'Low'
        else:
            stats['consistency_rating'] = 'Unknown'
        
        return stats
    
    def calculate_player_averages(self, game_log: List[Dict], use_weighted: bool = True) -> Dict:
        """
        Calculate averages from game log
        
        Args:
            game_log: List of game dictionaries
            use_weighted: If True, use exponential weighted average (recent games weighted more)
        
        Returns:
            Dictionary of average stats
        """
        if not game_log:
            return {}
        
        df = pd.DataFrame(game_log)
        
        if use_weighted and len(game_log) >= 3:
            # Use exponential weighted average (recent games weighted more)
            # Weight formula: w_i = decay^(n-i) where i is game index (0 = most recent)
            # Recent games get exponentially higher weights
            n = len(game_log)
            decay = 0.85  # 0.85 means each game back is worth 85% of the previous
            
            # Calculate weights (most recent game = highest weight)
            weights = np.array([decay ** (n - 1 - i) for i in range(n)])
            weights = weights / weights.sum()  # Normalize so weights sum to 1
            
            # Calculate weighted averages
            # Calculate percentages from made/attempted if not present
            fg_pct = None
            if 'fg_pct' in df.columns:
                fg_pct = np.average(df['fg_pct'], weights=weights)
            elif 'fg_made' in df.columns and 'fg_attempted' in df.columns:
                total_made = np.average(df['fg_made'], weights=weights)
                total_attempted = np.average(df['fg_attempted'], weights=weights)
                fg_pct = total_made / total_attempted if total_attempted > 0 else 0.0
            
            fg3_pct = None
            if 'fg3_pct' in df.columns:
                fg3_pct = np.average(df['fg3_pct'], weights=weights)
            elif 'fg3_made' in df.columns and 'fg3_attempted' in df.columns:
                total_made = np.average(df['fg3_made'], weights=weights)
                total_attempted = np.average(df['fg3_attempted'], weights=weights)
                fg3_pct = total_made / total_attempted if total_attempted > 0 else 0.0
            
            ft_pct = None
            if 'ft_pct' in df.columns:
                ft_pct = np.average(df['ft_pct'], weights=weights)
            elif 'ft_made' in df.columns and 'ft_attempted' in df.columns:
                total_made = np.average(df['ft_made'], weights=weights)
                total_attempted = np.average(df['ft_attempted'], weights=weights)
                ft_pct = total_made / total_attempted if total_attempted > 0 else 0.0
            
            result = {
                'ppg': np.average(df['points'], weights=weights),
                'rpg': np.average(df['rebounds'], weights=weights),
                'apg': np.average(df['assists'], weights=weights),
                'spg': np.average(df['steals'], weights=weights),
                'bpg': np.average(df['blocks'], weights=weights),
                'tpg': np.average(df['turnovers'], weights=weights),
                'mpg': np.average(df['minutes'], weights=weights),
            }
            
            if fg_pct is not None:
                result['fg_pct'] = fg_pct
            if fg3_pct is not None:
                result['fg3_pct'] = fg3_pct
            if ft_pct is not None:
                result['ft_pct'] = ft_pct
            
            return result
        else:
            # Fallback to simple average
            # Calculate percentages from made/attempted if not present
            fg_pct = None
            if 'fg_pct' in df.columns:
                fg_pct = df['fg_pct'].mean()
            elif 'fg_made' in df.columns and 'fg_attempted' in df.columns:
                total_made = df['fg_made'].sum()
                total_attempted = df['fg_attempted'].sum()
                fg_pct = total_made / total_attempted if total_attempted > 0 else 0.0
            
            fg3_pct = None
            if 'fg3_pct' in df.columns:
                fg3_pct = df['fg3_pct'].mean()
            elif 'fg3_made' in df.columns and 'fg3_attempted' in df.columns:
                total_made = df['fg3_made'].sum()
                total_attempted = df['fg3_attempted'].sum()
                fg3_pct = total_made / total_attempted if total_attempted > 0 else 0.0
            
            ft_pct = None
            if 'ft_pct' in df.columns:
                ft_pct = df['ft_pct'].mean()
            elif 'ft_made' in df.columns and 'ft_attempted' in df.columns:
                total_made = df['ft_made'].sum()
                total_attempted = df['ft_attempted'].sum()
                ft_pct = total_made / total_attempted if total_attempted > 0 else 0.0
            
            result = {
                'ppg': df['points'].mean(),
                'rpg': df['rebounds'].mean(),
                'apg': df['assists'].mean(),
                'spg': df['steals'].mean(),
                'bpg': df['blocks'].mean(),
                'tpg': df['turnovers'].mean(),
                'mpg': df['minutes'].mean(),
            }
            
            if fg_pct is not None:
                result['fg_pct'] = fg_pct
            if fg3_pct is not None:
                result['fg3_pct'] = fg3_pct
            if ft_pct is not None:
                result['ft_pct'] = ft_pct
            
            return result
    
    def calculate_weighted_recent_form(self, game_log: List[Dict], stat_key: str, last_n_games: int = 10) -> float:
        """
        Calculate weighted recent form for a specific stat
        
        Args:
            game_log: List of game dictionaries (most recent first)
            stat_key: Stat to calculate ('points', 'rebounds', 'assists', etc.)
            last_n_games: Number of recent games to consider
        
        Returns:
            Weighted average of the stat
        """
        if not game_log:
            return 0.0
        
        # Get last N games
        recent_games = game_log[:last_n_games]
        if not recent_games:
            return 0.0
        
        # Extract stat values
        stat_values = [float(g.get(stat_key, 0) or 0) for g in recent_games]
        
        if not stat_values:
            return 0.0
        
        # Calculate exponential weights (most recent = highest weight)
        n = len(stat_values)
        decay = 0.85  # Each game back is worth 85% of the previous
        weights = np.array([decay ** (n - 1 - i) for i in range(n)])
        weights = weights / weights.sum()  # Normalize
        
        # Calculate weighted average
        weighted_avg = np.average(stat_values, weights=weights)
        
        return float(weighted_avg)
    
    def get_games_for_date(self, game_date: datetime = None) -> List[Dict]:
        """Get NBA games for a specific date (defaults to today)"""
        self._rate_limit()
        
        if game_date is None:
            game_date = datetime.now()
        
        # Try today first
        date_str = game_date.strftime('%m/%d/%Y')
        games = self._fetch_games_for_date(date_str)
        
        # If no games today, try yesterday and tomorrow (fallback)
        if not games:
            print(f"No games found for {date_str}, trying adjacent dates...")
            yesterday = (game_date - timedelta(days=1)).strftime('%m/%d/%Y')
            tomorrow = (game_date + timedelta(days=1)).strftime('%m/%d/%Y')
            
            games = self._fetch_games_for_date(yesterday) or self._fetch_games_for_date(tomorrow)
        
        return games or []
    
    def _fetch_games_for_date(self, date_str: str) -> List[Dict]:
        """Internal method to fetch games for a specific date string"""
        try:
            # Workaround for WinProbability bug in scoreboardv2
            # Get raw JSON response and parse manually (bypasses library bug)
            base_url = "https://stats.nba.com/stats/scoreboardV2"
            params = {
                'GameDate': date_str,
                'LeagueID': '00',
                'DayOffset': '0'
            }
            
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                'Referer': 'https://www.nba.com/',
                'Accept': 'application/json'
            }
            
            try:
                response = requests.get(base_url, params=params, headers=headers, timeout=15)
                response.raise_for_status()
                data = response.json()
                
                # Parse the response manually
                result_sets = data.get('resultSets', [])
                data_frames = []
                for result_set in result_sets:
                    if result_set.get('rowSet'):
                        df = pd.DataFrame(
                            result_set['rowSet'],
                            columns=result_set['headers']
                        )
                        data_frames.append(df)
            except requests.exceptions.RequestException as e:
                print(f"Error fetching games: {e}")
                return []
            except Exception as e:
                print(f"Error parsing games: {e}")
                return []
            
            if not data_frames:
                return []
            
            # Try to find the GameHeader dataframe which contains game info
            games_df = None
            for df in data_frames:
                if not df.empty:
                    # GameHeader typically has GAME_ID or GAME_DATE_EST
                    if 'GAME_ID' in df.columns or 'GAME_DATE_EST' in df.columns:
                        games_df = df
                        break
            
            if games_df is None or games_df.empty:
                return []
            
            games = []
            teams_dict = {team['id']: team['full_name'] for team in self.get_all_teams()}
            
            # Convert to dict to use .get() safely
            for _, row in games_df.iterrows():
                try:
                    row_dict = row.to_dict()
                    
                    # Get game ID - try multiple possible columns
                    game_id = str(row_dict.get('GAME_ID', row_dict.get('GAME_DATE_EST', '')))
                    if not game_id or game_id == 'nan':
                        # Skip if no valid game ID
                        continue
                    
                    # Get team IDs - use .get() to avoid KeyError
                    home_team_id = row_dict.get('HOME_TEAM_ID') or row_dict.get('HOME_TEAM_ID')
                    away_team_id = row_dict.get('VISITOR_TEAM_ID') or row_dict.get('AWAY_TEAM_ID') or row_dict.get('VISITOR_TEAM_ID')
                    
                    if not home_team_id or not away_team_id:
                        print(f"[WARNING] Missing team IDs for game {game_id}")
                        continue
                    
                    # Get team names from dict
                    home_team_name = teams_dict.get(int(home_team_id) if isinstance(home_team_id, (int, float)) else home_team_id, f"Team {home_team_id}")
                    away_team_name = teams_dict.get(int(away_team_id) if isinstance(away_team_id, (int, float)) else away_team_id, f"Team {away_team_id}")
                    
                    # Get game status/time
                    game_time = (row_dict.get('GAME_STATUS_TEXT') or 
                               row_dict.get('LIVE_PERIOD') or 
                               row_dict.get('GAME_STATUS_TEXT') or 
                               'TBD')
                    
                    game = {
                        'game_id': game_id,
                        'home_team_id': str(home_team_id),
                        'away_team_id': str(away_team_id),
                        'home_team_name': home_team_name,
                        'away_team_name': away_team_name,
                        'game_time': str(game_time) if game_time else 'TBD',
                        'game_date': str(row_dict.get('GAME_DATE_EST', date_str)),
                    }
                    
                    # Try to get scores if available - use .get() safely
                    home_score = row_dict.get('HOME_TEAM_SCORE')
                    away_score = row_dict.get('VISITOR_TEAM_SCORE') or row_dict.get('AWAY_TEAM_SCORE')
                    
                    if home_score is not None and not pd.isna(home_score):
                        try:
                            game['home_score'] = int(float(home_score))
                        except (ValueError, TypeError):
                            pass
                    
                    if away_score is not None and not pd.isna(away_score):
                        try:
                            game['away_score'] = int(float(away_score))
                        except (ValueError, TypeError):
                            pass
                    
                    games.append(game)
                    
                except Exception as e:
                    print(f"Error processing game row: {e}")
                    continue
            
            return games
            
        except Exception as e:
            print(f"❌ Error fetching games for date {date_str}: {e}")
            import traceback
            traceback.print_exc()
            return []
    
    def get_todays_games(self) -> List[Dict]:
        """Get today's NBA games (wrapper for get_games_for_date)"""
        return self.get_games_for_date()
    
    def get_game_injuries(self, game_id: str = None, team_ids: List[int] = None) -> Dict[str, Dict]:
        """
        Get injuries for a specific game or teams
        Returns dict mapping player_id -> injury_info
        """
        # This would integrate with injury service
        # For now, return empty (would be populated by injury API)
        return {}
    
    def search_games(self, query: str, days_back: int = 7) -> List[Dict]:
        """Search for games by team name or date"""
        results = []
        query_lower = query.lower()
        
        # Search in last N days
        for i in range(days_back):
            search_date = datetime.now() - timedelta(days=i)
            games = self.get_games_for_date(search_date)
            
            for game in games:
                # Match by team names
                if (query_lower in game.get('home_team_name', '').lower() or 
                    query_lower in game.get('away_team_name', '').lower() or
                    query_lower in game.get('game_id', '').lower()):
                    results.append(game)
        
        return results[:10]  # Limit to 10 results
    
    def get_team_pace(self, team_id: int, season: str = "2024-25") -> float:
        """
        Get team's pace (possessions per 48 minutes) from NBA API
        Cache for 24 hours
        """
        cache_key = f"pace_{team_id}_{season}"
        if cache_key in self.player_data_cache:
            cached_data, timestamp = self.player_data_cache[cache_key]
            if time.time() - timestamp < 86400:  # 24 hour cache
                return cached_data
        
        try:
            # Try to get from team stats first
            team_stats = self.get_team_stats(season=season)
            if team_id in team_stats:
                pace = team_stats[team_id].get('pace', 100.0)
                if pace and pace > 0:
                    self.player_data_cache[cache_key] = (float(pace), time.time())
                    print(f"[OK] Fetched pace for team {team_id}: {pace:.1f}")
                    return float(pace)
            
            # Fallback to API call directly
            self._rate_limit()
            team_stats_api = leaguedashteamstats.LeagueDashTeamStats(
                season=season,
                measure_type_detailed_defense='Base'
            )
            df = team_stats_api.get_data_frames()[0]
            
            team_row = df[df['TEAM_ID'] == team_id]
            if not team_row.empty and 'PACE' in team_row.columns:
                pace = float(team_row.iloc[0]['PACE'])
                self.player_data_cache[cache_key] = (pace, time.time())
                print(f"✅ Fetched pace for team {team_id}: {pace:.1f}")
                return pace
            
            # Final fallback to estimated values
            print(f"[WARNING] Using estimated pace for team {team_id}")
            team_paces = {
                1610612738: 102.5,  # Celtics
                1610612744: 99.8,   # Warriors
                1610612747: 98.5,   # Lakers
                1610612751: 103.2,  # Nets
                1610612754: 105.8,  # Pacers (fast)
                1610612749: 100.3,  # Bucks
                1610612763: 104.1,  # Grizzlies
                1610612743: 106.2,  # Nuggets
                1610612750: 102.8,  # Timberwolves
                1610612764: 99.5,   # Wizards
            }
            pace = team_paces.get(team_id, 100.0)
            self.player_data_cache[cache_key] = (pace, time.time())
            return pace
            
        except Exception as e:
            print(f"[WARNING] Error getting team pace: {e}, using fallback")
            # Fallback to estimated
            team_paces = {
                1610612738: 102.5, 1610612744: 99.8, 1610612747: 98.5,
                1610612751: 103.2, 1610612754: 105.8, 1610612749: 100.3,
                1610612763: 104.1, 1610612743: 106.2, 1610612750: 102.8,
                1610612764: 99.5
            }
            return team_paces.get(team_id, 100.0)
    
    def get_team_defensive_rating(self, team_id: int, season: str = "2024-25") -> float:
        """
        Get team's defensive rating (points allowed per 100 possessions) from NBA API
        Lower = better defense
        Cache for 24 hours
        """
        cache_key = f"def_rating_{team_id}_{season}"
        if cache_key in self.player_data_cache:
            cached_data, timestamp = self.player_data_cache[cache_key]
            if time.time() - timestamp < 86400:
                return cached_data
        
        try:
            # Try to get from team stats first
            team_stats = self.get_team_stats(season=season)
            if team_id in team_stats:
                def_rating = team_stats[team_id].get('def_rating')
                if def_rating and def_rating > 0:
                    self.player_data_cache[cache_key] = (float(def_rating), time.time())
                    print(f"[OK] Fetched defensive rating for team {team_id}: {def_rating:.1f}")
                    return float(def_rating)
            
            # Fallback to API call directly
            self._rate_limit()
            team_stats_api = leaguedashteamstats.LeagueDashTeamStats(
                season=season,
                measure_type_detailed_defense='Base'
            )
            df = team_stats_api.get_data_frames()[0]
            
            team_row = df[df['TEAM_ID'] == team_id]
            if not team_row.empty and 'DEF_RATING' in team_row.columns:
                def_rating = float(team_row.iloc[0]['DEF_RATING'])
                self.player_data_cache[cache_key] = (def_rating, time.time())
                print(f"✅ Fetched defensive rating for team {team_id}: {def_rating:.1f}")
                return def_rating
            
            # Final fallback to estimated values
            print(f"[WARNING] Using estimated defensive rating for team {team_id}")
            def_ratings = {
                1610612738: 108.5,  # Celtics (good)
                1610612744: 112.3,  # Warriors (average)
                1610612747: 113.8,  # Lakers (below avg)
                1610612751: 115.2,  # Nets (weak)
                1610612754: 114.1,  # Pacers (weak)
                1610612749: 109.7,  # Bucks (good)
                1610612750: 111.5,  # Timberwolves
                1610612764: 116.2,  # Wizards (weak)
            }
            rating = def_ratings.get(team_id, 112.0)
            self.player_data_cache[cache_key] = (rating, time.time())
            return rating
            
        except Exception as e:
            print(f"[WARNING] Error getting defensive rating: {e}, using fallback")
            # Fallback to estimated
            def_ratings = {
                1610612738: 108.5, 1610612744: 112.3, 1610612747: 113.8,
                1610612751: 115.2, 1610612754: 114.1, 1610612749: 109.7,
                1610612750: 111.5, 1610612764: 116.2
            }
            return def_ratings.get(team_id, 112.0)
    
    def get_team_stats(self, season: str = "2024-25") -> Dict[int, Dict]:
        """Get team statistics for the season with caching"""
        cache_key = f"team_stats_{season}"
        if cache_key in self.player_data_cache:
            cached_data, timestamp = self.player_data_cache[cache_key]
            if time.time() - timestamp < 3600:  # 1 hour cache for team stats
                return cached_data
        
        self._rate_limit()
        
        try:
            # Use retry logic
            def fetch_team_stats():
                team_stats_api = leaguedashteamstats.LeagueDashTeamStats(
                    season=season,
                    measure_type_detailed_defense='Base'
                )
                return team_stats_api.get_data_frames()[0]
            
            df = self._retry_api_call(fetch_team_stats, max_retries=3, delay=1.0)
            if df is None or df.empty:
                return {}
            
            stats_by_team = {}
            for _, row in df.iterrows():
                team_id = int(row['TEAM_ID'])
                stats_by_team[team_id] = {
                    'team_name': row['TEAM_NAME'],
                    'games': int(row['GP']) if 'GP' in row else 0,
                    'wins': int(row['W']) if 'W' in row else 0,
                    'losses': int(row['L']) if 'L' in row else 0,
                    'ppg': float(row['PTS']) if 'PTS' in row else 0.0,
                    'opp_ppg': float(row['OPP_PTS']) if 'OPP_PTS' in row and pd.notna(row['OPP_PTS']) else None,
                    'pace': float(row['PACE']) if 'PACE' in row and pd.notna(row['PACE']) else 100.0,
                    'off_rating': float(row['OFF_RATING']) if 'OFF_RATING' in row and pd.notna(row['OFF_RATING']) else None,
                    'def_rating': float(row['DEF_RATING']) if 'DEF_RATING' in row and pd.notna(row['DEF_RATING']) else None,
                }
            
            # Cache the results
            self.player_data_cache[cache_key] = (stats_by_team, time.time())
            print(f"[OK] Fetched team stats for {len(stats_by_team)} teams")
            return stats_by_team
        except Exception as e:
            print(f"[WARNING] Error fetching team stats: {e}")
            return {}
    
    def get_player_vs_opponent_stats(
        self,
        player_id: int,
        opponent_team_id: int,
        season: str = "2024-25"
    ) -> Optional[Dict]:
        """Get player's historical stats vs specific opponent"""
        self._rate_limit()
        
        try:
            gamelog = playergamelog.PlayerGameLog(
                player_id=player_id,
                season=season
            )
            df = gamelog.get_data_frames()[0]
            
            if df.empty:
                return None
            
            # Filter for games vs this opponent
            # This is a simplified version - would need more sophisticated matching
            opponent_games = df[df['MATCHUP'].str.contains(str(opponent_team_id))]
            
            if opponent_games.empty:
                return None
            
            return {
                'games_played': len(opponent_games),
                'ppg': opponent_games['PTS'].mean(),
                'rpg': opponent_games['REB'].mean(),
                'apg': opponent_games['AST'].mean(),
            }
        except Exception as e:
            print(f"Error fetching player vs opponent stats: {e}")
            return None
    
    def estimate_game_pace(self, team1_id: int, team2_id: int, season: str = "2024-25") -> float:
        """Estimate the pace for a game between two teams using real data"""
        try:
            # Get individual team paces
            team1_pace = self.get_team_pace(team1_id, season=season)
            team2_pace = self.get_team_pace(team2_id, season=season)
            
            # Weighted average (home team gets slight weight, but we don't know which is home here)
            # For now, simple average - could be improved with home/away splits
            estimated_pace = (team1_pace + team2_pace) / 2
            
            print(f"[PACE] Estimated game pace: {estimated_pace:.1f} (Team1: {team1_pace:.1f}, Team2: {team2_pace:.1f})")
            return estimated_pace
        except Exception as e:
            print(f"[WARNING] Error estimating pace: {e}, using league average")
            return 100.0  # League average fallback


# Example usage
if __name__ == "__main__":
    service = NBADataService()
    
    # Find LeBron James
    lebron = service.find_player("LeBron James")
    print(f"Found: {lebron}")
    
    if lebron:
        # Get his recent games
        games = service.get_player_game_log(lebron['id'], last_n_games=5)
        print(f"\nLast 5 games:")
        for game in games:
            print(f"  {game['date']}: {game['points']} PTS, {game['assists']} AST, {game['rebounds']} REB")
        
        # Calculate averages
        averages = service.calculate_player_averages(games)
        print(f"\nRecent averages:")
        print(f"  PPG: {averages['ppg']:.1f}")
        print(f"  APG: {averages['apg']:.1f}")
        print(f"  RPG: {averages['rpg']:.1f}")
    
    # Get today's games
    print("\nToday's games:")
    games = service.get_todays_games()
    for game in games:
        print(f"  Game ID: {game['game_id']}")
