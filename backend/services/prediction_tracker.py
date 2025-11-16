"""
Prediction Tracking Service
---------------------------
Stores predictions and calculates accuracy metrics.

Purpose:
- Store every prediction we make
- Fetch actual results after games
- Calculate accuracy metrics (Brier, log loss, etc.)
- Provide calibration data for model improvements

Usage:
    tracker = PredictionTracker()
    
    # Store prediction
    await tracker.store_prediction(
        player_id="2544",
        player_name="LeBron James",
        stat_type="points",
        predicted_line=28.5,
        probability=65.2,
        game_date="2025-11-03"
    )
    
    # Update with results
    await tracker.update_result(prediction_uuid, actual_value=31.0)
    
    # Get accuracy metrics
    metrics = await tracker.get_accuracy_metrics(days=30)
"""

from dataclasses import dataclass, asdict
from datetime import datetime, date, timedelta
from typing import Optional, Dict, List, Any
import math
import json
from uuid import UUID, uuid4


@dataclass
class PredictionRecord:
    """Single prediction record"""
    # Identifiers
    prediction_uuid: str
    player_id: str
    player_name: str
    
    # Game details
    game_date: date
    team: str
    opponent_team: str
    is_home_game: bool
    
    # Prediction
    stat_type: str  # 'points', 'rebounds', 'assists'
    predicted_line: float
    probability: float  # 0-100
    direction: str  # 'over' or 'under'
    confidence_level: str  # 'High', 'Medium', 'Low'
    
    # Outcome range
    floor_value: Optional[float] = None
    ceiling_value: Optional[float] = None
    std_deviation: Optional[float] = None
    
    # Advanced stats at prediction time
    player_usage_rate: Optional[float] = None
    player_true_shooting_pct: Optional[float] = None
    player_avg_minutes: Optional[float] = None
    game_pace: Optional[float] = None
    opponent_defensive_rating: Optional[float] = None
    
    # Metadata
    model_version: str = 'v2.0'
    factors_used: Optional[Dict] = None
    
    # Timestamps
    prediction_date: Optional[date] = None
    created_at: Optional[datetime] = None


@dataclass
class PredictionResult:
    """Actual game result"""
    prediction_uuid: str
    actual_value: float
    player_minutes_played: float
    
    # Calculated fields
    was_correct: bool
    margin_of_error: float
    brier_score: float
    log_loss: float
    
    result_fetched_at: Optional[datetime] = None


@dataclass
class AccuracyMetrics:
    """Aggregated accuracy metrics"""
    # Sample
    total_predictions: int
    correct_predictions: int
    accuracy_pct: float
    
    # Probability metrics
    avg_brier_score: float
    avg_log_loss: float
    
    # Calibration
    avg_predicted_probability: float
    actual_success_rate: float
    calibration_error: float
    
    # Variance
    avg_margin_of_error: float
    within_range_pct: float  # % within floor-ceiling
    
    # Statistical significance
    confidence_interval_lower: float
    confidence_interval_upper: float
    sample_size: int
    is_statistically_significant: bool
    
    # Breakdown
    period_start: date
    period_end: date


