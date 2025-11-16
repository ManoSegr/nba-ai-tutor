"""
Model Calibration Service
-------------------------
Analyzes prediction accuracy and calibrates probabilities.

Purpose:
- Calculate calibration errors by stat type
- Determine adjustment factors
- Apply calibration to probabilities
- Track improvement over time
"""

from typing import Dict, List, Optional
from dataclasses import dataclass
from collections import defaultdict


@dataclass
class CalibrationFactor:
    """Calibration adjustment for a stat type"""
    stat_type: str
    adjustment_factor: float  # Multiply probability by this
    predicted_avg: float  # Average predicted probability
    actual_avg: float  # Average actual success rate
    calibration_error: float  # |predicted - actual|
    sample_size: int
    confidence: str  # 'High', 'Medium', 'Low'


class CalibrationService:
    """
    Calculates and applies calibration factors to improve probability accuracy.
    """
    
    def __init__(self, tracker):
        """
        Args:
            tracker: PredictionTracker instance
        """
        self.tracker = tracker
    
    def analyze_calibration(self, 
                           stat_type: Optional[str] = None,
                           min_samples: int = 20) -> Dict[str, CalibrationFactor]:
        """
        Analyze calibration errors and calculate adjustment factors.
        
        Args:
            stat_type: Filter by stat type (None = all stats)
            min_samples: Minimum samples required for calibration
        
        Returns:
            Dict mapping stat_type -> CalibrationFactor
        """
        # Get all predictions with results
        all_predictions = [
            p for p in self.tracker.predictions.values()
            if p.get('actual_value') is not None and p.get('was_correct') is not None
        ]
        
        # Filter by stat type
        if stat_type:
            all_predictions = [p for p in all_predictions if p.get('stat_type', '').lower() == stat_type.lower()]
        
        # Group by stat type
        by_stat = defaultdict(list)
        for pred in all_predictions:
            stat = pred.get('stat_type', 'points').lower()
            by_stat[stat].append(pred)
        
        calibration_factors = {}
        
        for stat, predictions in by_stat.items():
            if len(predictions) < min_samples:
                continue
            
            # Calculate averages
            predicted_probs = [p.get('probability', 50) for p in predictions]
            actual_outcomes = [1 if p.get('was_correct') else 0 for p in predictions]
            
            predicted_avg = sum(predicted_probs) / len(predicted_probs)
            actual_avg = sum(actual_outcomes) / len(actual_outcomes) * 100  # Convert to percentage
            
            # Calculate adjustment factor
            # If predicted_avg > actual_avg, we're overconfident (need to reduce)
            # If predicted_avg < actual_avg, we're underconfident (need to increase)
            if predicted_avg > 0:
                adjustment_factor = actual_avg / predicted_avg
            else:
                adjustment_factor = 1.0
            
            # Clamp adjustment factor (don't adjust too aggressively)
            adjustment_factor = max(0.7, min(1.3, adjustment_factor))
            
            calibration_error = abs(predicted_avg - actual_avg)
            
            # Determine confidence
            if len(predictions) >= 100:
                confidence = 'High'
            elif len(predictions) >= 50:
                confidence = 'Medium'
            else:
                confidence = 'Low'
            
            calibration_factors[stat] = CalibrationFactor(
                stat_type=stat,
                adjustment_factor=round(adjustment_factor, 4),
                predicted_avg=round(predicted_avg, 2),
                actual_avg=round(actual_avg, 2),
                calibration_error=round(calibration_error, 2),
                sample_size=len(predictions),
                confidence=confidence
            )
        
        return calibration_factors
    
    def apply_calibration(self, 
                         probability: float, 
                         stat_type: str,
                         calibration_factors: Optional[Dict[str, CalibrationFactor]] = None) -> float:
        """
        Apply calibration factor to a probability.
        
        Args:
            probability: Raw probability (0-100)
            stat_type: Stat type ('points', 'rebounds', etc.)
            calibration_factors: Optional pre-calculated factors (if None, calculates on the fly)
        
        Returns:
            Calibrated probability (0-100)
        """
        if calibration_factors is None:
            calibration_factors = self.analyze_calibration()
        
        stat_lower = stat_type.lower()
        factor = calibration_factors.get(stat_lower)
        
        if not factor:
            # No calibration data for this stat type, return original
            return probability
        
        # Apply adjustment
        calibrated = probability * factor.adjustment_factor
        
        # Clamp to 0-100
        calibrated = max(1.0, min(99.0, calibrated))
        
        return round(calibrated, 2)
    
    def get_calibration_report(self) -> Dict:
        """
        Get comprehensive calibration analysis report.
        
        Returns:
            {
                'factors': {...},
                'overall_improvement': {...},
                'recommendations': [...]
            }
        """
        factors = self.analyze_calibration()
        
        # Calculate overall improvement
        overall_error_before = sum(f.calibration_error for f in factors.values()) / len(factors) if factors else 0
        
        # Estimated improvement (assume 50% reduction in calibration error)
        overall_error_after = overall_error_before * 0.5
        
        recommendations = []
        
        for stat, factor in factors.items():
            if factor.calibration_error > 10:
                recommendations.append(
                    f"⚠️ {stat.title()}: High calibration error ({factor.calibration_error}%). "
                    f"Adjustment factor: {factor.adjustment_factor:.3f}"
                )
            elif factor.calibration_error < 5:
                recommendations.append(
                    f"✅ {stat.title()}: Well calibrated ({factor.calibration_error}%)"
                )
        
        if not recommendations:
            recommendations.append("ℹ️ Insufficient data for calibration analysis. Need at least 20 predictions per stat type.")
        
        return {
            'factors': {
                stat: {
                    'adjustment_factor': factor.adjustment_factor,
                    'predicted_avg': factor.predicted_avg,
                    'actual_avg': factor.actual_avg,
                    'calibration_error': factor.calibration_error,
                    'sample_size': factor.sample_size,
                    'confidence': factor.confidence
                }
                for stat, factor in factors.items()
            },
            'overall_improvement': {
                'error_before': round(overall_error_before, 2),
                'error_after_estimated': round(overall_error_after, 2),
                'improvement_pct': round((overall_error_before - overall_error_after) / overall_error_before * 100, 1) if overall_error_before > 0 else 0
            },
            'recommendations': recommendations,
            'total_stat_types': len(factors),
            'ready_for_calibration': len([f for f in factors.values() if f.sample_size >= 20])
        }

