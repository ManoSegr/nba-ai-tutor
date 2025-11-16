"""
NBA Probability Engine
Calculates probability of player props based on multiple factors
"""

import numpy as np
from typing import Dict, List, Tuple
from dataclasses import dataclass
from enum import Enum

class StatType(Enum):
    POINTS = "points"
    ASSISTS = "assists"
    REBOUNDS = "rebounds"
    THREE_POINTERS = "three_pointers"
    STEALS = "steals"
    BLOCKS = "blocks"

class FactorType(Enum):
    PACE = "pace"
    MATCHUP = "matchup"
    FATIGUE = "fatigue"
    FORM = "form"
    HOME_AWAY = "home_away"
    INJURY = "injury"

@dataclass
class Factor:
    """Represents a factor that influences a projection"""
    type: FactorType
    impact: float  # -1.0 to 1.0
    description: str
    confidence: float  # 0.0 to 1.0

@dataclass
class PlayerStats:
    """Recent player statistics"""
    ppg: float
    apg: float
    rpg: float
    recent_games: List[float]  # Last 5-10 games for the stat
    season_avg: float
    vs_opponent_avg: float | None = None

@dataclass
class GameContext:
    """Context about the upcoming game"""
    pace_projected: float  # Possessions per game
    days_rest: int
    home_game: bool
    opponent_defensive_rating: float
    opponent_rank_vs_position: int  # 1-30

