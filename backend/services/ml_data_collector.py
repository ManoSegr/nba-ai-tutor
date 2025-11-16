"""
ML Data Collection Service
--------------------------
Collects historical data for machine learning model training.

Purpose:
- Fetch historical game data from NBA API
- Extract features for ML model
- Store in training-ready format
- Support incremental data collection

Features:
- Player stats (advanced metrics)
- Game context (pace, matchup, rest)
- Actual outcomes (ground truth)
- Feature engineering
"""

from datetime import datetime, date, timedelta
from typing import List, Dict, Optional, Any
import json
import os
from pathlib import Path


class MLDataCollector:
    """
    Collects and prepares historical data for ML training.
    """
    
    def __init__(self, nba_service=None, prediction_tracker=None):
        self.nba_service = nba_service
        self.prediction_tracker = prediction_tracker
        self.data_dir = Path("data/ml_training")
        self.data_dir.mkdir(parents=True, exist_ok=True)
    
    def extract_features_for_prediction(
        self,
        game_log: List[Dict],
        player_info: Dict,
        game_context: Dict,
        injury_status: Optional[Dict] = None,
        stat_type: str = "points"
    ) -> Optional[Dict]:
        """
        Extract ML features for a current prediction (not historical).
        This is a public method for real-time feature extraction.
        
        Args:
            game_log: Recent games (last 10)
            player_info: Player basic info
            game_context: Current game context
            injury_status: Injury status dict
            stat_type: Stat type to predict
            
        Returns:
            Dictionary of features (without target columns)
        """
        try:
            if not game_log or len(game_log) < 5:
                return None
            
            # Calculate player averages
            from services.nba_data import NBADataService
            nba_service = self.nba_service or NBADataService()
            
            averages = nba_service.calculate_player_averages(game_log)
            advanced_stats = nba_service.calculate_advanced_player_stats(
                game_log, 
                player_info.get('id', 0)
            )
            
            # Extract features (same as historical but without target)
            features = {
                # Player historical stats
                'player_ppg_last_10': averages.get('ppg', 0),
                'player_apg_last_10': averages.get('apg', 0),
                'player_rpg_last_10': averages.get('rpg', 0),
                'player_avg_minutes_last_10': averages.get('avg_minutes', 30.0),
                
                # Advanced stats
                'player_usage_rate': advanced_stats.get('usage_rate', 25.0),
                'player_true_shooting_pct': advanced_stats.get('true_shooting_pct', 55.0),
                'player_effective_fg_pct': advanced_stats.get('effective_fg_pct', 50.0),
                'player_consistency_rating': self._encode_consistency(advanced_stats.get('consistency_rating', 'Unknown')),
                
                # Recent form (last 3 games)
                'player_ppg_last_3': self._calculate_last_n_avg(game_log[:3], 'points'),
                'player_trend': self._calculate_trend(game_log, stat_type),
                
                # Game context
                'game_pace': game_context.get('pace', 100.0),
                'opponent_defensive_rating': game_context.get('opponent_defensive_rating', 110.0),
                'opponent_rank_vs_position': game_context.get('opponent_rank', 15),
                'is_home_game': 1 if game_context.get('is_home_game', False) else 0,
                'days_rest': game_context.get('days_rest', 2),
                
                # Team context
                'team_pace': game_context.get('team_pace', 100.0),
                'team_offensive_rating': game_context.get('team_off_rating', 110.0),
                
                # Injury status
                'injury_status': self._encode_injury_status(injury_status),
                
                # Time features
                'day_of_week': datetime.now().weekday(),
                'month': datetime.now().month,
                'days_since_season_start': self._days_since_season_start(date.today()),
            }
            
            # Add Elo ratings if available
            try:
                from services.elo_rating import EloRatingSystem
                elo_system = EloRatingSystem()
                
                player_id = player_info.get('id', 0)
                opponent_team_id = game_context.get('opponent_team_id')
                
                if player_id:
                    player_elo = elo_system.get_player_rating(player_id)
                    features['player_elo_rating'] = player_elo
                    
                    if opponent_team_id:
                        matchup_elo = elo_system.get_player_matchup_rating(player_id, opponent_team_id)
                        features['matchup_elo_rating'] = matchup_elo
                        features['elo_rating_advantage'] = player_elo - matchup_elo
                    
                    # Elo trend
                    elo_trend = elo_system.get_player_rating_trend(player_id, last_n_games=10)
                    features['elo_trend_direction'] = self._encode_elo_trend(elo_trend.get('trend', 'stable'))
                    features['elo_rating_change_recent'] = elo_trend.get('rating_change_recent', 0)
            except Exception as e:
                # Elo not available, use defaults
                features['player_elo_rating'] = 1500.0
                features['matchup_elo_rating'] = 1500.0
                features['elo_rating_advantage'] = 0.0
                features['elo_trend_direction'] = 0
                features['elo_rating_change_recent'] = 0.0
            
            # Add matchup history if available
            try:
                from services.matchup_analyzer import MatchupAnalyzer
                matchup_analyzer = MatchupAnalyzer()
                
                player_id = player_info.get('id', 0)
                opponent_team = game_context.get('opponent_team')
                
                if player_id and opponent_team and len(game_log) >= 10:
                    matchup_history = matchup_analyzer.analyze_vs_opponent(
                        player_id=player_id,
                        opponent_team_name=opponent_team,
                        game_log=game_log
                    )
                    
                    if matchup_history:
                        features['matchup_games_played'] = matchup_history.get('games_played', 0)
                        features['matchup_ppg'] = matchup_history.get('avg_points', averages.get('ppg', 0))
                        features['matchup_efficiency_multiplier'] = matchup_history.get('efficiency_multiplier', 1.0)
            except Exception as e:
                # Matchup history not available
                features['matchup_games_played'] = 0
                features['matchup_ppg'] = averages.get('ppg', 0)
                features['matchup_efficiency_multiplier'] = 1.0
            
            # Add position encoding
            position = player_info.get('position', '')
            features['position_guard'] = 1 if 'Guard' in position else 0
            features['position_forward'] = 1 if 'Forward' in position else 0
            features['position_center'] = 1 if 'Center' in position else 0
            
            return features
            
        except Exception as e:
            print(f"⚠️ Error extracting features: {e}")
            return None
    
    def collect_features_for_player_game(
        self,
        player_id: str,
        game_date: date,
        stat_type: str = "points"
    ) -> Optional[Dict[str, Any]]:
        """
        Collect features for a specific player-game combination.
        
        Args:
            player_id: Player ID
            game_date: Date of the game
            stat_type: Stat type to collect ("points", "rebounds", "assists")
            
        Returns:
            Dictionary of features and target, or None if data unavailable
        """
        try:
            if not self.nba_service:
                return None
            
            # Get player info
            player_info = self.nba_service.get_player_info(int(player_id))
            if not player_info:
                return None
            
            # Get games before this date (for feature calculation)
            cutoff_date = game_date - timedelta(days=1)
            
            # Get recent games (last 10 before this game)
            recent_games = self.nba_service.get_player_game_log(
                player_id, 
                last_n_games=10,
                before_date=cutoff_date
            )
            
            if len(recent_games) < 5:  # Need at least 5 games for features
                return None
            
            # Calculate player features
            averages = self.nba_service.calculate_player_averages(recent_games)
            advanced_stats = self.nba_service.calculate_advanced_player_stats(recent_games, player_id)
            
            # Get game context
            game_info = self._get_game_context(player_id, game_date)
            if not game_info:
                return None
            
            # Extract stat value for this game
            actual_game = self._get_player_game_result(player_id, game_date)
            if not actual_game:
                return None
            
            # Get actual outcome based on stat type
            stat_key_map = {
                'points': 'points',
                'rebounds': 'rebounds',
                'assists': 'assists',
                'steals': 'steals',
                'blocks': 'blocks'
            }
            stat_key = stat_key_map.get(stat_type.lower(), 'points')
            actual_value = float(actual_game.get(stat_key, 0) or 0)
            
            # Build feature vector
            features = {
                # Player historical stats
                'player_ppg_last_10': averages.get('ppg', 0),
                'player_apg_last_10': averages.get('apg', 0),
                'player_rpg_last_10': averages.get('rpg', 0),
                'player_avg_minutes_last_10': averages.get('avg_minutes', 30.0),
                
                # Advanced stats
                'player_usage_rate': advanced_stats.get('usage_rate', 25.0),
                'player_true_shooting_pct': advanced_stats.get('true_shooting_pct', 55.0),
                'player_effective_fg_pct': advanced_stats.get('effective_fg_pct', 50.0),
                'player_consistency_rating': self._encode_consistency(advanced_stats.get('consistency_rating', 'Unknown')),
                
                # Recent form (last 3 games)
                'player_ppg_last_3': self._calculate_last_n_avg(recent_games[:3], stat_type),
                'player_trend': self._calculate_trend(recent_games, stat_type),
                
                # Game context
                'game_pace': game_info.get('pace', 100.0),
                'opponent_defensive_rating': game_info.get('opponent_def_rating', 110.0),
                'opponent_rank_vs_position': game_info.get('opponent_rank', 15),
                'is_home_game': game_info.get('is_home', 1),
                'days_rest': game_info.get('days_rest', 2),
                
                # Team context
                'team_pace': game_info.get('team_pace', 100.0),
                'team_offensive_rating': game_info.get('team_off_rating', 110.0),
                
                # Injury status
                'injury_status': game_info.get('injury_status', 0),  # 0=healthy, 1=questionable, 2=doubtful
                
                # Time features
                'day_of_week': game_date.weekday(),
                'month': game_date.month,
                'days_since_season_start': self._days_since_season_start(game_date),
                
                # Target (actual outcome)
                f'actual_{stat_type}': actual_value,
                f'actual_{stat_type}_over_line': 1 if actual_value > averages.get(f'{stat_type.lower()[:3]}g', 0) else 0,
            }
            
            return features
            
        except Exception as e:
            print(f"⚠️ Error collecting features for {player_id} on {game_date}: {e}")
            return None
    
    def collect_training_data(
        self,
        start_date: date,
        end_date: date,
        player_ids: Optional[List[str]] = None,
        stat_type: str = "points",
        save: bool = True
    ) -> List[Dict[str, Any]]:
        """
        Collect training data for a date range.
        
        Args:
            start_date: Start date for data collection
            end_date: End date for data collection
            player_ids: Optional list of player IDs to collect (None = all players)
            stat_type: Stat type to collect ("points", "rebounds", "assists")
            save: Whether to save to file
            
        Returns:
            List of feature dictionaries
        """
        print(f"📊 Collecting training data from {start_date} to {end_date}...")
        
        training_data = []
        current_date = start_date
        
        # Get list of players to collect
        if not player_ids:
            # Get all players from NBA service
            if self.nba_service:
                all_players = self.nba_service.get_all_players()
                player_ids = [str(p['id']) for p in all_players[:100]]  # Limit to 100 players for now
            else:
                print("⚠️ No NBA service available, cannot collect data")
                return []
        
        # Collect data day by day
        while current_date <= end_date:
            print(f"📅 Collecting data for {current_date}...")
            
            # Get games for this date (convert date to datetime)
            from datetime import datetime as dt
            game_datetime = dt.combine(current_date, dt.min.time())
            games = self.nba_service.get_games_for_date(game_datetime) if self.nba_service else []
            
            # Collect features for each player in each game
            for game in games:
                for player_id in player_ids:
                    features = self.collect_features_for_player_game(
                        player_id=player_id,
                        game_date=current_date,
                        stat_type=stat_type
                    )
                    
                    if features:
                        training_data.append(features)
            
            current_date += timedelta(days=1)
        
        print(f"✅ Collected {len(training_data)} training samples")
        
        # Save to file
        if save and training_data:
            filename = f"training_data_{stat_type}_{start_date}_{end_date}.json"
            filepath = self.data_dir / filename
            
            with open(filepath, 'w') as f:
                json.dump(training_data, f, indent=2, default=str)
            
            print(f"💾 Saved to {filepath}")
        
        return training_data
    
    def _get_game_context(self, player_id: str, game_date: date) -> Optional[Dict]:
        """Get game context for a specific date"""
        try:
            # Get games for this date
            games = self.nba_service.get_games_for_date(game_date) if self.nba_service else []
            
            # Find the game with this player
            for game in games:
                # Check if player is in this game (simplified - would need to check rosters)
                # For now, return a placeholder
                return {
                    'pace': 100.0,  # TODO: Calculate from team paces
                    'opponent_def_rating': 110.0,  # TODO: Get from team stats
                    'opponent_rank': 15,  # TODO: Get from position-specific defense
                    'is_home': 1,  # TODO: Determine from matchup
                    'days_rest': 2,  # TODO: Calculate from previous game
                    'team_pace': 100.0,  # TODO: Get player's team pace
                    'team_off_rating': 110.0,  # TODO: Get team offensive rating
                    'injury_status': 0  # TODO: Check injury status
                }
            
            return None
            
        except Exception as e:
            print(f"⚠️ Error getting game context: {e}")
            return None
    
    def _get_player_game_result(self, player_id: str, game_date: date) -> Optional[Dict]:
        """Get actual game result for a player"""
        try:
            # Get player's game log for the season
            season = self._get_season_for_date(game_date)
            
            # Get game log (get more games to find the one we need)
            game_log = self.nba_service.get_player_game_log(
                player_id=int(player_id),
                season=season,
                last_n_games=100  # Get enough games to find the one we need
            )
            
            if not game_log:
                return None
            
            # Find the game for this date
            for game in game_log:
                game_date_str = str(game.get('date', ''))
                if game_date_str:
                    try:
                        # Parse date (format may vary: "2024-11-03" or "2024-11-03 00:00:00")
                        date_part = game_date_str.split(' ')[0]
                        game_datetime = datetime.strptime(date_part, '%Y-%m-%d').date()
                        if game_datetime == game_date:
                            # Found the game!
                            return {
                                'points': int(game.get('points', 0) or 0),
                                'rebounds': int(game.get('rebounds', 0) or 0),
                                'assists': int(game.get('assists', 0) or 0),
                                'minutes': float(game.get('minutes', 0) or 0),
                                'team_id': game.get('team_id'),
                                'opponent': game.get('matchup', '')
                            }
                    except (ValueError, AttributeError):
                        continue
            
            return None
            
        except Exception as e:
            print(f"⚠️ Error getting game result: {e}")
            return None
    
    def _get_season_for_date(self, game_date: date) -> str:
        """Get NBA season string for a date (e.g., '2024-25')"""
        year = game_date.year
        month = game_date.month
        
        # NBA season starts in October
        if month >= 10:
            # October-December: current season
            season = f"{year}-{str(year + 1)[2:]}"
        else:
            # January-September: previous season
            season = f"{year - 1}-{str(year)[2:]}"
        
        return season
    
    def _calculate_last_n_avg(self, games: List[Dict], stat_type: str) -> float:
        """Calculate average for last N games"""
        if not games:
            return 0.0
        
        stat_key_map = {
            'points': 'points',
            'rebounds': 'rebounds',
            'assists': 'assists'
        }
        stat_key = stat_key_map.get(stat_type.lower(), 'points')
        
        values = [g.get(stat_key, 0) for g in games if stat_key in g]
        return sum(values) / len(values) if values else 0.0
    
    def _calculate_trend(self, games: List[Dict], stat_type: str) -> float:
        """Calculate trend (last 3 vs previous 3 games)"""
        if len(games) < 6:
            return 0.0
        
        last_3_avg = self._calculate_last_n_avg(games[:3], stat_type)
        prev_3_avg = self._calculate_last_n_avg(games[3:6], stat_type)
        
        return last_3_avg - prev_3_avg
    
    def _encode_elo_trend(self, trend: str) -> int:
        """Encode Elo trend to int"""
        mapping = {'improving': 1, 'stable': 0, 'declining': -1}
        return mapping.get(trend, 0)
    
    def _encode_consistency(self, rating: str) -> int:
        """Encode consistency rating as integer"""
        mapping = {
            'High': 2,
            'Medium': 1,
            'Low': 0,
            'Unknown': 1
        }
        return mapping.get(rating, 1)
    
    def _encode_injury_status(self, injury: Optional[Dict]) -> int:
        """Encode injury status as integer"""
        if not injury:
            return 0  # Healthy
        
        status = injury.get('status', '').upper()
        if status == 'OUT':
            return 3
        elif status == 'DOUBTFUL':
            return 2
        elif status == 'QUESTIONABLE':
            return 1
        else:
            return 0  # Healthy or probable
    
    def _days_since_season_start(self, game_date: date) -> int:
        """Calculate days since season start (October 1st)"""
        season_start = date(game_date.year, 10, 1)
        if game_date.month < 10:
            season_start = date(game_date.year - 1, 10, 1)
        
        return (game_date - season_start).days
