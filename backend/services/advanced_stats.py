"""
Advanced NBA Statistics Service
Calculates and manages advanced metrics like PER, TS%, Usage Rate, etc.
"""

from typing import Dict, List, Optional
from dataclasses import dataclass
import numpy as np


@dataclass
class AdvancedPlayerStats:
    """
    Advanced statistics for a player
    Based on Basketball-Reference and NBA.com methodology
    """
    # Efficiency Metrics
    per: float  # Player Efficiency Rating (league avg = 15.0)
    ts_pct: float  # True Shooting % (accounts for 3PT and FT)
    efg_pct: float  # Effective Field Goal % (weights 3PT more)
    
    # Usage & Opportunity
    usage_rate: float  # % of team possessions used (15-35% typical)
    assist_rate: float  # % of teammate FGs assisted
    rebound_rate: float  # % of available rebounds grabbed
    
    # Impact Metrics
    plus_minus: float  # Season +/-
    bpm: float  # Box Plus/Minus (0 = average, 5+ = All-Star)
    pie: float  # Player Impact Estimate (10% = average)
    
    # Consistency
    coefficient_of_variation: float  # std/mean (lower = more consistent)
    consistency_rating: str  # "High", "Medium", "Low"
    
    # Pace-Adjusted
    points_per_100: float  # Points per 100 possessions
    assists_per_100: float
    rebounds_per_100: float


@dataclass
class OutcomeRange:
    """
    Range of possible outcomes for a projection
    """
    median: float  # 50th percentile (most likely)
    floor: float  # 10th percentile (bad game)
    ceiling: float  # 90th percentile (great game)
    std_dev: float  # Standard deviation
    confidence_interval_low: float  # 25th percentile
    confidence_interval_high: float  # 75th percentile
    consistency_rating: str  # "High", "Medium", "Low"