class PredictionTracker:
    """
    Tracks predictions and calculates accuracy metrics.
    
    In a real implementation, this would connect to PostgreSQL.
    For now, we use in-memory storage with file persistence.
    """
    
    def __init__(self, db_path: str = "data/predictions.json"):
        self.db_path = db_path
        self.predictions: Dict[str, Dict] = {}
        self._load_from_file()
    
    def _load_from_file(self):
        """Load predictions from JSON file"""
        try:
            import os
            if os.path.exists(self.db_path):
                with open(self.db_path, 'r') as f:
                    data = json.load(f)
                    # Convert date strings back to objects
                    for uuid_str, pred in data.items():
                        if 'game_date' in pred and isinstance(pred['game_date'], str):
                            pred['game_date'] = datetime.fromisoformat(pred['game_date']).date()
                        if 'prediction_date' in pred and isinstance(pred['prediction_date'], str):
                            pred['prediction_date'] = datetime.fromisoformat(pred['prediction_date']).date()
                        if 'created_at' in pred and isinstance(pred['created_at'], str):
                            pred['created_at'] = datetime.fromisoformat(pred['created_at'])
                    self.predictions = data
                    print(f"[OK] Loaded {len(self.predictions)} predictions from file")
        except Exception as e:
            print(f"[WARNING] Could not load predictions: {e}")
            self.predictions = {}
    
    def _save_to_file(self):
        """Save predictions to JSON file"""
        try:
            import os
            os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
            
            # Convert date objects to ISO strings for JSON serialization
            serializable = {}
            for uuid_str, pred in self.predictions.items():
                pred_copy = pred.copy()
                if isinstance(pred_copy.get('game_date'), date):
                    pred_copy['game_date'] = pred_copy['game_date'].isoformat()
                if isinstance(pred_copy.get('prediction_date'), date):
                    pred_copy['prediction_date'] = pred_copy['prediction_date'].isoformat()
                if isinstance(pred_copy.get('created_at'), datetime):
                    pred_copy['created_at'] = pred_copy['created_at'].isoformat()
                serializable[uuid_str] = pred_copy
            
            with open(self.db_path, 'w') as f:
                json.dump(serializable, f, indent=2)
        except Exception as e:
            print(f"[WARNING] Could not save predictions: {e}")
    
    def store_prediction(self, record: PredictionRecord) -> str:
        """
        Store a new prediction.
        
        Returns:
            prediction_uuid (str): Unique identifier for this prediction
        """
        # Set defaults
        if not record.prediction_uuid:
            record.prediction_uuid = str(uuid4())
        if not record.prediction_date:
            record.prediction_date = date.today()
        if not record.created_at:
            record.created_at = datetime.now()
        
        # Convert to dict
        pred_dict = asdict(record)
        
        # Store
        self.predictions[record.prediction_uuid] = pred_dict
        self._save_to_file()
        
        print(f"[OK] Stored prediction {record.prediction_uuid[:8]}... for {record.player_name}")
        return record.prediction_uuid
    
    def update_result(self, prediction_uuid: str, actual_value: float, 
                     player_minutes_played: Optional[float] = None) -> bool:
        """
        Update prediction with actual result and calculate accuracy metrics.
        
        Args:
            prediction_uuid: UUID of prediction to update
            actual_value: Actual stat value from game
            player_minutes_played: Actual minutes played
        
        Returns:
            bool: True if updated successfully
        """
        if prediction_uuid not in self.predictions:
            print(f"[ERROR] Prediction {prediction_uuid} not found")
            return False
        
        pred = self.predictions[prediction_uuid]
        
        # Store actual value
        pred['actual_value'] = actual_value
        pred['player_minutes_played'] = player_minutes_played
        pred['result_fetched_at'] = datetime.now().isoformat()
        
        # Calculate metrics
        predicted_line = pred['predicted_line']
        probability = pred['probability'] / 100.0  # Convert to 0-1
        direction = pred['direction']
        
        # Was prediction correct?
        if direction == 'over':
            was_correct = actual_value > predicted_line
        else:
            was_correct = actual_value < predicted_line
        
        pred['was_correct'] = was_correct
        
        # Margin of error
        pred['margin_of_error'] = abs(actual_value - predicted_line)
        
        # Brier Score: (probability - actual)^2
        # If correct, actual = 1; if incorrect, actual = 0
        actual_outcome = 1.0 if was_correct else 0.0
        brier_score = (probability - actual_outcome) ** 2
        pred['brier_score'] = round(brier_score, 4)
        
        # Log Loss: -log(probability_of_actual_outcome)
        # Prevent log(0) by using small epsilon
        epsilon = 1e-15
        if was_correct:
            log_loss = -math.log(max(probability, epsilon))
        else:
            log_loss = -math.log(max(1 - probability, epsilon))
        pred['log_loss'] = round(log_loss, 4)
        
        self._save_to_file()
        
        result_status = "[OK]" if was_correct else "[X]"
        print(f"{result_status} Updated {prediction_uuid[:8]}... - Predicted: {predicted_line}, Actual: {actual_value}")
        print(f"   Brier: {pred['brier_score']:.4f}, Log Loss: {pred['log_loss']:.4f}")
        
        return True
    
    def get_accuracy_metrics(self, 
                            days: int = 30,
                            stat_type: Optional[str] = None,
                            player_id: Optional[str] = None,
                            confidence_level: Optional[str] = None) -> Optional[AccuracyMetrics]:
        """
        Calculate accuracy metrics for a time period.
        
        Args:
            days: Number of days to look back
            stat_type: Filter by stat type (e.g., 'points')
            player_id: Filter by player
            confidence_level: Filter by confidence ('High', 'Medium', 'Low')
        
        Returns:
            AccuracyMetrics or None if no data
        """
        # Filter predictions
        cutoff_date = date.today() - timedelta(days=days)
        
        filtered = []
        for pred in self.predictions.values():
            # Must have result
            if pred.get('actual_value') is None:
                continue
            
            # Date filter
            game_date = pred.get('game_date')
            if isinstance(game_date, str):
                game_date = datetime.fromisoformat(game_date).date()
            if game_date < cutoff_date:
                continue
            
            # Stat type filter
            if stat_type and pred.get('stat_type') != stat_type:
                continue
            
            # Player filter
            if player_id and pred.get('player_id') != player_id:
                continue
            
            # Confidence filter
            if confidence_level and pred.get('confidence_level') != confidence_level:
                continue
            
            filtered.append(pred)
        
        if not filtered:
            return None
        
        # Calculate metrics
        total = len(filtered)
        correct = sum(1 for p in filtered if p.get('was_correct', False))
        accuracy_pct = (correct / total) * 100
        
        # Brier & Log Loss
        brier_scores = [p.get('brier_score', 0) for p in filtered if p.get('brier_score') is not None]
        log_losses = [p.get('log_loss', 0) for p in filtered if p.get('log_loss') is not None]
        
        avg_brier = sum(brier_scores) / len(brier_scores) if brier_scores else 0
        avg_log_loss = sum(log_losses) / len(log_losses) if log_losses else 0
        
        # Calibration
        probabilities = [p.get('probability', 50) for p in filtered]
        avg_predicted = sum(probabilities) / len(probabilities)
        actual_success = accuracy_pct
        calibration_error = abs(avg_predicted - actual_success)
        
        # Margin of error
        margins = [p.get('margin_of_error', 0) for p in filtered if p.get('margin_of_error') is not None]
        avg_margin = sum(margins) / len(margins) if margins else 0
        
        # Within range (floor-ceiling)
        within_range = 0
        range_count = 0
        for p in filtered:
            floor = p.get('floor_value')
            ceiling = p.get('ceiling_value')
            actual = p.get('actual_value')
            if floor is not None and ceiling is not None and actual is not None:
                range_count += 1
                if floor <= actual <= ceiling:
                    within_range += 1
        within_range_pct = (within_range / range_count * 100) if range_count > 0 else 0
        
        # Confidence interval (binomial proportion)
        # 95% CI = p ± 1.96 × sqrt(p(1-p)/n)
        p = accuracy_pct / 100
        n = total
        se = math.sqrt(p * (1 - p) / n) if n > 0 else 0
        margin_ci = 1.96 * se * 100  # Convert to percentage
        
        ci_lower = max(0, accuracy_pct - margin_ci)
        ci_upper = min(100, accuracy_pct + margin_ci)
        
        is_significant = n >= 30  # Common threshold
        
        return AccuracyMetrics(
            total_predictions=total,
            correct_predictions=correct,
            accuracy_pct=round(accuracy_pct, 2),
            avg_brier_score=round(avg_brier, 4),
            avg_log_loss=round(avg_log_loss, 4),
            avg_predicted_probability=round(avg_predicted, 2),
            actual_success_rate=round(actual_success, 2),
            calibration_error=round(calibration_error, 2),
            avg_margin_of_error=round(avg_margin, 2),
            within_range_pct=round(within_range_pct, 2),
            confidence_interval_lower=round(ci_lower, 2),
            confidence_interval_upper=round(ci_upper, 2),
            sample_size=n,
            is_statistically_significant=is_significant,
            period_start=cutoff_date,
            period_end=date.today()
        )
    
    def get_calibration_curve(self) -> List[Dict[str, Any]]:
        """
        Get calibration curve data.
        
        Returns list of buckets: [{bucket: 50, predicted: 52, actual: 48, count: 10}, ...]
        """
        # Group by 10% buckets
        buckets = {i: {'predicted': [], 'correct': []} for i in range(0, 101, 10)}
        
        for pred in self.predictions.values():
            if pred.get('actual_value') is None:
                continue
            
            prob = pred.get('probability', 50)
            bucket = (prob // 10) * 10
            was_correct = pred.get('was_correct', False)
            
            if bucket in buckets:
                buckets[bucket]['predicted'].append(prob)
                buckets[bucket]['correct'].append(1 if was_correct else 0)
        
        # Calculate averages
        result = []
        for bucket, data in sorted(buckets.items()):
            if not data['predicted']:
                continue
            
            avg_predicted = sum(data['predicted']) / len(data['predicted'])
            avg_actual = sum(data['correct']) / len(data['correct']) * 100
            count = len(data['predicted'])
            
            result.append({
                'bucket': bucket,
                'predicted_probability': round(avg_predicted, 1),
                'actual_success_rate': round(avg_actual, 1),
                'calibration_error': round(abs(avg_predicted - avg_actual), 1),
                'count': count
            })
        
        return result
    
    def get_pending_predictions(self) -> List[Dict]:
        """
        Get predictions that need results (game has finished but no result yet).
        
        Returns:
            List of predictions missing results
        """
        pending = []
        cutoff_date = date.today() - timedelta(days=1)  # Games from yesterday or earlier
        
        for uuid_str, pred in self.predictions.items():
            if pred.get('actual_value') is not None:
                continue  # Already has result
            
            game_date = pred.get('game_date')
            if isinstance(game_date, str):
                game_date = datetime.fromisoformat(game_date).date()
            
            if game_date <= cutoff_date:
                pending.append({
                    'uuid': uuid_str,
                    'game_date': game_date.isoformat() if isinstance(game_date, date) else game_date,
                    'player_name': pred.get('player_name'),
                    'stat_type': pred.get('stat_type'),
                    'predicted_line': pred.get('predicted_line')
                })
        
        return pending


# ============================================
# Helper Functions
# ============================================

def calculate_brier_score(probability: float, was_correct: bool) -> float:
    """
    Calculate Brier Score.
    
    Brier Score = (probability - actual)²
    - Range: 0 to 1 (lower is better)
    - Perfect prediction: 0
    - Random prediction: 0.25
    
    Args:
        probability: Predicted probability (0-1)
        was_correct: Whether prediction was correct
    
    Returns:
        Brier score (0-1)
    """
    actual = 1.0 if was_correct else 0.0
    return (probability - actual) ** 2


def calculate_log_loss(probability: float, was_correct: bool) -> float:
    """
    Calculate Log Loss (Binary Cross-Entropy).
    
    Log Loss = -log(probability_of_actual_outcome)
    - Range: 0 to ∞ (lower is better)
    - Perfect prediction: 0
    - Heavily penalizes confident wrong predictions
    
    Args:
        probability: Predicted probability (0-1)
        was_correct: Whether prediction was correct
    
    Returns:
        Log loss
    """
    epsilon = 1e-15  # Prevent log(0)
    if was_correct:
        return -math.log(max(probability, epsilon))
    else:
        return -math.log(max(1 - probability, epsilon))