class ProbabilityEngine:
    """
    Core engine for calculating probabilities
    Uses weighted factor analysis and statistical modeling
    """
    
    def __init__(self):
        # Base weights for different factors
        self.factor_weights = {
            FactorType.FORM: 0.30,
            FactorType.MATCHUP: 0.25,
            FactorType.PACE: 0.20,
            FactorType.FATIGUE: 0.15,
            FactorType.HOME_AWAY: 0.07,
            FactorType.INJURY: 0.03,
        }
    
    def calculate_probability(
        self,
        stat_type: StatType,
        line: float,
        player_stats: PlayerStats,
        game_context: GameContext
    ) -> Tuple[float, List[Factor]]:
        """
        Calculate probability of going over a given line
        
        Returns:
            - probability (0-100)
            - list of contributing factors
        """
        
        # Step 1: Calculate baseline probability from player stats
        baseline_prob = self._calculate_baseline(
            line, 
            player_stats.recent_games,
            player_stats.season_avg
        )
        
        # Step 2: Analyze factors
        factors = self._analyze_factors(player_stats, game_context, stat_type)
        
        # Step 3: Apply weighted adjustments
        adjusted_prob = self._apply_factor_adjustments(baseline_prob, factors)
        
        # Step 4: Normalize to 0-100 range
        final_prob = np.clip(adjusted_prob, 5, 95)
        
        return round(final_prob, 1), factors
    
    def _calculate_baseline(
        self,
        line: float,
        recent_games: List[float],
        season_avg: float
    ) -> float:
        """
        Calculate baseline probability using historical performance
        """
        if not recent_games:
            # Fallback to simple comparison
            return 50 + (season_avg - line) * 3
        
        # Calculate how often player has exceeded line in recent games
        games_over = sum(1 for game in recent_games if game > line)
        hit_rate = games_over / len(recent_games)
        
        # Weight recent performance more than season average
        recent_avg = np.mean(recent_games)
        weighted_avg = (recent_avg * 0.7) + (season_avg * 0.3)
        
        # Calculate standard deviation
        std = np.std(recent_games) if len(recent_games) > 1 else 5.0
        
        # Z-score based probability
        z_score = (weighted_avg - line) / (std + 0.1)  # +0.1 to avoid division by zero
        
        # Convert z-score to probability (using normal distribution approximation)
        prob = 50 + (z_score * 15)  # Scaled for 0-100 range
        
        # Blend with hit rate
        blended_prob = (prob * 0.6) + (hit_rate * 100 * 0.4)
        
        return blended_prob
    
    def _analyze_factors(
        self,
        player_stats: PlayerStats,
        game_context: GameContext,
        stat_type: StatType
    ) -> List[Factor]:
        """
        Analyze all relevant factors that could impact the projection
        """
        factors = []
        
        # 1. PACE FACTOR
        pace_impact = self._calculate_pace_impact(game_context.pace_projected, stat_type)
        if abs(pace_impact) > 0.1:
            factors.append(Factor(
                type=FactorType.PACE,
                impact=pace_impact,
                description=self._get_pace_description(pace_impact, game_context.pace_projected),
                confidence=0.85
            ))
        
        # 2. MATCHUP FACTOR
        matchup_impact = self._calculate_matchup_impact(
            game_context.opponent_defensive_rating,
            game_context.opponent_rank_vs_position
        )
        if abs(matchup_impact) > 0.1:
            factors.append(Factor(
                type=FactorType.MATCHUP,
                impact=matchup_impact,
                description=self._get_matchup_description(matchup_impact, game_context.opponent_rank_vs_position),
                confidence=0.80
            ))
        
        # 3. FATIGUE FACTOR
        fatigue_impact = self._calculate_fatigue_impact(game_context.days_rest)
        if abs(fatigue_impact) > 0.05:
            factors.append(Factor(
                type=FactorType.FATIGUE,
                impact=fatigue_impact,
                description=self._get_fatigue_description(game_context.days_rest),
                confidence=0.75
            ))
        
        # 4. FORM FACTOR
        form_impact = self._calculate_form_impact(player_stats.recent_games)
        if abs(form_impact) > 0.1:
            factors.append(Factor(
                type=FactorType.FORM,
                impact=form_impact,
                description=self._get_form_description(form_impact),
                confidence=0.90
            ))
        
        # 5. HOME/AWAY FACTOR
        home_impact = 0.15 if game_context.home_game else -0.10
        factors.append(Factor(
            type=FactorType.HOME_AWAY,
            impact=home_impact,
            description="Home court advantage" if game_context.home_game else "Playing on the road",
            confidence=0.70
        ))
        
        return factors
    
    def _apply_factor_adjustments(
        self,
        baseline_prob: float,
        factors: List[Factor]
    ) -> float:
        """
        Apply weighted factor adjustments to baseline probability
        """
        total_adjustment = 0.0
        
        for factor in factors:
            weight = self.factor_weights.get(factor.type, 0.1)
            adjustment = factor.impact * weight * factor.confidence * 100
            total_adjustment += adjustment
        
        return baseline_prob + total_adjustment
    
    # Helper methods for impact calculations
    
    def _calculate_pace_impact(self, pace: float, stat_type: StatType) -> float:
        """Faster pace = more opportunities"""
        avg_pace = 100.0
        pace_diff = (pace - avg_pace) / avg_pace
        
        # Different stats benefit differently from pace
        pace_sensitivity = {
            StatType.POINTS: 0.8,
            StatType.ASSISTS: 0.7,
            StatType.REBOUNDS: 0.6,
            StatType.THREE_POINTERS: 0.7,
            StatType.STEALS: 0.5,
            StatType.BLOCKS: 0.4,
        }
        
        sensitivity = pace_sensitivity.get(stat_type, 0.6)
        return pace_diff * sensitivity
    
    def _calculate_matchup_impact(self, def_rating: float, rank_vs_position: int) -> float:
        """Worse defense = better for offensive stats"""
        # Defensive rating: lower is better defense
        avg_def_rating = 112.0
        
        # Convert rank (1-30) to impact
        rank_impact = (rank_vs_position - 15) / 30  # Normalized -0.5 to 0.5
        
        # Combine rating and rank
        rating_impact = (def_rating - avg_def_rating) / 10
        
        return (rank_impact * 0.6) + (rating_impact * 0.4)
    
    def _calculate_fatigue_impact(self, days_rest: int) -> float:
        """More rest = better performance (up to a point)"""
        if days_rest == 0:  # Back-to-back
            return -0.25
        elif days_rest == 1:
            return -0.05
        elif days_rest == 2:
            return 0.10
        elif days_rest >= 3:
            return 0.20
        return 0.0
    
    def _calculate_form_impact(self, recent_games: List[float]) -> float:
        """Trending up or down"""
        if len(recent_games) < 3:
            return 0.0
        
        # Calculate trend
        x = np.arange(len(recent_games))
        coefficients = np.polyfit(x, recent_games, 1)
        slope = coefficients[0]
        
        # Normalize slope to impact range
        avg_value = np.mean(recent_games)
        trend_impact = (slope / avg_value) * 2  # Scale factor
        
        return np.clip(trend_impact, -0.5, 0.5)
    
    # Description generators
    
    def _get_pace_description(self, impact: float, pace: float) -> str:
        avg_pace = 100.0
        pace_diff = pace - avg_pace
        if impact > 0.2:
            return f"Very fast pace ({pace:.1f} possessions, +{pace_diff:.1f} vs league avg) creates {abs(int(pace_diff * 0.1))} extra scoring opportunities per game"
        elif impact > 0:
            return f"Above-average pace ({pace:.1f} possessions, +{pace_diff:.1f}) favors higher production"
        elif impact < -0.2:
            return f"Slow pace ({pace:.1f} possessions, {pace_diff:.1f}) reduces scoring opportunities by ~{abs(int(pace_diff * 0.1))} per game"
        else:
            return f"Near-average pace ({pace:.1f} possessions) - standard game flow expected"
    
    def _get_matchup_description(self, impact: float, rank: int) -> str:
        if impact > 0.2:
            return f"Opponent ranks #{rank}/30 vs position (bottom tier defense) - highly favorable matchup with increased scoring potential"
        elif impact > 0:
            return f"Opponent ranks #{rank}/30 vs position (below average defense) - favorable matchup conditions"
        elif impact < -0.2:
            return f"Opponent ranks #{rank}/30 vs position (top tier defense) - challenging matchup may limit production"
        else:
            return f"Opponent ranks #{rank}/30 vs position (average defense) - neutral matchup conditions"
    
    def _get_fatigue_description(self, days_rest: int) -> str:
        if days_rest == 0:
            return "Back-to-back game (0 days rest) - fatigue typically reduces performance by 5-10%, especially for older players"
        elif days_rest == 1:
            return "Short rest (1 day) - may impact energy levels, especially late in game"
        elif days_rest == 2:
            return "Standard rest (2 days) - optimal condition for peak performance"
        else:
            return f"Extended rest ({days_rest} days) - fully recovered, though some players may need game rhythm"
    
    def _get_form_description(self, impact: float) -> str:
        if impact > 0.2:
            return "Hot streak detected - recent performance significantly above season average, indicating peak form"
        elif impact > 0:
            return "Positive form trend - performing above average recently, momentum building"
        elif impact < -0.2:
            return "Cold stretch - recent performance below average, may indicate slump or role change"
        else:
            return "Steady form - performing consistently near season averages"


# Example usage
if __name__ == "__main__":
    engine = ProbabilityEngine()
    
    # Example: LeBron James points projection
    player_stats = PlayerStats(
        ppg=25.8,
        apg=7.2,
        rpg=7.5,
        recent_games=[28, 31, 24, 29, 27, 32, 26, 30, 25],
        season_avg=25.8,
        vs_opponent_avg=29.3
    )
    
    game_context = GameContext(
        pace_projected=104.5,
        days_rest=3,
        home_game=True,
        opponent_defensive_rating=116.2,
        opponent_rank_vs_position=28
    )
    
    probability, factors = engine.calculate_probability(
        stat_type=StatType.POINTS,
        line=27.5,
        player_stats=player_stats,
        game_context=game_context
    )
    
    print(f"Probability: {probability}%\n")
    print("Contributing Factors:")
    for factor in factors:
        print(f"  • {factor.type.value}: {factor.description} (impact: {factor.impact:+.2f})")
