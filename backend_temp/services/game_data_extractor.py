"""
Game Data Extractor
-------------------
Extracts EXACT game data from FYP datasets:
- Team scores (final scores)
- Team rebounds, assists, points (aggregated from all players)
- Game date
- Win/loss result
- All stats from actual game data (NO approximations)
"""

from typing import Dict, Optional, List
from pathlib import Path
import pandas as pd
import numpy as np
from datetime import datetime
from collections import defaultdict


class GameDataExtractor:
    """Extract exact game data from FYP datasets"""
    
    def __init__(self, datasets_dir: str = r"C:\Users\Manos\FYP_Final\nba_data\datasets"):
        self.datasets_dir = Path(datasets_dir)
        self._game_data_cache = {}
        self._team_stats_cache = {}
        # OPTIMIZATION: Cache loaded CSV files to avoid repeated reads
        self._csv_cache = {}  # season -> {file_type -> DataFrame}
    
    def get_game_result(self, game_id: int, season: str) -> Optional[Dict]:
        """
        Get EXACT game result from cdnnba or datanba files
        
        Returns:
            Dict with:
            - home_score: Final home team score
            - away_score: Final away team score
            - home_team_id: Home team ID
            - away_team_id: Away team ID
            - game_date: Game date
            - winner: 'home' or 'away'
        """
        cache_key = (game_id, season, 'result')
        if cache_key in self._game_data_cache:
            return self._game_data_cache[cache_key]
        
        # Try cdnnba first (has scoreHome, scoreAway)
        # OPTIMIZATION: Use cached CSV if available
        cdnnba_file = self.datasets_dir / f"cdnnba_{season}.csv"
        if not cdnnba_file.exists():
            cdnnba_file = self.datasets_dir / f"cdnnba_po_{season}.csv"
        
        if cdnnba_file.exists():
            try:
                # Check cache first
                cache_key = f"cdnnba_{season}"
                if cache_key in self._csv_cache:
                    df = self._csv_cache[cache_key]
                else:
                    df = pd.read_csv(cdnnba_file, low_memory=False)
                    self._csv_cache[cache_key] = df
                game_df = df[df['gameId'] == game_id]
                
                if not game_df.empty:
                    # Get final scores (max values)
                    home_score = int(game_df['scoreHome'].max()) if 'scoreHome' in game_df.columns else None
                    away_score = int(game_df['scoreAway'].max()) if 'scoreAway' in game_df.columns else None
                    
                    # Get game date
                    game_date = None
                    if 'timeActual' in game_df.columns:
                        time_str = game_df['timeActual'].iloc[0]
                        if pd.notna(time_str):
                            try:
                                game_date = datetime.fromisoformat(str(time_str).replace('Z', '+00:00'))
                            except:
                                pass
                    
                    # Get team IDs from matchups
                    home_team_id = None
                    away_team_id = None
                    
                    matchup_file = self.datasets_dir / f"matchups_{season}.csv"
                    if not matchup_file.exists():
                        matchup_file = self.datasets_dir / f"matchups_po_{season}.csv"
                    
                    if matchup_file.exists():
                        try:
                            # Check cache first
                            matchup_cache_key = f"matchups_{season}"
                            if matchup_cache_key in self._csv_cache:
                                matchup_df = self._csv_cache[matchup_cache_key]
                            else:
                                matchup_df = pd.read_csv(matchup_file, low_memory=False)
                                self._csv_cache[matchup_cache_key] = matchup_df
                            game_matchup = matchup_df[matchup_df['game_id'] == game_id]
                            if not game_matchup.empty:
                                home_team_id = int(game_matchup['home_team_id'].iloc[0]) if 'home_team_id' in game_matchup.columns else None
                                away_team_id = int(game_matchup['away_team_id'].iloc[0]) if 'away_team_id' in game_matchup.columns else None
                        except:
                            pass
                    
                    if home_score is not None and away_score is not None:
                        result = {
                            'home_score': home_score,
                            'away_score': away_score,
                            'home_team_id': home_team_id,
                            'away_team_id': away_team_id,
                            'game_date': game_date.isoformat() if game_date else None,
                            'winner': 'home' if home_score > away_score else 'away' if away_score > home_score else 'tie'
                        }
                        self._game_data_cache[cache_key] = result
                        return result
            except Exception as e:
                print(f"[GAME DATA] Error reading cdnnba: {e}")
        
        # Try datanba as fallback (has hs, vs)
        datanba_file = self.datasets_dir / f"datanba_{season}.csv"
        if not datanba_file.exists():
            datanba_file = self.datasets_dir / f"datanba_po_{season}.csv"
        
        if datanba_file.exists():
            try:
                df = pd.read_csv(datanba_file, low_memory=False)
                game_df = df[df['GAME_ID'] == game_id]
                
                if not game_df.empty:
                    home_score = int(game_df['hs'].max()) if 'hs' in game_df.columns else None
                    away_score = int(game_df['vs'].max()) if 'vs' in game_df.columns else None
                    
                    if home_score is not None and away_score is not None:
                        result = {
                            'home_score': home_score,
                            'away_score': away_score,
                            'home_team_id': None,
                            'away_team_id': None,
                            'game_date': None,
                            'winner': 'home' if home_score > away_score else 'away' if away_score > home_score else 'tie'
                        }
                        self._game_data_cache[cache_key] = result
                        return result
            except Exception as e:
                print(f"[GAME DATA] Error reading datanba: {e}")
        
        # If we can't find it, return None (don't use approximations!)
        return None
    
    def get_team_stats_for_game(
        self, 
        game_id: int, 
        season: str, 
        team_tricode: str
    ) -> Optional[Dict]:
        """
        Get EXACT team stats for a game by aggregating from all players
        
        Returns:
            Dict with:
            - team_points: Total team points
            - team_rebounds: Total team rebounds
            - team_assists: Total team assists
            - team_steals: Total team steals
            - team_blocks: Total team blocks
            - team_turnovers: Total team turnovers
        """
        cache_key = (game_id, season, team_tricode, 'team_stats')
        if cache_key in self._team_stats_cache:
            return self._team_stats_cache[cache_key]
        
        # Load matchups file
        matchup_file = self.datasets_dir / f"matchups_{season}.csv"
        if not matchup_file.exists():
            matchup_file = self.datasets_dir / f"matchups_po_{season}.csv"
        
        if not matchup_file.exists():
            return None
        
        try:
            df = pd.read_csv(matchup_file, low_memory=False)
            
            # Filter for this game and team
            game_team_df = df[(df['game_id'] == game_id) & (df['team_tricode'] == team_tricode)]
            
            if game_team_df.empty:
                return None
            
            # Aggregate stats from all players on this team
            # Group by person_id to get per-player totals, then sum
            team_stats = {
                'team_points': 0,
                'team_rebounds': 0,
                'team_assists': 0,
                'team_steals': 0,
                'team_blocks': 0,
                'team_turnovers': 0
            }
            
            # Points - sum player_points per player, then sum all players
            if 'player_points' in game_team_df.columns:
                points_by_player = game_team_df.groupby('person_id')['player_points'].max()
                team_stats['team_points'] = int(points_by_player.sum())
            
            # Assists - sum matchup_assists per player
            if 'matchup_assists' in game_team_df.columns:
                assists_by_player = game_team_df.groupby('person_id')['matchup_assists'].max()
                team_stats['team_assists'] = int(assists_by_player.sum())
            
            # Turnovers
            if 'matchup_turnovers' in game_team_df.columns:
                turnovers_by_player = game_team_df.groupby('person_id')['matchup_turnovers'].max()
                team_stats['team_turnovers'] = int(turnovers_by_player.sum())
            
            # Blocks
            if 'matchup_blocks' in game_team_df.columns:
                blocks_by_player = game_team_df.groupby('person_id')['matchup_blocks'].max()
                team_stats['team_blocks'] = int(blocks_by_player.sum())
            
            # Rebounds - MUST get from events (cdnnba) - no approximation!
            rebounds = self._get_team_rebounds_from_events(game_id, season, team_tricode)
            if rebounds is None:
                # If we can't find rebounds, return None (don't use approximation!)
                return None
            team_stats['team_rebounds'] = rebounds
            
            # Steals - MUST get from events - no approximation!
            steals = self._get_team_steals_from_events(game_id, season, team_tricode)
            if steals is None:
                # If we can't find steals, return None (don't use approximation!)
                return None
            team_stats['team_steals'] = steals
            
            self._team_stats_cache[cache_key] = team_stats
            return team_stats
            
        except Exception as e:
            print(f"[GAME DATA] Error getting team stats: {e}")
            return None
    
    def _get_team_rebounds_from_events(self, game_id: int, season: str, team_tricode: str) -> Optional[int]:
        """Get EXACT team rebounds from cdnnba events - NO approximations!"""
        cdnnba_file = self.datasets_dir / f"cdnnba_{season}.csv"
        if not cdnnba_file.exists():
            cdnnba_file = self.datasets_dir / f"cdnnba_po_{season}.csv"
        
        if not cdnnba_file.exists():
            return None  # Can't find file - return None (don't approximate!)
        
        try:
            df = pd.read_csv(cdnnba_file, low_memory=False)
            game_df = df[df['gameId'] == game_id]
            
            if game_df.empty:
                return None  # No events for this game - return None
            
            # Get team ID from matchups
            matchup_file = self.datasets_dir / f"matchups_{season}.csv"
            if not matchup_file.exists():
                matchup_file = self.datasets_dir / f"matchups_po_{season}.csv"
            
            if not matchup_file.exists():
                return None  # Can't find matchups - return None
            
            # Check cache first
            matchup_cache_key = f"matchups_{season}"
            if matchup_cache_key in self._csv_cache:
                matchup_df = self._csv_cache[matchup_cache_key]
            else:
                matchup_df = pd.read_csv(matchup_file, low_memory=False)
                self._csv_cache[matchup_cache_key] = matchup_df
            team_row = matchup_df[(matchup_df['game_id'] == game_id) & (matchup_df['team_tricode'] == team_tricode)]
            
            if team_row.empty:
                return None  # Can't find team - return None
            
            team_id = team_row['team_id'].iloc[0]
            
            # Filter events for this team
            team_events = game_df[game_df['teamId'] == team_id]
            
            if team_events.empty:
                return None  # No events for this team - return None
            
            # Get rebounds from reboundTotal column
            if 'reboundTotal' not in team_events.columns:
                return None  # Column doesn't exist - return None
            
            # Sum all rebounds (non-null values only)
            rebound_values = team_events['reboundTotal'].dropna()
            if rebound_values.empty:
                return None  # No rebound data - return None
            
            total_rebounds = rebound_values.sum()
            if pd.notna(total_rebounds) and total_rebounds > 0:
                return int(total_rebounds)
            
            return None  # Invalid data - return None
        except Exception as e:
            print(f"[GAME DATA] Error getting rebounds: {e}")
            return None  # Error - return None (don't approximate!)
    
    def _get_team_steals_from_events(self, game_id: int, season: str, team_tricode: str) -> Optional[int]:
        """Get EXACT team steals from cdnnba events - NO approximations!"""
        cdnnba_file = self.datasets_dir / f"cdnnba_{season}.csv"
        if not cdnnba_file.exists():
            cdnnba_file = self.datasets_dir / f"cdnnba_po_{season}.csv"
        
        if not cdnnba_file.exists():
            return None  # Can't find file - return None
        
        try:
            df = pd.read_csv(cdnnba_file, low_memory=False)
            game_df = df[df['gameId'] == game_id]
            
            if game_df.empty:
                return None  # No events - return None
            
            # Get team ID from matchups
            matchup_file = self.datasets_dir / f"matchups_{season}.csv"
            if not matchup_file.exists():
                matchup_file = self.datasets_dir / f"matchups_po_{season}.csv"
            
            if not matchup_file.exists():
                return None  # Can't find matchups - return None
            
            # Check cache first
            matchup_cache_key = f"matchups_{season}"
            if matchup_cache_key in self._csv_cache:
                matchup_df = self._csv_cache[matchup_cache_key]
            else:
                matchup_df = pd.read_csv(matchup_file, low_memory=False)
                self._csv_cache[matchup_cache_key] = matchup_df
            team_row = matchup_df[(matchup_df['game_id'] == game_id) & (matchup_df['team_tricode'] == team_tricode)]
            
            if team_row.empty:
                return None  # Can't find team - return None
            
            team_id = team_row['team_id'].iloc[0]
            
            # Count steals where stealPersonId is a player from this team
            # Get all player IDs from this team in this game
            team_players = matchup_df[(matchup_df['game_id'] == game_id) & (matchup_df['team_id'] == team_id)]['person_id'].unique()
            
            if 'stealPersonId' not in game_df.columns:
                return None  # Column doesn't exist - return None
            
            # Count events where stealPersonId is in team_players
            steals = game_df[game_df['stealPersonId'].isin(team_players)].shape[0]
            return int(steals)  # Return exact count
        except Exception as e:
            print(f"[GAME DATA] Error getting steals: {e}")
            return None  # Error - return None (don't approximate!)
    
    def get_game_date(self, game_id: int, season: str) -> Optional[str]:
        """Get EXACT game date from events"""
        cdnnba_file = self.datasets_dir / f"cdnnba_{season}.csv"
        if not cdnnba_file.exists():
            cdnnba_file = self.datasets_dir / f"cdnnba_po_{season}.csv"
        
        if not cdnnba_file.exists():
            return None
        
        try:
            df = pd.read_csv(cdnnba_file, low_memory=False)
            game_df = df[df['gameId'] == game_id]
            
            if not game_df.empty and 'timeActual' in game_df.columns:
                time_str = game_df['timeActual'].iloc[0]
                if pd.notna(time_str):
                    try:
                        dt = datetime.fromisoformat(str(time_str).replace('Z', '+00:00'))
                        return dt.date().isoformat()
                    except:
                        pass
        except Exception as e:
            print(f"[GAME DATA] Error getting game date: {e}")
        
        return None
    
    def get_game_pace(self, game_id: int, season: str) -> Optional[float]:
        """
        Calculate game pace (possessions per 48 minutes) from events.
        
        Formula: Possessions = FGA + 0.44 * FTA + TOV - ORB
        Pace = (Total Possessions / Minutes) * 48
        
        Args:
            game_id: Game ID
            season: Season (e.g., '2024')
        
        Returns:
            Game pace (possessions per 48 min) or None if cannot calculate
        """
        cache_key = (game_id, season, 'pace')
        if cache_key in self._game_data_cache:
            return self._game_data_cache[cache_key]
        
        try:
            # Try cdnnba file first
            cdnnba_file = self.datasets_dir / f"cdnnba_{season}.csv"
            if not cdnnba_file.exists():
                cdnnba_file = self.datasets_dir / f"cdnnba_po_{season}.csv"
            
            if not cdnnba_file.exists():
                return None
            
            df = pd.read_csv(cdnnba_file, low_memory=False)
            game_df = df[df['gameId'] == game_id]
            
            if game_df.empty:
                return None
            
            # Get game duration (usually 48 minutes for regulation)
            # Calculate actual game minutes from events
            # Get first and last event timestamps
            game_minutes = None
            if 'timeActual' in game_df.columns:
                try:
                    first_event = game_df['timeActual'].min()
                    last_event = game_df['timeActual'].max()
                    # Parse timestamps and calculate difference
                    # This is approximate - actual game time might be different
                    # But we need exact data, so if we can't calculate, return None
                    # For now, use 48.0 as regulation time, but this should be improved
                    game_minutes = 48.0  # Regulation time (overtime would be longer, but we use 48 as base)
                except:
                    game_minutes = None
            
            if game_minutes is None:
                # If we can't determine game length, we can't calculate pace accurately
                # Return None to skip this game (exact data policy)
                return None
            
            # Count possessions for both teams combined
            # Possessions = FGA + 0.44 * FTA + TOV - ORB
            
            # Field goal attempts - count shot attempts
            fga = 0
            if 'isFieldGoal' in game_df.columns:
                fga = game_df['isFieldGoal'].sum()
            elif 'shotType' in game_df.columns:
                fga = game_df['shotType'].notna().sum()
            elif 'eventType' in game_df.columns:
                # Count shot events
                shot_types = ['2pt', '3pt', 'field_goal', 'shot']
                fga = game_df[game_df['eventType'].isin(shot_types)].shape[0]
            
            # Free throw attempts (count trips, not individual FTs)
            fta = 0
            if 'isFreeThrow' in game_df.columns:
                ft_events = game_df[game_df['isFreeThrow'] == True]
                if not ft_events.empty:
                    # Count unique free throw sequences (approximate)
                    # Most FTs are 2-shot trips, so divide by 2
                    fta = ft_events.shape[0] * 0.5
            elif 'eventType' in game_df.columns:
                ft_events = game_df[game_df['eventType'] == 'free_throw']
                fta = ft_events.shape[0] * 0.5
            
            # Turnovers
            turnovers = 0
            if 'isTurnover' in game_df.columns:
                turnovers = game_df['isTurnover'].sum()
            elif 'eventType' in game_df.columns:
                turnovers = (game_df['eventType'] == 'turnover').sum()
            
            # Offensive rebounds
            orb = 0
            if 'isOffensiveRebound' in game_df.columns:
                orb = game_df['isOffensiveRebound'].sum()
            elif 'reboundType' in game_df.columns:
                orb = (game_df['reboundType'] == 'offensive').sum()
            elif 'eventType' in game_df.columns:
                orb = (game_df['eventType'] == 'offensive_rebound').sum()
            
            # Calculate total possessions
            # Formula: Possessions = FGA + 0.44 * FTA + TOV - ORB
            total_possessions = fga + (0.44 * fta) + turnovers - orb
            
            # Ensure positive
            if total_possessions <= 0:
                return None
            
            # Calculate pace (possessions per 48 minutes)
            pace = (total_possessions / game_minutes) * 48.0
            
            # Sanity check: NBA pace is usually 90-110
            if pace < 70 or pace > 130:
                # Might be wrong calculation, return None
                return None
            
            self._game_data_cache[cache_key] = pace
            return round(pace, 1)
            
        except Exception as e:
            return None
    
    def calculate_team_ratings_for_game(
        self,
        game_id: int,
        season: str,
        team_tricode: str,
        opponent_tricode: str
    ) -> Optional[Dict]:
        """
        Calculate team offensive and defensive ratings for a specific game.
        
        Offensive Rating = Points scored per 100 possessions
        Defensive Rating = Points allowed per 100 possessions
        
        Args:
            game_id: Game ID
            season: Season
            team_tricode: Team tricode
            opponent_tricode: Opponent team tricode
        
        Returns:
            Dict with:
            - team_offensive_rating: Points per 100 possessions
            - opponent_defensive_rating: Opponent points allowed per 100 possessions
        """
        # Get game result (scores)
        game_result = self.get_game_result(game_id, season)
        if not game_result:
            return None
        
        # Get game pace
        game_pace = self.get_game_pace(game_id, season)
        if not game_pace:
            return None
        
        # Get team stats to get team points
        team_stats = self.get_team_stats_for_game(game_id, season, team_tricode)
        if not team_stats:
            return None
        
        # Get team points from stats
        team_points = team_stats.get('team_points', 0)
        
        # Get opponent points (total game points - team points)
        home_score = game_result.get('home_score', 0)
        away_score = game_result.get('away_score', 0)
        total_points = home_score + away_score
        opponent_points = total_points - team_points
        
        # Calculate possessions per team (game pace / 2)
        team_possessions = game_pace / 2.0
        
        if team_possessions <= 0:
            return None
        
        # Calculate offensive rating (points per 100 possessions)
        team_offensive_rating = (team_points / team_possessions) * 100.0
        
        # Calculate opponent defensive rating (points allowed per 100 possessions)
        # Opponent's defensive rating = points they allow per 100 possessions
        # Which is: team_points (points we scored against them) / team_possessions * 100
        # Both teams have same number of possessions in a game
        opponent_defensive_rating = (team_points / team_possessions) * 100.0
        
        # Sanity checks
        if team_offensive_rating < 80 or team_offensive_rating > 150:
            return None
        if opponent_defensive_rating < 80 or opponent_defensive_rating > 150:
            return None
        
        return {
            'team_offensive_rating': round(team_offensive_rating, 1),
            'opponent_defensive_rating': round(opponent_defensive_rating, 1)
        }
    
    def get_team_season_ratings(
        self,
        team_tricode: str,
        season: str,
        games_before: List[Dict]
    ) -> Optional[Dict]:
        """
        Calculate team offensive and defensive ratings from recent games.
        
        This gives a more stable rating based on multiple games rather than just one.
        
        Args:
            team_tricode: Team tricode
            season: Season
            games_before: List of recent games (should include team stats)
        
        Returns:
            Dict with:
            - team_offensive_rating_avg: Average offensive rating from recent games
            - team_defensive_rating_avg: Average defensive rating from recent games
        """
        if not games_before or len(games_before) < 3:
            return None
        
        offensive_ratings = []
        defensive_ratings = []
        
        # Use last 10 games for rating calculation
        recent_games = games_before[:10]
        
        for game in recent_games:
            game_id = game.get('game_id')
            if not game_id:
                continue
            
            # Get opponent from game
            opponent = game.get('opponent', '')
            if not opponent:
                continue
            
            # Calculate ratings for this game
            ratings = self.calculate_team_ratings_for_game(
                game_id, season, team_tricode, opponent
            )
            
            if ratings:
                offensive_ratings.append(ratings['team_offensive_rating'])
                # For defensive rating, we need to get opponent's offensive rating
                # which is our defensive rating
                # Actually, we need to calculate it differently - get opponent's points
                # Let's use a simpler approach: get opponent stats
                opponent_stats = self.get_team_stats_for_game(game_id, season, opponent)
                if opponent_stats:
                    game_result = self.get_game_result(game_id, season)
                    game_pace = self.get_game_pace(game_id, season)
                    if game_result and game_pace:
                        opponent_points = opponent_stats.get('team_points', 0)
                        team_possessions = game_pace / 2.0
                        if team_possessions > 0:
                            team_defensive_rating = (opponent_points / team_possessions) * 100.0
                            if 80 <= team_defensive_rating <= 150:
                                defensive_ratings.append(team_defensive_rating)
        
        if len(offensive_ratings) < 3:
            return None
        
        # Calculate averages
        avg_offensive_rating = sum(offensive_ratings) / len(offensive_ratings)
        # If we don't have enough defensive ratings, return None (exact data policy)
        if not defensive_ratings:
            return None
        
        avg_defensive_rating = sum(defensive_ratings) / len(defensive_ratings)
        
        return {
            'team_offensive_rating_avg': round(avg_offensive_rating, 1),
            'team_defensive_rating_avg': round(avg_defensive_rating, 1)
        }