class AdvancedStatsCalculator:
    """
    Calculates advanced NBA statistics
    """
    
    def __init__(self):
        self.league_avg_pace = 100.0  # League average pace
        self.league_avg_per = 15.0  # PER is scaled to 15.0 average
    
    def calculate_true_shooting_pct(
        self,
        points: float,
        fga: float,  # Field goal attempts
        fta: float   # Free throw attempts
    ) -> float:
        """
        True Shooting % = Points / (2 × (FGA + 0.44 × FTA))
        
        Why 0.44? It accounts for And-1s and technical FTs
        Average TS% in NBA is ~56-57%
        """
        if fga + (0.44 * fta) == 0:
            return 0.0
        
        ts_pct = points / (2 * (fga + 0.44 * fta))
        return round(ts_pct * 100, 1)
    
    def calculate_effective_fg_pct(
        self,
        fg: float,   # Field goals made
        fg3: float,  # 3-pointers made
        fga: float   # Field goal attempts
    ) -> float:
        """
        eFG% = (FG + 0.5 × 3P) / FGA
        
        Adjusts for the fact that 3PT = 1.5x a 2PT
        League average ~53-54%
        """
        if fga == 0:
            return 0.0
        
        efg_pct = (fg + 0.5 * fg3) / fga
        return round(efg_pct * 100, 1)
    
    def calculate_usage_rate(
        self,
        fga: float,  # Field goal attempts
        fta: float,  # Free throw attempts
        tov: float,  # Turnovers
        minutes: float,
        team_minutes: float,
        team_fga: float,
        team_fta: float,
        team_tov: float
    ) -> float:
        """
        USG% = 100 × ((FGA + 0.44 × FTA + TOV) × (Tm MP / 5)) / 
                     (MP × (Tm FGA + 0.44 × Tm FTA + Tm TOV))
        
        Estimates % of team possessions "used" by player
        - 15-20%: Role player
        - 20-25%: Rotation player
        - 25-30%: Key player
        - 30%+: Star/primary option
        """
        if minutes == 0:
            return 0.0
        
        player_possessions = fga + (0.44 * fta) + tov
        team_possessions = team_fga + (0.44 * team_fta) + team_tov
        
        usg = 100 * ((player_possessions * (team_minutes / 5)) / 
                     (minutes * team_possessions))
        
        return round(usg, 1)
    
    def calculate_per(
        self,
        stats: Dict[str, float],
        league_stats: Dict[str, float]
    ) -> float:
        """
        Simplified PER calculation
        Full formula is complex - this is an approximation
        
        PER Components:
        - Positive: Points, rebounds, assists, steals, blocks, FG made
        - Negative: FG missed, FT missed, turnovers, fouls
        - Adjusted for pace and league averages
        
        Scale: 15.0 = league average
        - 20+: All-Star level
        - 25+: MVP candidate
        - 30+: Historic season
        """
        # Simplified PER formula (not 100% accurate but close)
        per = (
            stats['points'] * 1.0 +
            stats['rebounds'] * 0.7 +
            stats['assists'] * 0.7 +
            stats['steals'] * 1.0 +
            stats['blocks'] * 1.0 +
            stats['fg_made'] * 0.3 -
            stats['fg_missed'] * 0.4 -
            stats['ft_missed'] * 0.3 -
            stats['turnovers'] * 1.0
        ) / stats['minutes'] * 30  # Per 30 minutes
        
        # Adjust for pace (not fully implemented here)
        per = per * (self.league_avg_pace / 100)
        
        return round(per, 1)
    
    def calculate_outcome_range(
        self,
        recent_games: List[float],
        median: float
    ) -> OutcomeRange:
        """
        Calculate floor, ceiling, and confidence intervals
        Based on recent game variance
        """
        if not recent_games or len(recent_games) < 3:
            # Not enough data - use wide range
            return OutcomeRange(
                median=median,
                floor=median * 0.7,
                ceiling=median * 1.3,
                std_dev=median * 0.15,
                confidence_interval_low=median * 0.85,
                confidence_interval_high=median * 1.15,
                consistency_rating="Unknown"
            )
        
        # Ensure we have a list of numbers (not dicts)
        recent_values = []
        for item in recent_games:
            if isinstance(item, (int, float)):
                recent_values.append(float(item))
            elif isinstance(item, dict):
                # Skip dicts - should have been extracted already
                continue
        
        if len(recent_values) < 3:
            # Fallback if not enough numeric values
            return OutcomeRange(
                median=median,
                floor=median * 0.7,
                ceiling=median * 1.3,
                std_dev=median * 0.15,
                confidence_interval_low=median * 0.85,
                confidence_interval_high=median * 1.15,
                consistency_rating="Unknown",
                coefficient_of_variation=0.15
            )
        
        # Convert to numpy array for percentile calculations
        recent_array = np.array(recent_values, dtype=float)
        floor_percentile = float(np.percentile(recent_array, 10))
        ceiling_percentile = float(np.percentile(recent_array, 90))
        ci_low = float(np.percentile(recent_array, 25))
        ci_high = float(np.percentile(recent_array, 75))
        std_dev = float(np.std(recent_array))
        
        # Calculate coefficient of variation (consistency)
        mean = float(np.mean(recent_array))
        cv = std_dev / mean if mean > 0 else 0
        
        # Ensure floor <= median <= ceiling
        # Use percentile-based floor/ceiling but adjust to respect median
        # If percentile-based values don't respect median, use median-based calculation
        
        # Floor calculation: must be <= median
        if floor_percentile > median:
            # Floor percentile is higher than median - use median-based calculation
            floor = median * 0.7  # 30% below median
        else:
            # Use percentile-based floor (it's already <= median)
            # But ensure it's not too close to median (at least 5% below)
            floor = min(floor_percentile, median * 0.95)
        
        # Ceiling calculation: must be >= median
        if ceiling_percentile < median:
            # Ceiling percentile is lower than median - use median-based calculation
            ceiling = median * 1.3  # 30% above median
        else:
            # Use percentile-based ceiling (it's already >= median)
            # But ensure it's not too close to median (at least 5% above)
            ceiling = max(ceiling_percentile, median * 1.05)
        
        # Final safety check: ensure floor <= median <= ceiling
        floor = min(floor, median - 0.1)  # Floor must be strictly less than median
        ceiling = max(ceiling, median + 0.1)  # Ceiling must be strictly greater than median
        
        if cv < 0.15:
            consistency = "High"
        elif cv < 0.25:
            consistency = "Medium"
        else:
            consistency = "Low"
        
        return OutcomeRange(
            median=median,
            floor=round(floor, 1),
            ceiling=round(ceiling, 1),
            std_dev=round(std_dev, 1),
            confidence_interval_low=round(min(ci_low, median * 0.95), 1),  # Ensure CI respects median
            confidence_interval_high=round(max(ci_high, median * 1.05), 1),
            consistency_rating=consistency
        )
    
    def calculate_pace_adjusted_stats(
        self,
        raw_stats: Dict[str, float],
        minutes: float,
        team_pace: float
    ) -> Dict[str, float]:
        """
        Adjust stats to per-100-possessions basis
        Allows comparison across different pace teams
        
        Formula: Stat × (100 / Pace) × (48 / Minutes)
        """
        if minutes == 0 or team_pace == 0:
            return {
                'points_per_100': 0,
                'assists_per_100': 0,
                'rebounds_per_100': 0
            }
        
        # Possessions per minute
        possessions_per_min = team_pace / 48
        player_possessions = possessions_per_min * minutes
        
        # Per 100 possessions
        multiplier = 100 / player_possessions if player_possessions > 0 else 0
        
        return {
            'points_per_100': round(raw_stats['points'] * multiplier, 1),
            'assists_per_100': round(raw_stats['assists'] * multiplier, 1),
            'rebounds_per_100': round(raw_stats['rebounds'] * multiplier, 1)
        }
    
    def calculate_consistency_score(
        self,
        recent_games: List[float]
    ) -> Dict[str, any]:
        """
        Analyze player's consistency
        Returns rating and explanation
        """
        if not recent_games or len(recent_games) < 3:
            return {
                'rating': 'Unknown',
                'score': 0,
                'explanation': 'Not enough data'
            }
        
        mean = np.mean(recent_games)
        std = np.std(recent_games)
        cv = std / mean if mean > 0 else 0
        
        # Score: 0-100 (100 = most consistent)
        consistency_score = max(0, 100 * (1 - cv))
        
        if cv < 0.15:
            rating = "High"
            explanation = "Very consistent - reliable for cash games"
        elif cv < 0.25:
            rating = "Medium"
            explanation = "Moderately consistent - some variance expected"
        else:
            rating = "Low"
            explanation = "Highly volatile - boom/bust candidate for GPP"
        
        return {
            'rating': rating,
            'score': round(consistency_score, 0),
            'explanation': explanation,
            'cv': round(cv, 3)
        }


