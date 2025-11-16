"""
Elo Rating System for NBA Players and Teams
--------------------------------------------
Implements Elo rating system to track player and team performance over time.
Elo ratings provide a dynamic measure of skill that updates after each game.

Usage:
    elo = EloRatingSystem()
    elo.update_player_rating(player_id, points_scored, expected_points)
    elo.update_team_rating(team_id, game_result, expected_result)
"""

from typing import Dict, Optional, Tuple
from datetime import datetime, date
import json
from pathlib import Path
import numpy as np


class EloRatingSystem:
    """
    Elo Rating System for NBA players and teams.
    
    Features:
    - Player Elo ratings (based on performance vs expectation)
    - Team Elo ratings (based on win/loss)
    - Position-specific ratings
    - Matchup-based ratings
    - Historical tracking
    """
    
    # Default Elo parameters
    DEFAULT_RATING = 1500.0
    K_FACTOR = 32.0  # Standard K-factor for Elo
    K_FACTOR_HIGH_RATING = 16.0  # Lower K for very high ratings (more stable)
    RATING_THRESHOLD = 2000.0  # Rating above which K-factor decreases
    
    def __init__(self, data_dir: str = "data/elo_ratings"):
        """
        Initialize Elo rating system.
        
        Args:
            data_dir: Directory to store rating data
        """
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        
        # Rating storage
        self.player_ratings: Dict[int, float] = {}  # player_id -> rating
        self.team_ratings: Dict[int, float] = {}  # team_id -> rating
        self.player_position_ratings: Dict[Tuple[int, str], float] = {}  # (player_id, position) -> rating
        self.player_matchup_ratings: Dict[Tuple[int, int], float] = {}  # (player_id, opponent_team_id) -> rating
        
        # Historical tracking
        self.rating_history: Dict[int, list] = {}  # player_id -> [(date, rating, game_id), ...]
        
        # Load existing ratings
        self._load_ratings()
    
    def _load_ratings(self):
        """Load saved ratings from disk"""
        player_file = self.data_dir / "player_ratings.json"
        team_file = self.data_dir / "team_ratings.json"
        
        if player_file.exists():
            try:
                with open(player_file, 'r') as f:
                    data = json.load(f)
                    self.player_ratings = {int(k): float(v) for k, v in data.items()}
            except Exception as e:
                print(f"[ELO] Error loading player ratings: {e}")
        
        if team_file.exists():
            try:
                with open(team_file, 'r') as f:
                    data = json.load(f)
                    self.team_ratings = {int(k): float(v) for k, v in data.items()}
            except Exception as e:
                print(f"[ELO] Error loading team ratings: {e}")
    
    def _save_ratings(self):
        """Save ratings to disk"""
        player_file = self.data_dir / "player_ratings.json"
        team_file = self.data_dir / "team_ratings.json"
        
        try:
            with open(player_file, 'w') as f:
                json.dump(self.player_ratings, f, indent=2)
        except Exception as e:
            print(f"[ELO] Error saving player ratings: {e}")
        
        try:
            with open(team_file, 'w') as f:
                json.dump(self.team_ratings, f, indent=2)
        except Exception as e:
            print(f"[ELO] Error saving team ratings: {e}")
    
    def get_player_rating(self, player_id: int) -> float:
        """Get current Elo rating for a player"""
        return self.player_ratings.get(player_id, self.DEFAULT_RATING)
    
    def get_team_rating(self, team_id: int) -> float:
        """Get current Elo rating for a team"""
        return self.team_ratings.get(team_id, self.DEFAULT_RATING)
    
    def get_player_position_rating(self, player_id: int, position: str) -> float:
        """Get position-specific Elo rating"""
        key = (player_id, position)
        return self.player_position_ratings.get(key, self.get_player_rating(player_id))
    
    def get_player_matchup_rating(self, player_id: int, opponent_team_id: int) -> float:
        """Get matchup-specific Elo rating (how player performs vs specific team)"""
        key = (player_id, opponent_team_id)
        return self.player_matchup_ratings.get(key, self.get_player_rating(player_id))
    
    def expected_performance(self, rating_a: float, rating_b: float) -> float:
        """
        Calculate expected performance using Elo formula.
        
        Args:
            rating_a: Player/team A rating
            rating_b: Opponent rating
            
        Returns:
            Expected score (0-1) for player/team A
        """
        return 1.0 / (1.0 + 10.0 ** ((rating_b - rating_a) / 400.0))
    
    def calculate_k_factor(self, rating: float) -> float:
        """Calculate K-factor based on current rating"""
        if rating >= self.RATING_THRESHOLD:
            return self.K_FACTOR_HIGH_RATING
        return self.K_FACTOR
    
    def update_player_rating(
        self,
        player_id: int,
        actual_points: float,
        expected_points: float,
        opponent_team_id: Optional[int] = None,
        position: Optional[str] = None,
        game_date: Optional[date] = None,
        game_id: Optional[str] = None
    ) -> float:
        """
        Update player Elo rating based on performance.
        
        Args:
            player_id: Player ID
            actual_points: Points actually scored
            expected_points: Expected points (from projection)
            opponent_team_id: Opponent team ID (for matchup rating)
            position: Player position (for position-specific rating)
            game_date: Game date
            game_id: Game ID for tracking
            
        Returns:
            New player rating
        """
        current_rating = self.get_player_rating(player_id)
        
        # Calculate actual vs expected performance (normalized)
        # If expected_points is 0, use a default
        if expected_points <= 0:
            expected_points = 15.0  # Default expectation
        
        # Normalize to 0-1 scale (using sigmoid-like function)
        # Actual performance = actual_points / (actual_points + expected_points)
        # This gives 0.5 when actual = expected
        actual_performance = actual_points / (actual_points + expected_points)
        expected_performance = 0.5  # When actual = expected
        
        # Calculate rating change
        k_factor = self.calculate_k_factor(current_rating)
        rating_change = k_factor * (actual_performance - expected_performance)
        
        # Update rating
        new_rating = current_rating + rating_change
        self.player_ratings[player_id] = new_rating
        
        # Update position-specific rating
        if position:
            pos_key = (player_id, position)
            pos_rating = self.player_position_ratings.get(pos_key, current_rating)
            pos_rating = pos_rating + rating_change
            self.player_position_ratings[pos_key] = pos_rating
        
        # Update matchup-specific rating
        if opponent_team_id:
            matchup_key = (player_id, opponent_team_id)
            matchup_rating = self.player_matchup_ratings.get(matchup_key, current_rating)
            matchup_rating = matchup_rating + rating_change
            self.player_matchup_ratings[matchup_key] = matchup_rating
        
        # Track history
        if game_date:
            if player_id not in self.rating_history:
                self.rating_history[player_id] = []
            self.rating_history[player_id].append({
                'date': game_date.isoformat(),
                'rating': new_rating,
                'game_id': game_id,
                'actual_points': actual_points,
                'expected_points': expected_points
            })
        
        # Save after update
        self._save_ratings()
        
        return new_rating
    
    def update_team_rating(
        self,
        team_id: int,
        opponent_team_id: int,
        team_score: int,
        opponent_score: int,
        game_date: Optional[date] = None,
        game_id: Optional[str] = None
    ) -> float:
        """
        Update team Elo rating based on game result.
        
        Args:
            team_id: Team ID
            opponent_team_id: Opponent team ID
            team_score: Team's score
            opponent_score: Opponent's score
            game_date: Game date
            game_id: Game ID
            
        Returns:
            New team rating
        """
        current_rating = self.get_team_rating(team_id)
        opponent_rating = self.get_team_rating(opponent_team_id)
        
        # Calculate expected result
        expected_result = self.expected_performance(current_rating, opponent_rating)
        
        # Actual result (1 = win, 0 = loss, 0.5 = tie - rare in NBA)
        if team_score > opponent_score:
            actual_result = 1.0
        elif team_score < opponent_score:
            actual_result = 0.0
        else:
            actual_result = 0.5  # Tie (overtime, rare)
        
        # Calculate rating change
        k_factor = self.calculate_k_factor(current_rating)
        rating_change = k_factor * (actual_result - expected_result)
        
        # Update rating
        new_rating = current_rating + rating_change
        self.team_ratings[team_id] = new_rating
        
        # Save after update
        self._save_ratings()
        
        return new_rating
    
    def get_player_rating_trend(self, player_id: int, last_n_games: int = 10) -> Dict:
        """
        Get player rating trend over recent games.
        
        Returns:
            Dict with trend info (current, recent_avg, trend_direction, etc.)
        """
        if player_id not in self.rating_history or len(self.rating_history[player_id]) == 0:
            return {
                'current_rating': self.get_player_rating(player_id),
                'recent_avg': self.get_player_rating(player_id),
                'trend': 'stable',
                'games_played': 0
            }
        
        history = self.rating_history[player_id][-last_n_games:]
        ratings = [h['rating'] for h in history]
        
        current = ratings[-1] if ratings else self.get_player_rating(player_id)
        recent_avg = np.mean(ratings) if ratings else current
        
        # Determine trend
        if len(ratings) >= 3:
            recent_3 = np.mean(ratings[-3:])
            previous_3 = np.mean(ratings[-6:-3]) if len(ratings) >= 6 else recent_3
            diff = recent_3 - previous_3
            
            if diff > 20:
                trend = 'improving'
            elif diff < -20:
                trend = 'declining'
            else:
                trend = 'stable'
        else:
            trend = 'stable'
        
        return {
            'current_rating': float(current),
            'recent_avg': float(recent_avg),
            'trend': trend,
            'games_played': len(ratings),
            'rating_change_recent': float(ratings[-1] - ratings[0]) if len(ratings) > 1 else 0.0
        }
    
    def bulk_update_from_game_log(
        self,
        player_id: int,
        game_log: list,
        projections: Optional[list] = None
    ):
        """
        Bulk update player ratings from game log.
        
        Args:
            player_id: Player ID
            game_log: List of game dicts (most recent first)
            projections: Optional list of expected points for each game
        """
        for i, game in enumerate(game_log):
            actual_points = float(game.get('points', 0) or 0)
            
            # Get expected points (from projection if available, otherwise use average)
            if projections and i < len(projections):
                expected_points = projections[i]
            else:
                # Use average of recent games as expectation
                if i < len(game_log) - 1:
                    recent_games = game_log[i+1:i+11]
                    if recent_games:
                        expected_points = np.mean([float(g.get('points', 0) or 0) for g in recent_games])
                    else:
                        expected_points = 15.0
                else:
                    expected_points = 15.0
            
            # Get opponent info
            matchup = game.get('matchup', '')
            opponent_team_id = game.get('opponent_team_id')
            
            # Get position
            position = game.get('position')
            
            # Get game date
            game_date_str = game.get('game_date') or game.get('date')
            game_date = None
            if game_date_str:
                try:
                    from datetime import datetime
                    game_date = datetime.strptime(game_date_str, '%Y-%m-%d').date()
                except:
                    pass
            
            game_id = game.get('game_id')
            
            # Update rating
            self.update_player_rating(
                player_id=player_id,
                actual_points=actual_points,
                expected_points=expected_points,
                opponent_team_id=opponent_team_id,
                position=position,
                game_date=game_date,
                game_id=game_id
            )
    
    def get_rating_advantage(self, player_id: int, opponent_team_id: int) -> float:
        """
        Calculate rating advantage for a player against a specific opponent.
        
        Returns:
            Rating difference (positive = advantage, negative = disadvantage)
        """
        player_rating = self.get_player_rating(player_id)
        team_rating = self.get_team_rating(opponent_team_id)
        matchup_rating = self.get_player_matchup_rating(player_id, opponent_team_id)
        
        # Weighted average: 60% matchup-specific, 40% general
        effective_opponent_rating = 0.6 * matchup_rating + 0.4 * team_rating
        
        return player_rating - effective_opponent_rating

