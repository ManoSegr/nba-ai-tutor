"""
ML Model API Routes
-------------------
Endpoints for ML model training, prediction, and management.
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import date, datetime

# Will be set by main.py
ml_data_collector = None
ml_model = None

router = APIRouter(prefix="/api/ml", tags=["ml"])


class CollectDataRequest(BaseModel):
    """Request body for data collection"""
    start_date: str  # YYYY-MM-DD
    end_date: str  # YYYY-MM-DD
    stat_type: str = "points"
    player_ids: Optional[List[str]] = None


class TrainModelRequest(BaseModel):
    """Request body for model training"""
    stat_type: str = "points"
    model_type: str = "xgboost"  # "xgboost" or "neural_network"
    train_test_split: float = 0.8


@router.post("/collect-data")
async def collect_training_data(request: CollectDataRequest):
    """
    Collect historical training data for ML model.
    
    Body:
    - start_date: Start date (YYYY-MM-DD)
    - end_date: End date (YYYY-MM-DD)
    - stat_type: "points", "rebounds", "assists"
    - player_ids: Optional list of player IDs (None = all players)
    
    Returns summary of collected data.
    """
    if not ml_data_collector:
        raise HTTPException(status_code=500, detail="ML data collector not initialized")
    
    try:
        start = datetime.strptime(request.start_date, '%Y-%m-%d').date()
        end = datetime.strptime(request.end_date, '%Y-%m-%d').date()
        
        training_data = ml_data_collector.collect_training_data(
            start_date=start,
            end_date=end,
            player_ids=request.player_ids,
            stat_type=request.stat_type,
            save=True
        )
        
        return {
            "success": True,
            "samples_collected": len(training_data),
            "start_date": request.start_date,
            "end_date": request.end_date,
            "stat_type": request.stat_type,
            "message": f"Collected {len(training_data)} training samples"
        }
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"Invalid date format: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error collecting data: {str(e)}")


@router.post("/train-model")
async def train_ml_model(request: TrainModelRequest):
    """
    Train ML model on collected data.
    
    Body:
    - stat_type: "points", "rebounds", "assists"
    - model_type: "xgboost" or "neural_network"
    - train_test_split: Fraction for training (default 0.8)
    
    Returns training metrics.
    """
    if not ml_model:
        raise HTTPException(status_code=500, detail="ML model not initialized")
    
    try:
        from pathlib import Path
        from services.ml_training import load_training_data, train_model
        import numpy as np
        from sklearn.model_selection import train_test_split
        from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
        
        # Find training data file
        data_dir = Path("data/ml_training")
        if not data_dir.exists():
            raise HTTPException(status_code=404, detail="Training data directory not found. Collect data first using /api/ml/collect-data")
        
        # Look for training data file matching stat_type
        pattern = f"training_data_{request.stat_type}_*.json"
        data_files = list(data_dir.glob(pattern))
        
        if not data_files:
            # Try to find any training data file
            data_files = list(data_dir.glob("training_data_*.json"))
            if not data_files:
                raise HTTPException(
                    status_code=404, 
                    detail=f"No training data found for stat_type '{request.stat_type}'. Collect data first using /api/ml/collect-data"
                )
        
        # Use most recent file
        data_file = sorted(data_files, key=lambda x: x.stat().st_mtime, reverse=True)[0]
        
        # Load training data
        X, y, feature_names = load_training_data(str(data_file))
        
        if len(X) < 100:
            raise HTTPException(
                status_code=400,
                detail=f"Insufficient training data: {len(X)} samples. Need at least 100 samples for training."
            )
        
        # Split train/test
        test_size = 1.0 - request.train_test_split
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=test_size, random_state=42
        )
        
        # Train model
        train_metrics = ml_model.train(
            X_train=X_train,
            y_train=y_train,
            X_val=X_test,
            y_val=y_test,
            feature_names=feature_names
        )
        
        # Evaluate on test set
        y_pred = ml_model.predict(X_test)
        test_mae = float(mean_absolute_error(y_test, y_pred))
        test_rmse = float(np.sqrt(mean_squared_error(y_test, y_pred)))
        test_r2 = float(r2_score(y_test, y_pred))
        
        # Store test metrics
        ml_model.test_metrics = {
            'mae': test_mae,
            'rmse': test_rmse,
            'r2': test_r2
        }
        
        # Save model
        output_dir = Path("saved_models")
        output_dir.mkdir(exist_ok=True)
        model_file = output_dir / f"{request.model_type}_{request.stat_type}.pkl"
        ml_model.save_model(str(model_file))
        
        # Get feature importance
        feature_importance = ml_model.get_feature_importance() if hasattr(ml_model, 'get_feature_importance') else {}
        top_features = sorted(feature_importance.items(), key=lambda x: x[1], reverse=True)[:10] if feature_importance else []
        
        return {
            "success": True,
            "model_type": request.model_type,
            "stat_type": request.stat_type,
            "data_file": str(data_file),
            "model_file": str(model_file),
            "samples": {
                "total": len(X),
                "train": len(X_train),
                "test": len(X_test)
            },
            "train_metrics": {
                "mae": float(train_metrics.get('mae', 0)),
                "rmse": float(train_metrics.get('rmse', 0))
            },
            "test_metrics": {
                "mae": test_mae,
                "rmse": test_rmse,
                "r2": test_r2
            },
            "feature_count": len(feature_names),
            "top_features": [{"feature": f, "importance": float(imp)} for f, imp in top_features],
            "message": f"Model trained successfully on {len(X)} samples"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error training model: {str(e)}")


@router.get("/model-status")
async def get_model_status():
    """
    Get status of ML model.
    
    Returns:
    - Whether model is trained
    - Model type
    - Training metrics
    - Feature importance
    """
    if not ml_model:
        raise HTTPException(status_code=500, detail="ML model not initialized")
    
    return {
        "is_trained": ml_model.is_trained if ml_model else False,
        "model_type": ml_model.model_type if ml_model else None,
        "train_metrics": ml_model.train_metrics if ml_model and ml_model.is_trained else {},
        "test_metrics": ml_model.test_metrics if ml_model and ml_model.is_trained else {},
        "feature_importance": ml_model.get_feature_importance() if ml_model and ml_model.is_trained else {},
        "message": "Model ready" if ml_model and ml_model.is_trained else "Model not trained yet"
    }


@router.post("/predict")
async def ml_predict(features: Dict[str, Any]):
    """
    Make prediction using ML model.
    
    Body:
    - features: Dictionary of feature values
    
    Returns:
    - ML prediction
    - Traditional prediction (for comparison)
    - Ensemble prediction (if available)
    """
    if not ml_model or not ml_model.is_trained:
        raise HTTPException(status_code=400, detail="Model not trained yet. Train model first.")
    
    try:
        # Convert features to numpy array
        import numpy as np
        
        # This would need feature names from the model
        feature_array = np.array([[features.get(f, 0) for f in ml_model.feature_names]])
        
        prediction = ml_model.predict(feature_array)[0]
        
        return {
            "ml_prediction": float(prediction),
            "feature_names": ml_model.feature_names,
            "message": "ML prediction successful"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error making prediction: {str(e)}")

