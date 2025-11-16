"""
NBA Projection Engine V2
Usage-based projections following industry best practices
Based on RotoGrinders methodology and NBA analytics research
"""

from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
import numpy as np
from scipy import stats as scipy_stats

from services.advanced_stats import AdvancedStatsCalculator, OutcomeRange


@dataclass
class UsageBasedProjection:
    """
    Projection calculated using usage-based formula
    Formula: Minutes × (Pace/48) × Usage% × Points_per_possession
    """
    stat_type: str  # "points", "assists", "rebounds"
    median: float  # Most likely outcome (50th percentile)
    floor: float  # 10th percentile
    ceiling: float  # 90th percentile
    confidence_interval: Tuple[float, float]  # 25th-75th percentile
    
    # Components breakdown (for educational display)
    minutes_projected: float
    pace_projected: float
    usage_rate: float
    efficiency: float  # Points/assists/rebounds per possession used
    
    # Variance info
    std_dev: float
    consistency_rating: str
    coefficient_of_variation: float
    
    # Factors (affect variance, NOT median)
    variance_factors: List[Dict]  # Factors that increase/decrease range


class ProjectionEngineV2:
    """
    Next-generation projection engine
    Uses advanced stats and proper methodology
    """
    
    def __init__(self):
        self.advanced_stats = AdvancedStatsCalculator()
        self.league_avg_pace = 100.0
        
    def calculate_usage_based_projection(
        self,
        player_stats: Dict,
        game_context: Dict,
        stat_type: str = "points"
    ) -> UsageBasedProjection:
        """
        Calculate projection using usage-based formula
        
        This is the CORRECT way (RotoGrinders approved):
        Projection = Minutes × Possessions_per_minute × Usage% × Efficiency
        
        NOT the wrong way we were doing:
        Projection = Average_PPG (which doesn't account for pace/usage changes)
        """
        
        # Step 1: Project minutes
        minutes = self._project_minutes(player_stats, game_context)
        
        # Step 2: Project pace
        pace = self._project_pace(game_context)
        
        # Step 3: Get usage rate (adjusted for teammate injuries)
        base_usage_rate = player_stats.get('usage_rate', 25.0)  # Default 25%
        
        # Adjust usage rate based on teammate injuries
        # If key teammates are out, player gets more possessions
        key_teammate_out = game_context.get('key_teammate_out', False)
        teammates_injured_count = game_context.get('teammates_injured_count', 0)
        
        usage_rate = base_usage_rate
        
        if key_teammate_out:
            # If key teammate is out, increase usage by 8-15% depending on importance
            # More injured teammates = bigger boost
            usage_boost = min(0.15, 0.08 + (teammates_injured_count * 0.03))  # Max +15%
            usage_rate = base_usage_rate * (1 + usage_boost)
            print(f"[USAGE ADJUSTMENT] Key teammate(s) out: +{usage_boost*100:.1f}% usage (from {base_usage_rate:.1f}% to {usage_rate:.1f}%)")
        elif teammates_injured_count > 0:
            # Questionable teammates have smaller impact
            usage_boost = min(0.05, teammates_injured_count * 0.02)  # Max +5%
            usage_rate = base_usage_rate * (1 + usage_boost)
            print(f"[USAGE ADJUSTMENT] Teammate(s) questionable: +{usage_boost*100:.1f}% usage")
        
        # Step 4: Calculate efficiency
        efficiency = self._calculate_efficiency(
            player_stats, 
            game_context, 
            stat_type
        )
        
        # Step 5: Calculate median projection
        possessions_per_minute = pace / 48
        player_possessions = minutes * possessions_per_minute * (usage_rate / 100)
        
        median_projection = player_possessions * efficiency
        
        print(f"[PROJECTION CALC] Minutes: {minutes:.1f}, Pace: {pace:.1f}, Usage: {usage_rate:.1f}%, Efficiency: {efficiency:.3f}")
        print(f"[PROJECTION CALC] Possessions/min: {possessions_per_minute:.3f}, Player possessions: {player_possessions:.2f}")
        print(f"[PROJECTION CALC] Median = {player_possessions:.2f} × {efficiency:.3f} = {median_projection:.2f}")
        
        # Step 6: Calculate variance (floor/ceiling)
        recent_games = player_stats.get('recent_games', [])
        # Extract stat values from game dictionaries if needed
        if recent_games and isinstance(recent_games[0], dict):
            # Extract the stat we're projecting from each game
            stat_key = stat_type.lower()  # 'points', 'assists', 'rebounds'
            recent_values = [
                float(game.get(stat_key, 0) or 0) 
                for game in recent_games 
                if isinstance(game, dict)
            ]
        else:
            # Already a list of floats
            recent_values = [float(x) for x in recent_games if isinstance(x, (int, float))]
        
        outcome_range = self.advanced_stats.calculate_outcome_range(
            recent_values,
            median_projection
        )
        
        # Step 7: Identify variance factors (NOT median adjustments!)
        variance_factors = self._analyze_variance_factors(
            player_stats,
            game_context
        )
        
        return UsageBasedProjection(
            stat_type=stat_type,
            median=round(median_projection, 1),
            floor=outcome_range.floor,
            ceiling=outcome_range.ceiling,
            confidence_interval=(
                outcome_range.confidence_interval_low,
                outcome_range.confidence_interval_high
            ),
            minutes_projected=minutes,
            pace_projected=pace,
            usage_rate=usage_rate,
            efficiency=efficiency,
            std_dev=outcome_range.std_dev,
            consistency_rating=outcome_range.consistency_rating,
            coefficient_of_variation=outcome_range.std_dev / median_projection if median_projection > 0 else 0,
            variance_factors=variance_factors
        )
    
    def _project_minutes(
        self,
        player_stats: Dict,
        game_context: Dict
    ) -> float:
        """
        Project player's minutes for this game
        
        Factors:
        - Season average (baseline)
        - Injury status (may limit minutes)
        - Blowout risk (may reduce minutes)
        - Back-to-back (load management)
        - Teammate injuries (may increase minutes)
        """
        base_minutes = player_stats.get('avg_minutes', 30.0)
        
        # Adjustment 1: Injury
        injury_status = game_context.get('injury_status')
        if injury_status == 'Questionable':
            base_minutes *= 0.85  # -15% minutes if questionable
        elif injury_status == 'Doubtful':
            base_minutes *= 0.50  # -50% if doubtful
        
        # Adjustment 2: Back-to-back
        if game_context.get('days_rest', 2) == 0:
            base_minutes *= 0.95  # -5% on back-to-back
        
        # Adjustment 3: Blowout risk
        blowout_risk = game_context.get('blowout_probability', 0.0)
        if blowout_risk > 0.6:
            base_minutes *= 0.92  # -8% if likely blowout
        
        # Adjustment 4: Teammate out (MORE minutes)
        if game_context.get('key_teammate_out', False):
            base_minutes *= 1.08  # +8% if key player out
        
        return round(base_minutes, 1)
    
    def _project_pace(
        self,
        game_context: Dict
    ) -> float:
        """
        Project game pace (possessions per 48 minutes)
        
        Both teams influence pace:
        - Fast team + Fast team = Very fast game
        - Slow team + Slow team = Very slow game
        - Fast + Slow = Medium pace
        
        Home team has slight edge in controlling pace
        """
        home_pace = game_context.get('home_team_pace', 100.0)
        away_pace = game_context.get('away_team_pace', 100.0)
        
        # Weighted average (home team 52%, away 48%)
        projected_pace = (home_pace * 0.52) + (away_pace * 0.48)
        
        # Adjustments
        # Injuries often slow pace (less transition)
        if game_context.get('total_injuries', 0) >= 3:
            projected_pace *= 0.97
        
        # Close games in 4th quarter slow down
        # But we can't predict this, so skip
        
        return round(projected_pace, 1)
    
    def _calculate_efficiency(
        self,
        player_stats: Dict,
        game_context: Dict,
        stat_type: str
    ) -> float:
        """
        Calculate player's efficiency per possession used
        
        For points: Points per possession (affected by TS%)
        For assists: Assists per possession
        For rebounds: Rebounds per possession
        """
        if stat_type == "points":
            # Points per possession = True Shooting % × 2
            # (each possession attempt is worth ~2 points at 50% TS)
            
            # Use weighted recent form if available (more accurate than season average)
            recent_games = player_stats.get('recent_games', [])
            if recent_games and len(recent_games) >= 3:
                # Calculate weighted average of recent points
                n = min(len(recent_games), 10)  # Use up to 10 games
                decay = 0.85
                weights = np.array([decay ** (n - 1 - i) for i in range(n)])
                weights = weights / weights.sum()
                
                points_values = [float(g.get('points', 0) or 0) for g in recent_games[:n]]
                weighted_ppg = np.average(points_values, weights=weights)
                
                # Calculate weighted efficiency from recent games
                # Get FGA and FTA from recent games
                fga_values = [float(g.get('fg_attempted', 0) or 0) for g in recent_games[:n]]
                fta_values = [float(g.get('ft_attempted', 0) or 0) for g in recent_games[:n]]
                
                if len(fga_values) >= n:
                    weighted_fga = np.average(fga_values, weights=weights)
                    weighted_fta = np.average(fta_values, weights=weights)
                    
                    # Calculate True Shooting % from weighted averages
                    if weighted_fga + (0.44 * weighted_fta) > 0:
                        ts_pct = weighted_ppg / (2 * (weighted_fga + 0.44 * weighted_fta)) * 100
                    else:
                        ts_pct = player_stats.get('true_shooting_pct', 55.0)
                else:
                    ts_pct = player_stats.get('true_shooting_pct', 55.0)
            else:
                # Fallback to season average TS%
                ts_pct = player_stats.get('true_shooting_pct', 55.0)
            
            base_efficiency = (ts_pct / 100) * 2
            
            # Enhanced matchup adjustment (now uses position-specific defense)
            opponent_def_rating = game_context.get('opponent_defensive_rating', game_context.get('opponent_def_rating', 112.0))
            # More granular adjustments based on defensive rating
            if opponent_def_rating > 115:  # Very weak defense
                base_efficiency *= 1.05
            elif opponent_def_rating > 113:  # Weak defense
                base_efficiency *= 1.03
            elif opponent_def_rating < 107:  # Very strong defense
                base_efficiency *= 0.95
            elif opponent_def_rating < 109:  # Strong defense
                base_efficiency *= 0.97
            
            # Matchup history adjustment (if player historically performs better/worse vs this opponent)
            matchup_history = game_context.get('matchup_history')
            if matchup_history and hasattr(matchup_history, 'avg_points') and matchup_history.avg_points > 0:
                # Get player's overall average for comparison
                overall_avg = player_stats.get('season_averages', {}).get('ppg', 0)
                if overall_avg > 0:
                    # If player averages more vs this opponent, boost efficiency
                    # If player averages less vs this opponent, reduce efficiency
                    matchup_factor = matchup_history.avg_points / overall_avg
                    print(f"[MATCHUP ADJUSTMENT] {matchup_history.avg_points:.1f} PPG vs opponent vs {overall_avg:.1f} PPG overall = {matchup_factor:.2f}x factor")
                    
                    # Apply adjustment (cap at ±10%)
                    old_efficiency = base_efficiency
                    if matchup_factor > 1.1:
                        base_efficiency *= 1.10  # Max +10% boost
                        print(f"[MATCHUP ADJUSTMENT] Applying +10% efficiency boost: {old_efficiency:.3f} -> {base_efficiency:.3f}")
                    elif matchup_factor > 1.05:
                        base_efficiency *= 1.05  # +5% boost
                        print(f"[MATCHUP ADJUSTMENT] Applying +5% efficiency boost: {old_efficiency:.3f} -> {base_efficiency:.3f}")
                    elif matchup_factor < 0.90:
                        base_efficiency *= 0.90  # Max -10% reduction
                        print(f"[MATCHUP ADJUSTMENT] Applying -10% efficiency reduction: {old_efficiency:.3f} -> {base_efficiency:.3f}")
                    elif matchup_factor < 0.95:
                        base_efficiency *= 0.95  # -5% reduction
                        print(f"[MATCHUP ADJUSTMENT] Applying -5% efficiency reduction: {old_efficiency:.3f} -> {base_efficiency:.3f}")
                    else:
                        print(f"[MATCHUP ADJUSTMENT] No adjustment needed (factor {matchup_factor:.2f} within normal range)")
            
            # Age curve adjustment (players peak around 26-28, decline after 32-33)
            player_age = game_context.get('player_age')
            if player_age and isinstance(player_age, int):
                age_adjustment = self._calculate_age_adjustment(player_age)
                if age_adjustment != 1.0:
                    base_efficiency *= age_adjustment
                    print(f"[AGE ADJUSTMENT] Age {player_age}: {age_adjustment:.3f}x efficiency multiplier")
            
            return base_efficiency
        
        elif stat_type == "assists":
            # Assists per possession used
            ast_rate = player_stats.get('assist_rate', 20.0) / 100
            # Simplified: ast_rate translates to assists per possession
            return ast_rate * 0.3  # Rough conversion
        
        elif stat_type == "rebounds":
            # Rebounds per possession used
            reb_rate = player_stats.get('rebound_rate', 15.0) / 100
            return reb_rate * 0.5  # Rough conversion
        
        return 1.0  # Fallback
    
    def _calculate_age_adjustment(self, age: int) -> float:
        """
        Calculate efficiency adjustment based on player age
        
        Age curve research shows:
        - Peak performance: 26-28 years old
        - Gradual improvement: 19-25
        - Prime plateau: 26-30
        - Gradual decline: 31-35
        - Steeper decline: 36+
        
        Returns multiplier (1.0 = no adjustment, >1.0 = boost, <1.0 = decline)
        """
        if age is None:
            return 1.0
        
        # Peak at 27 years old
        peak_age = 27
        
        if age < 22:
            # Very young players (rookies/sophomores) - slight penalty
            # They're still developing but have high variance
            return 0.95 + ((age - 19) * 0.02)  # 0.95 at 19, 1.01 at 22
        elif age <= 25:
            # Improving phase (22-25)
            # Linear improvement toward peak
            return 0.98 + ((age - 22) * 0.01)  # 0.98 at 22, 1.01 at 25
        elif age <= 30:
            # Prime plateau (26-30)
            # Peak performance with slight decline after 28
            if age <= 28:
                return 1.00  # Peak
            else:
                # Slight decline from 28-30
                return 1.00 - ((age - 28) * 0.01)  # 1.00 at 28, 0.98 at 30
        elif age <= 35:
            # Gradual decline (31-35)
            # Still productive but declining
            return 0.98 - ((age - 30) * 0.015)  # 0.98 at 30, 0.905 at 35
        else:
            # Steeper decline (36+)
            # Significant drop-off
            base_at_35 = 0.905
            return max(0.75, base_at_35 - ((age - 35) * 0.03))  # Floor at 75% efficiency
    
    def _analyze_variance_factors(
        self,
        player_stats: Dict,
        game_context: Dict
    ) -> List[Dict]:
        """
        Analyze factors that affect floor/ceiling (NOT median)
        
        IMPORTANT: These factors affect VARIANCE, not the median projection
        The median already accounts for pace, matchup, etc.
        
        What increases variance (wider range):
        - Foul trouble risk
        - Blowout risk (may sit 4th quarter)
        - Inconsistent player
        
        What decreases variance (narrower range):
        - Consistent role/minutes
        - Close game expected
        - High-floor player
        """
        factors = []
        
        # Factor 1: Foul Trouble Risk
        if game_context.get('opponent_draws_fouls_high', False):
            factors.append({
                'type': 'Foul Risk',
                'impact': 'Increases floor risk',
                'description': 'Opponent draws fouls at high rate - early exit risk',
                'variance_impact': 1.15  # Widens range by 15%
            })
        
        # Factor 2: Blowout Risk
        blowout_risk = game_context.get('blowout_probability', 0.0)
        if blowout_risk > 0.5:
            factors.append({
                'type': 'Blowout Risk',
                'impact': 'Lowers ceiling',
                'description': f'{int(blowout_risk*100)}% chance of blowout - may sit 4th quarter',
                'variance_impact': 1.10
            })
        
        # Factor 3: Player Consistency
        consistency = player_stats.get('consistency_rating', 'Medium')
        if consistency == 'Low':
            factors.append({
                'type': 'Volatility',
                'impact': 'Wide range',
                'description': 'Highly inconsistent player - boom or bust',
                'variance_impact': 1.25
            })
        
        # Factor 4: Minutes Uncertainty
        if game_context.get('injury_status') == 'Questionable':
            factors.append({
                'type': 'Minutes Risk',
                'impact': 'Floor risk',
                'description': 'May play limited minutes due to injury',
                'variance_impact': 1.20
            })
        
        return factors
    
    def calculate_probability_from_projection(
        self,
        projection: UsageBasedProjection,
        line: float,
        calibration_service=None
    ) -> Tuple[float, str]:
        """
        Calculate probability of going OVER a line
        Uses normal distribution based on median and variance
        
        This is the CORRECT approach:
        P(X > line) where X ~ N(median, std_dev)
        
        NOT what we were doing (adding arbitrary factor adjustments)
        
        Args:
            projection: UsageBasedProjection object
            line: The line to beat
            calibration_service: Optional CalibrationService to apply calibration
        """
        median = projection.median
        std_dev = projection.std_dev
        
        if std_dev == 0:
            # No variance data - use simple comparison
            if median > line:
                raw_prob = 65.0
            elif median == line:
                raw_prob = 50.0
            else:
                raw_prob = 35.0
            
            # Apply calibration if available
            if calibration_service:
                try:
                    calibrated_probability = calibration_service.apply_calibration(
                        probability=raw_prob,
                        stat_type=projection.stat_type.lower()
                    )
                    probability = calibrated_probability
                except Exception as e:
                    probability = raw_prob
            else:
                probability = raw_prob
            
            direction = "over" if probability > 50 else "under"
            return round(probability, 1), direction
        
        # Calculate z-score
        z_score = (median - line) / std_dev
        
        # P(X > line) = 1 - CDF(z)
        raw_probability = (1 - scipy_stats.norm.cdf(z_score)) * 100
        
        # Clip to reasonable range (5-95%)
        raw_probability = np.clip(raw_probability, 5, 95)
        
        # Apply calibration if available
        if calibration_service:
            try:
                calibrated_probability = calibration_service.apply_calibration(
                    probability=raw_probability,
                    stat_type=projection.stat_type.lower()
                )
                probability = calibrated_probability
            except Exception as e:
                # If calibration fails, use raw probability
                print(f"⚠️ Calibration failed: {e}, using raw probability")
                probability = raw_probability
        else:
            probability = raw_probability
        
        # Interpret confidence level
        if probability >= 70:
            confidence = "High confidence"
        elif probability >= 60:
            confidence = "Moderate-high confidence"
        elif probability >= 55:
            confidence = "Slight edge"
        elif probability >= 45:
            confidence = "True toss-up"
        elif probability >= 40:
            confidence = "Slight underdog"
        elif probability >= 30:
            confidence = "Moderate-low probability"
        else:
            confidence = "Low probability"
        
        return round(probability, 1), confidence
    
    def explain_projection(
        self,
        projection: UsageBasedProjection,
        player_name: str
    ) -> Dict:
        """
        Generate educational explanation of how projection was calculated
        """
        return {
            'player': player_name,
            'stat': projection.stat_type.title(),
            'projection_breakdown': {
                'formula': 'Minutes × (Pace/48) × Usage% × Efficiency',
                'minutes': f"{projection.minutes_projected} min",
                'pace': f"{projection.pace_projected} possessions/48min",
                'usage_rate': f"{projection.usage_rate}%",
                'efficiency': f"{projection.efficiency:.2f} per possession",
                'calculation': (
                    f"{projection.minutes_projected} × "
                    f"({projection.pace_projected}/48) × "
                    f"({projection.usage_rate}/100) × "
                    f"{projection.efficiency:.2f} = "
                    f"{projection.median}"
                )
            },
            'outcome_range': {
                'floor': projection.floor,
                'median': projection.median,
                'ceiling': projection.ceiling,
                'confidence_interval': f"{projection.confidence_interval[0]}-{projection.confidence_interval[1]}",
                'consistency': projection.consistency_rating
            },
            'variance_factors': projection.variance_factors,
            'educational_note': (
                "This projection represents the MEDIAN (most likely) outcome. "
                "The actual result could fall anywhere within the range. "
                "Variance factors affect how wide this range is, not the median itself."
            )
        }

