"""
Accuracy Tracking API Routes
----------------------------
Endpoints for prediction tracking and accuracy metrics.
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
from datetime import date

# Will be set by main.py
tracker = None
result_fetcher = None
calibration_service = None

router = APIRouter(prefix="/api/accuracy", tags=["accuracy"])


class ResultUpdate(BaseModel):
    """Request body for updating prediction with actual result"""
    prediction_uuid: str
    actual_value: float
    player_minutes_played: Optional[float] = None


@router.get("/metrics")
async def get_accuracy_metrics(
    days: int = 30,
    stat_type: Optional[str] = None,
    player_id: Optional[str] = None,
    confidence_level: Optional[str] = None
):
    """
    Get accuracy metrics for predictions.
    
    Query Parameters:
    - days: Look back period (default 30)
    - stat_type: Filter by stat ('points', 'rebounds', 'assists')
    - player_id: Filter by specific player
    - confidence_level: Filter by confidence ('High', 'Medium', 'Low')
    
    Returns accuracy, Brier score, calibration error, confidence intervals
    """
    try:
        metrics = tracker.get_accuracy_metrics(
            days=days,
            stat_type=stat_type,
            player_id=player_id,
            confidence_level=confidence_level
        )
        
        if not metrics:
            return {
                "error": "No prediction data available for the specified period",
                "days": days,
                "filters": {
                    "stat_type": stat_type,
                    "player_id": player_id,
                    "confidence_level": confidence_level
                }
            }
        
        return {
            "period": {
                "days": days,
                "start_date": metrics.period_start.isoformat(),
                "end_date": metrics.period_end.isoformat()
            },
            "filters": {
                "stat_type": stat_type,
                "player_id": player_id,
                "confidence_level": confidence_level
            },
            "accuracy": {
                "total_predictions": metrics.total_predictions,
                "correct_predictions": metrics.correct_predictions,
                "accuracy_percentage": metrics.accuracy_pct,
                "confidence_interval": {
                    "lower": metrics.confidence_interval_lower,
                    "upper": metrics.confidence_interval_upper
                },
                "is_statistically_significant": metrics.is_statistically_significant,
                "sample_size": metrics.sample_size
            },
            "probability_metrics": {
                "avg_brier_score": metrics.avg_brier_score,
                "avg_log_loss": metrics.avg_log_loss,
                "brier_interpretation": "Lower is better (0=perfect, 0.25=random)" if metrics.avg_brier_score else None
            },
            "calibration": {
                "avg_predicted_probability": metrics.avg_predicted_probability,
                "actual_success_rate": metrics.actual_success_rate,
                "calibration_error": metrics.calibration_error,
                "is_well_calibrated": metrics.calibration_error < 5.0,
                "interpretation": "Well calibrated" if metrics.calibration_error < 5.0 else "Needs calibration"
            },
            "outcome_range": {
                "avg_margin_of_error": metrics.avg_margin_of_error,
                "within_predicted_range_pct": metrics.within_range_pct
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error calculating accuracy metrics: {str(e)}")


@router.get("/calibration")
async def get_calibration_curve():
    """
    Get calibration curve data to visualize prediction accuracy.
    
    Returns probability buckets showing:
    - Predicted probability (what we said)
    - Actual success rate (what happened)
    - Calibration error (difference)
    
    Perfect calibration = predicted matches actual
    """
    try:
        curve_data = tracker.get_calibration_curve()
        
        if not curve_data:
            return {
                "error": "No prediction data available for calibration curve",
                "message": "Make predictions and wait for results to see calibration"
            }
        
        return {
            "curve": curve_data,
            "interpretation": {
                "perfect_calibration": "Predicted probability = Actual success rate",
                "overconfident": "Predicted > Actual (we're too confident)",
                "underconfident": "Predicted < Actual (we're not confident enough)"
            },
            "summary": {
                "total_buckets": len(curve_data),
                "total_predictions": sum(b['count'] for b in curve_data),
                "avg_calibration_error": round(sum(b['calibration_error'] for b in curve_data) / len(curve_data), 2) if curve_data else 0
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching calibration curve: {str(e)}")


@router.get("/pending")
async def get_pending_results():
    """
    Get predictions that need results (games finished but no data yet).
    
    This endpoint helps identify which game results we need to fetch.
    """
    try:
        pending = tracker.get_pending_predictions()
        
        return {
            "pending_count": len(pending),
            "predictions": pending,
            "message": "These predictions are awaiting actual game results"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching pending predictions: {str(e)}")


@router.post("/update-result")
async def update_prediction_result(update: ResultUpdate):
    """
    Update a prediction with the actual game result.
    
    Body:
    - prediction_uuid: UUID of prediction to update
    - actual_value: Actual stat value from game
    - player_minutes_played: Optional minutes played
    
    Automatically calculates accuracy metrics (Brier, log loss)
    """
    try:
        success = tracker.update_result(
            prediction_uuid=update.prediction_uuid,
            actual_value=update.actual_value,
            player_minutes_played=update.player_minutes_played
        )
        
        if not success:
            raise HTTPException(status_code=404, detail=f"Prediction {update.prediction_uuid} not found")
        
        return {
            "success": True,
            "prediction_uuid": update.prediction_uuid,
            "actual_value": update.actual_value,
            "message": "Prediction updated with actual result and accuracy metrics calculated"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error updating prediction: {str(e)}")


@router.get("/dashboard")
async def get_accuracy_dashboard():
    """
    Get comprehensive accuracy dashboard data.
    
    Returns:
    - Overall accuracy (last 30 days)
    - Breakdown by stat type
    - Calibration curve
    - Recent performance trend
    """
    try:
        # Overall metrics
        overall = tracker.get_accuracy_metrics(days=30)
        
        # By stat type
        points_metrics = tracker.get_accuracy_metrics(days=30, stat_type='points')
        rebounds_metrics = tracker.get_accuracy_metrics(days=30, stat_type='rebounds')
        assists_metrics = tracker.get_accuracy_metrics(days=30, stat_type='assists')
        
        # Calibration
        calibration = tracker.get_calibration_curve()
        
        # Pending
        pending = tracker.get_pending_predictions()
        
        return {
            "overall": {
                "accuracy_pct": overall.accuracy_pct if overall else 0,
                "total_predictions": overall.total_predictions if overall else 0,
                "brier_score": overall.avg_brier_score if overall else 0,
                "is_well_calibrated": overall.calibration_error < 5.0 if overall else False
            },
            "by_stat_type": {
                "points": {
                    "accuracy": points_metrics.accuracy_pct if points_metrics else 0,
                    "count": points_metrics.total_predictions if points_metrics else 0
                },
                "rebounds": {
                    "accuracy": rebounds_metrics.accuracy_pct if rebounds_metrics else 0,
                    "count": rebounds_metrics.total_predictions if rebounds_metrics else 0
                },
                "assists": {
                    "accuracy": assists_metrics.accuracy_pct if assists_metrics else 0,
                    "count": assists_metrics.total_predictions if assists_metrics else 0
                }
            },
            "calibration_summary": {
                "data_points": len(calibration),
                "avg_error": round(sum(b['calibration_error'] for b in calibration) / len(calibration), 2) if calibration else 0
            },
            "pending_results": len(pending),
            "period": "Last 30 days"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating dashboard: {str(e)}")


@router.post("/fetch-results")
async def fetch_and_update_game_results(days_back: int = 1):
    """
    Fetch game results from NBA API and update pending predictions.
    
    This endpoint:
    1. Fetches completed games for past N days
    2. Matches predictions to actual results
    3. Auto-updates predictions with actual values
    4. Calculates accuracy metrics automatically
    
    Query Parameters:
    - days_back: Number of days to look back (default: 1)
    
    Returns summary of updates.
    """
    if not result_fetcher:
        raise HTTPException(status_code=500, detail="Result fetcher not initialized")
    
    try:
        from services.result_fetcher import fetch_and_update_results
        
        summary = fetch_and_update_results(
            tracker=tracker,
            result_fetcher=result_fetcher,
            days_back=days_back
        )
        
        return {
            "success": True,
            "summary": summary,
            "message": f"Fetched {summary['games_fetched']} games, updated {summary['predictions_updated']} predictions"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching results: {str(e)}")


@router.post("/fetch-results/{game_date}")
async def fetch_results_for_date(game_date: str):
    """
    Fetch game results for a specific date.
    
    Path Parameters:
    - game_date: Date in YYYY-MM-DD format
    
    Returns summary of updates for that date.
    """
    if not result_fetcher:
        raise HTTPException(status_code=500, detail="Result fetcher not initialized")
    
    try:
        from datetime import datetime
        
        target_date = datetime.strptime(game_date, '%Y-%m-%d').date()
        
        summary = result_fetcher.update_pending_predictions(
            tracker=tracker,
            game_date=target_date
        )
        
        return {
            "success": True,
            "summary": summary,
            "date": game_date
        }
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"Invalid date format: {game_date}. Use YYYY-MM-DD")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching results: {str(e)}")


@router.get("/calibration/analyze")
async def analyze_calibration(stat_type: Optional[str] = None):
    """
    Analyze calibration errors and calculate adjustment factors.
    
    Query Parameters:
    - stat_type: Filter by stat type (None = all stats)
    
    Returns calibration factors for each stat type.
    """
    if not calibration_service:
        raise HTTPException(status_code=500, detail="Calibration service not initialized")
    
    try:
        factors = calibration_service.analyze_calibration(stat_type=stat_type)
        
        return {
            "calibration_factors": {
                stat: {
                    "adjustment_factor": factor.adjustment_factor,
                    "predicted_avg": factor.predicted_avg,
                    "actual_avg": factor.actual_avg,
                    "calibration_error": factor.calibration_error,
                    "sample_size": factor.sample_size,
                    "confidence": factor.confidence,
                    "interpretation": (
                        "Overconfident" if factor.predicted_avg > factor.actual_avg
                        else "Underconfident" if factor.predicted_avg < factor.actual_avg
                        else "Well calibrated"
                    )
                }
                for stat, factor in factors.items()
            },
            "total_stat_types": len(factors)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error analyzing calibration: {str(e)}")


@router.get("/calibration/report")
async def get_calibration_report():
    """
    Get comprehensive calibration analysis report.
    
    Returns:
    - Calibration factors for each stat type
    - Overall improvement estimates
    - Recommendations
    """
    if not calibration_service:
        raise HTTPException(status_code=500, detail="Calibration service not initialized")
    
    try:
        report = calibration_service.get_calibration_report()
        return report
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating calibration report: {str(e)}")


@router.post("/calibration/apply")
async def apply_calibration(probability: float, stat_type: str):
    """
    Apply calibration factor to a probability.
    
    Query Parameters:
    - probability: Raw probability (0-100)
    - stat_type: Stat type ('points', 'rebounds', etc.)
    
    Returns calibrated probability.
    """
    if not calibration_service:
        raise HTTPException(status_code=500, detail="Calibration service not initialized")
    
    try:
        calibrated = calibration_service.apply_calibration(probability, stat_type)
        
        return {
            "original_probability": probability,
            "calibrated_probability": calibrated,
            "adjustment": round(calibrated - probability, 2),
            "stat_type": stat_type
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error applying calibration: {str(e)}")

