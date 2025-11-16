"""
Matchup Analyzer
Analyzes player vs opponent matchup history and tendencies
"""

from typing import Dict, List, Optional
from dataclasses import dataclass
import numpy as np


@dataclass
class MatchupHistory:
    """
    Historical performance vs specific opponent
    """
    games_played: int
    avg_points: float
    avg_assists: float
    avg_rebounds: float
    last_5_games: List[Dict]  # Recent games vs this opponent
    performance_vs_league_avg: float  # % difference from normal
    
    
@dataclass
class MinutesVolatility:
    """
    Analysis of minutes volatility factors
    """
    expected_minutes: float
    floor_minutes: float  # Worst case (injury/blowout)
    ceiling_minutes: float  # Best case (overtime/close game)
    volatility_factors: List[Dict]
    confidence: str  # "High", "Medium", "Low"


class MatchupAnalyzer:
    """
    Analyzes matchups and predicts minutes volatility
    """
    
    def __init__(self):
        pass
    
    def analyze_vs_opponent(
        self,
        player_id: int,
        opponent_team_name: str,
        game_log: List[Dict]
    ) -> Optional[MatchupHistory]:
        """
        Analyze player's historical performance vs specific opponent
        
        This is a key differentiator - most sites don't show this!
        Example: "LeBron averages 28 PPG overall, but only 22 vs Celtics"
        
        Args:
            player_id: Player ID
            opponent_team_name: Opponent team name (e.g., "GSW", "BOS")
            game_log: List of game dictionaries with 'opponent_team' field
        """
        if not game_log or not opponent_team_name:
            return None
        
        # Normalize opponent team name (handle variations like "GSW", "Golden State Warriors")
        opponent_normalized = opponent_team_name.upper().strip()
        if len(opponent_normalized) > 3:
            # Try to extract abbreviation from full name
            # This is a simplified approach - in production, use a team name mapping
            opponent_normalized = opponent_normalized[:3]
        
        # Filter games vs this opponent
        games_vs_opponent = []
        for game in game_log:
            game_opponent = game.get('opponent_team', '')
            if not game_opponent:
                # Try to extract from matchup string
                matchup_str = game.get('matchup', '')
                if ' vs. ' in matchup_str or ' @ ' in matchup_str:
                    parts = matchup_str.split(' vs. ') if ' vs. ' in matchup_str else matchup_str.split(' @ ')
                    if len(parts) == 2:
                        game_opponent = parts[1].strip()
            
            if game_opponent:
                game_opponent_normalized = game_opponent.upper().strip()
                if len(game_opponent_normalized) > 3:
                    game_opponent_normalized = game_opponent_normalized[:3]
                
                # Match by abbreviation or substring
                if opponent_normalized in game_opponent_normalized or game_opponent_normalized in opponent_normalized:
                    games_vs_opponent.append(game)
        
        if len(games_vs_opponent) < 2:  # Need at least 2 games for meaningful analysis
            return None
        
        # Calculate averages vs this opponent
        points_list = [float(g.get('points', 0) or 0) for g in games_vs_opponent]
        assists_list = [float(g.get('assists', 0) or 0) for g in games_vs_opponent]
        rebounds_list = [float(g.get('rebounds', 0) or 0) for g in games_vs_opponent]
        
        avg_points = np.mean(points_list) if points_list else 0.0
        avg_assists = np.mean(assists_list) if assists_list else 0.0
        avg_rebounds = np.mean(rebounds_list) if rebounds_list else 0.0
        
        # Get last 5 games vs opponent (most recent)
        last_5_games = games_vs_opponent[:5]
        
        # Calculate performance vs league average (simplified - would need overall averages)
        # For now, use a placeholder
        performance_vs_league_avg = 0.0  # Would need player's overall average to compare
        
        return MatchupHistory(
            games_played=len(games_vs_opponent),
            avg_points=round(avg_points, 1),
            avg_assists=round(avg_assists, 1),
            avg_rebounds=round(avg_rebounds, 1),
            last_5_games=last_5_games,
            performance_vs_league_avg=performance_vs_league_avg
        )
    
    def predict_minutes_volatility(
        self,
        player_stats: Dict,
        game_context: Dict,
        injury_status: Optional[str] = None
    ) -> MinutesVolatility:
        """
        Predict if player will get more/less minutes than usual
        
        Key factors:
        - Teammate injuries (more minutes)
        - Back-to-back games (fewer minutes / load management)
        - Blowout risk (fewer minutes in garbage time)
        - Close game expected (full minutes)
        - Player's injury status (limited minutes)
        """
        base_minutes = player_stats.get('avg_minutes', 30.0)
        volatility_factors = []
        
        # Factor 1: Injury Status
        if injury_status:
            if injury_status == 'Questionable':
                floor_minutes = base_minutes * 0.70  # May play limited
                ceiling_minutes = base_minutes * 0.95
                volatility_factors.append({
                    'factor': 'Injury Status',
                    'impact': 'Negative',
                    'description': f'{injury_status} - may play limited minutes',
                    'minutes_impact': -0.15
                })
            elif injury_status == 'Doubtful':
                floor_minutes = base_minutes * 0.40
                ceiling_minutes = base_minutes * 0.70
                volatility_factors.append({
                    'factor': 'Injury Status',
                    'impact': 'Very Negative',
                    'description': f'{injury_status} - likely limited or DNP',
                    'minutes_impact': -0.50
                })
            else:
                floor_minutes = base_minutes * 0.85
                ceiling_minutes = base_minutes * 1.10
        else:
            floor_minutes = base_minutes * 0.85
            ceiling_minutes = base_minutes * 1.10
        
        # Factor 2: Back-to-back games
        days_rest = game_context.get('days_rest', 2)
        if days_rest == 0:
            floor_minutes *= 0.92
            ceiling_minutes *= 0.98
            volatility_factors.append({
                'factor': 'Back-to-Back',
                'impact': 'Negative',
                'description': 'Second game of back-to-back - possible rest',
                'minutes_impact': -0.05
            })
        
        # Factor 3: Teammate injuries (MORE minutes)
        key_teammate_out = game_context.get('key_teammate_out', False)
        if key_teammate_out:
            floor_minutes *= 1.05
            ceiling_minutes *= 1.15
            volatility_factors.append({
                'factor': 'Teammate Injury',
                'impact': 'Positive',
                'description': 'Key teammate out - increased usage expected',
                'minutes_impact': +0.10
            })
        
        # Factor 4: Blowout risk
        blowout_probability = game_context.get('blowout_probability', 0.0)
        if blowout_probability > 0.5:
            floor_minutes *= 0.85  # May sit 4th quarter
            volatility_factors.append({
                'factor': 'Blowout Risk',
                'impact': 'Negative (Floor)',
                'description': f'{int(blowout_probability*100)}% chance of blowout - may sit 4th',
                'minutes_impact': -0.15
            })
        
        # Factor 5: Close game expected (full minutes)
        if blowout_probability < 0.2:
            ceiling_minutes *= 1.08  # May play extra in close game
            volatility_factors.append({
                'factor': 'Close Game',
                'impact': 'Positive (Ceiling)',
                'description': 'Competitive game expected - full minutes likely',
                'minutes_impact': +0.05
            })
        
        # Calculate expected minutes (weighted)
        expected_minutes = (floor_minutes * 0.25) + (base_minutes * 0.50) + (ceiling_minutes * 0.25)
        
        # Determine confidence
        minutes_range = ceiling_minutes - floor_minutes
        if minutes_range < 5:
            confidence = "High"
        elif minutes_range < 10:
            confidence = "Medium"
        else:
            confidence = "Low"
        
        return MinutesVolatility(
            expected_minutes=round(expected_minutes, 1),
            floor_minutes=round(floor_minutes, 1),
            ceiling_minutes=round(ceiling_minutes, 1),
            volatility_factors=volatility_factors,
            confidence=confidence
        )
    
    def calculate_blowout_probability(
        self,
        home_team_id: int,
        away_team_id: int,
        team_stats: Dict
    ) -> float:
        """
        Estimate probability of blowout (15+ point margin)
        
        Factors:
        - Win/loss records
        - Recent form
        - Injuries to key players
        - Historical matchups
        """
        # TODO: Implement with real team stats
        # For now, return medium probability
        return 0.25
    
    def get_position_specific_defense(
        self,
        opponent_team_id: int,
        position: str
    ) -> Dict:
        """
        Get how opponent defends vs specific position
        
        Example: 
        - Celtics might be good overall defense (110.0 rating)
        - But weak vs Centers (118.0 vs C)
        - Strong vs Point Guards (105.0 vs PG)
        
        This is HUGE for projections!
        """
        # Position mapping
        position_map = {
            'Guard': 'PG',  # Simplified
            'Forward': 'SF',
            'Center': 'C'
        }
        
        pos_abbr = position_map.get(position, 'SF')
        
        # TODO: Get real data from NBA stats API
        # For now, return estimated based on team
        
        # Estimated position-specific defensive ratings
        # Lower = better defense vs that position
        position_defense = {
            1610612738: {'PG': 108.0, 'SG': 109.5, 'SF': 107.8, 'PF': 110.2, 'C': 106.5},  # Celtics (good overall)
            1610612751: {'PG': 116.0, 'SG': 115.5, 'SF': 114.8, 'PF': 116.2, 'C': 117.5},  # Nets (weak)
            1610612747: {'PG': 113.0, 'SG': 114.5, 'SF': 112.8, 'PF': 113.2, 'C': 115.5},  # Lakers (below avg)
        }
        
        team_def = position_defense.get(opponent_team_id, {
            'PG': 112.0, 'SG': 112.0, 'SF': 112.0, 'PF': 112.0, 'C': 112.0
        })
        
        rating = team_def.get(pos_abbr, 112.0)
        
        # Calculate rank (1-30, lower is better defense)
        # Simplified: convert rating to rank
        if rating < 108:
            rank = 5  # Top 5 defense vs this position
        elif rating < 110:
            rank = 10
        elif rating < 112:
            rank = 15
        elif rating < 114:
            rank = 20
        else:
            rank = 25  # Weak defense vs this position
        
        return {
            'position': pos_abbr,
            'defensive_rating': rating,
            'rank_vs_position': rank,
            'description': self._get_defense_description(rank)
        }
    
    def _get_defense_description(self, rank: int) -> str:
        """Get human-readable description of defensive ranking"""
        if rank <= 5:
            return "Elite defense vs this position (Top 5)"
        elif rank <= 10:
            return "Strong defense vs this position (Top 10)"
        elif rank <= 15:
            return "Average defense vs this position"
        elif rank <= 20:
            return "Below average defense vs this position"
        else:
            return "Weak defense vs this position (Bottom 10)"


# Example usage
if __name__ == "__main__":
    analyzer = MatchupAnalyzer()
    
    # Test minutes volatility
    player_stats = {'avg_minutes': 35.0}
    game_context = {
        'days_rest': 0,
        'key_teammate_out': True,
        'blowout_probability': 0.15
    }
    
    volatility = analyzer.predict_minutes_volatility(
        player_stats,
        game_context,
        injury_status='Questionable'
    )
    
    print(f"\nMinutes Volatility Analysis:")
    print(f"Expected: {volatility.expected_minutes} min")
    print(f"Range: {volatility.floor_minutes} - {volatility.ceiling_minutes}")
    print(f"Confidence: {volatility.confidence}")
    print(f"\nFactors:")
    for factor in volatility.volatility_factors:
        print(f"  • {factor['factor']}: {factor['description']}")