# Example usage and educational content
ADVANCED_STATS_EXPLANATIONS = {
    'usage_rate': {
        'title': 'Usage Rate (USG%)',
        'definition': 'Percentage of team possessions "used" by a player while on court',
        'formula': 'USG% = (Player Possessions / Team Possessions) × 100',
        'what_counts': [
            'Field goal attempt = 1 possession used',
            'Free throw trip = 0.44 possessions',
            'Turnover = 1 possession used'
        ],
        'interpretation': {
            '15-20%': 'Role player - limited touches',
            '20-25%': 'Rotation player - regular involvement',
            '25-30%': 'Key player - significant role',
            '30%+': 'Star/primary option - ball in hands'
        },
        'why_it_matters': 'Higher usage = more scoring opportunities. If a teammate is out, usage rate typically increases.',
        'example': 'LeBron James: 31.2% USG → He uses nearly 1/3 of possessions when on court'
    },
    
    'true_shooting': {
        'title': 'True Shooting % (TS%)',
        'definition': 'Shooting efficiency that accounts for 2PT, 3PT, and FT',
        'formula': 'TS% = Points / (2 × (FGA + 0.44 × FTA))',
        'why_better_than_fg_pct': [
            'Weights 3-pointers correctly (worth 1.5x a 2PT)',
            'Includes free throw efficiency',
            'Single number for overall shooting'
        ],
        'interpretation': {
            '< 50%': 'Poor efficiency',
            '50-55%': 'Below average',
            '55-60%': 'Average to above average',
            '60%+': 'Elite efficiency'
        },
        'why_it_matters': '28 PPG on 55% TS is more valuable than 28 PPG on 48% TS',
        'example': 'Stephen Curry: 62% TS → Elite scorer (3PT + FT boost his efficiency)'
    },
    
    'per': {
        'title': 'Player Efficiency Rating (PER)',
        'definition': 'All-in-one metric summarizing per-minute productivity',
        'scale': 'Scaled so league average = 15.0',
        'interpretation': {
            '< 10': 'Below NBA level',
            '10-15': 'Rotation player',
            '15-20': 'Solid starter',
            '20-25': 'All-Star',
            '25-30': 'MVP candidate',
            '30+': 'Historic season'
        },
        'components': [
            'Positive: Points, rebounds, assists, steals, blocks',
            'Negative: Missed shots, turnovers, fouls',
            'Adjusted: For pace and league averages'
        ],
        'why_it_matters': 'Quick overall assessment of player impact',
        'example': 'Nikola Jokic: 31.8 PER → Historic MVP-level season'
    },
    
    'floor_ceiling': {
        'title': 'Floor vs Ceiling',
        'definition': 'Range of likely outcomes for a player',
        'floor': '10th percentile - bad game scenario',
        'median': '50th percentile - most likely outcome',
        'ceiling': '90th percentile - great game scenario',
        'consistency': 'Narrow range = consistent, wide range = volatile',
        'strategy': {
            'cash_games': 'Target high-floor players (consistent)',
            'tournaments': 'Target high-ceiling players (upside)'
        },
        'example': [
            'Draymond Green: 8-12-15 (narrow range, high floor)',
            'Jordan Poole: 10-20-35 (wide range, low floor, high ceiling)'
        ]
    }
}

