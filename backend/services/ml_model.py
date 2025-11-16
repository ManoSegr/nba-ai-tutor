"""
ML Model Service
----------------
Machine learning model for NBA projections.

Models:
- XGBoost (primary)
- Neural Network (alternative)
- Ensemble (combines traditional + ML)

Features:
- Feature importance analysis
- Model evaluation metrics
- Prediction serving
- Model comparison
"""

from typing import Dict, List, Optional, Tuple, Any
import numpy as np
import pandas as pd
from pathlib import Path
import json
import pickle
from datetime import datetime


class MLProjectionModel:
    """
    Machine learning model for NBA projections.
    """
    
    def __init__(self, model_type: str = "xgboost"):
        """
        Args:
            model_type: "xgboost", "neural_network", or "ensemble"
        """
        self.model_type = model_type
        self.model = None
        self.feature_names = []
        self.feature_importance = {}
        self.is_trained = False
        
        # Model metrics
        self.train_metrics = {}
        self.test_metrics = {}
        
    def train(
        self,
        X_train: np.ndarray,
        y_train: np.ndarray,
        X_val: Optional[np.ndarray] = None,
        y_val: Optional[np.ndarray] = None,
        feature_names: Optional[List[str]] = None
    ) -> Dict[str, float]:
        """
        Train the ML model.
        
        Args:
            X_train: Training features (n_samples, n_features)
            y_train: Training targets (n_samples,)
            X_val: Validation features (optional)
            y_val: Validation targets (optional)
            feature_names: Names of features (for interpretability)
            
        Returns:
            Training metrics dictionary
        """
        self.feature_names = feature_names or [f"feature_{i}" for i in range(X_train.shape[1])]
        
        if self.model_type == "xgboost":
            return self._train_xgboost(X_train, y_train, X_val, y_val)
        elif self.model_type == "neural_network":
            return self._train_neural_network(X_train, y_train, X_val, y_val)
        else:
            raise ValueError(f"Unknown model type: {self.model_type}")
    
    def predict(self, X: np.ndarray) -> np.ndarray:
        """
        Make predictions.
        
        Args:
            X: Features (n_samples, n_features)
            
        Returns:
            Predictions (n_samples,)
        """
        if not self.is_trained:
            raise ValueError("Model not trained yet. Call train() first.")
        
        if self.model_type == "xgboost":
            import xgboost as xgb
            # Convert to DMatrix for XGBoost
            dmatrix = xgb.DMatrix(X)
            return self.model.predict(dmatrix)
        elif self.model_type == "neural_network":
            return self.model.predict(X).flatten()
        else:
            raise ValueError(f"Unknown model type: {self.model_type}")
    
    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        """
        Predict probabilities (for binary classification).
        
        Args:
            X: Features (n_samples, n_features)
            
        Returns:
            Probabilities (n_samples, 2) - [prob_class_0, prob_class_1]
        """
        if not self.is_trained:
            raise ValueError("Model not trained yet. Call train() first.")
        
        if self.model_type == "xgboost":
            return self.model.predict_proba(X)
        elif self.model_type == "neural_network":
            probs = self.model.predict(X)
            return np.column_stack([1 - probs, probs])
        else:
            raise ValueError(f"Unknown model type: {self.model_type}")
    
    def get_feature_importance(self) -> Dict[str, float]:
        """Get feature importance scores"""
        return self.feature_importance
    
    def save_model(self, filepath: str):
        """Save trained model to file"""
        model_data = {
            'model_type': self.model_type,
            'model': self.model,
            'feature_names': self.feature_names,
            'feature_importance': self.feature_importance,
            'train_metrics': self.train_metrics,
            'test_metrics': self.test_metrics,
            'trained_at': datetime.now().isoformat()
        }
        
        with open(filepath, 'wb') as f:
            pickle.dump(model_data, f)
        
        print(f"💾 Model saved to {filepath}")
    
    def load_model(self, filepath: str):
        """Load trained model from file"""
        with open(filepath, 'rb') as f:
            model_data = pickle.load(f)
        
        self.model_type = model_data['model_type']
        self.model = model_data['model']
        self.feature_names = model_data['feature_names']
        self.feature_importance = model_data['feature_importance']
        self.train_metrics = model_data.get('train_metrics', {})
        self.test_metrics = model_data.get('test_metrics', {})
        self.is_trained = True
        
        print(f"✅ Model loaded from {filepath}")
    
    def _train_xgboost(self, X_train, y_train, X_val, y_val):
        """Train XGBoost model"""
        try:
            import xgboost as xgb
        except ImportError:
            print("⚠️ XGBoost not installed. Install with: pip install xgboost")
            print("   Using dummy model for now...")
            self.model = DummyModel()
            self.is_trained = True
            return {'mae': 0.0, 'rmse': 0.0}
        
        # Create DMatrix
        dtrain = xgb.DMatrix(X_train, label=y_train)
        
        # Best parameters from hyperparameter tuning (R²: 0.466, MAE: 4.906, Over/Under Acc: 0.742)
        params = {
            'objective': 'reg:squarederror',
            'max_depth': 4,  # Tuned: was 6
            'learning_rate': 0.05,  # Tuned: was 0.1
            'subsample': 0.7,  # Tuned: was 0.8
            'colsample_bytree': 0.8,  # Tuned: unchanged
            'min_child_weight': 3,  # Tuned: unchanged
            'gamma': 0,  # Tuned: was 0.1
            'eval_metric': 'rmse'
        }
        
        evals = []
        if X_val is not None and y_val is not None:
            dval = xgb.DMatrix(X_val, label=y_val)
            evals = [(dtrain, 'train'), (dval, 'val')]
        
        # Train
        self.model = xgb.train(
            params,
            dtrain,
            num_boost_round=100,
            evals=evals,
            early_stopping_rounds=10,
            verbose_eval=False
        )
        
        # Calculate metrics
        train_pred = self.model.predict(dtrain)
        train_mae = np.mean(np.abs(train_pred - y_train))
        train_rmse = np.sqrt(np.mean((train_pred - y_train) ** 2))
        
        self.train_metrics = {
            'mae': train_mae,
            'rmse': train_rmse
        }
        
        if X_val is not None and y_val is not None:
            val_pred = self.model.predict(dval)
            val_mae = np.mean(np.abs(val_pred - y_val))
            val_rmse = np.sqrt(np.mean((val_pred - y_val) ** 2))
            
            self.test_metrics = {
                'mae': val_mae,
                'rmse': val_rmse
            }
        
        # Feature importance
        importance = self.model.get_score(importance_type='gain')
        self.feature_importance = {
            self.feature_names[int(f.replace('f', ''))]: importance[f]
            for f in importance.keys()
        }
        
        self.is_trained = True
        
        print(f"✅ XGBoost trained - Train MAE: {train_mae:.2f}, Train RMSE: {train_rmse:.2f}")
        if X_val is not None:
            print(f"   Val MAE: {val_mae:.2f}, Val RMSE: {val_rmse:.2f}")
        
        return self.train_metrics
    
    def _train_neural_network(self, X_train, y_train, X_val, y_val):
        """Train Neural Network model"""
        try:
            from sklearn.neural_network import MLPRegressor
        except ImportError:
            print("⚠️ scikit-learn not installed. Using dummy model...")
            self.model = DummyModel()
            self.is_trained = True
            return {'mae': 0.0, 'rmse': 0.0}
        
        # Create model
        self.model = MLPRegressor(
            hidden_layer_sizes=(128, 64, 32),
            activation='relu',
            solver='adam',
            alpha=0.001,
            learning_rate='adaptive',
            max_iter=500,
            early_stopping=True,
            validation_fraction=0.1 if X_val is None else 0.0
        )
        
        # Train
        self.model.fit(X_train, y_train)
        
        # Calculate metrics
        train_pred = self.model.predict(X_train)
        train_mae = np.mean(np.abs(train_pred - y_train))
        train_rmse = np.sqrt(np.mean((train_pred - y_train) ** 2))
        
        self.train_metrics = {
            'mae': train_mae,
            'rmse': train_rmse
        }
        
        if X_val is not None and y_val is not None:
            val_pred = self.model.predict(X_val)
            val_mae = np.mean(np.abs(val_pred - y_val))
            val_rmse = np.sqrt(np.mean((val_pred - y_val) ** 2))
            
            self.test_metrics = {
                'mae': val_mae,
                'rmse': val_rmse
            }
        
        self.is_trained = True
        
        print(f"✅ Neural Network trained - Train MAE: {train_mae:.2f}, Train RMSE: {train_rmse:.2f}")
        
        return self.train_metrics


class DummyModel:
    """Dummy model when ML libraries are not available"""
    def predict(self, X):
        return np.array([20.0] * len(X))
    
    def predict_proba(self, X):
        return np.column_stack([np.array([0.5] * len(X)), np.array([0.5] * len(X))])


class EnsembleModel:
    """
    Ensemble model combining traditional and ML approaches.
    """
    
    def __init__(self, traditional_weight: float = 0.4, ml_weight: float = 0.6):
        """
        Args:
            traditional_weight: Weight for traditional projection (0-1)
            ml_weight: Weight for ML prediction (0-1)
        """
        self.traditional_weight = traditional_weight
        self.ml_weight = ml_weight
        self.ml_model = None
        self.is_trained = False
    
    def train(self, ml_model: MLProjectionModel, training_data: List[Dict]):
        """Train ensemble model"""
        self.ml_model = ml_model
        self.is_trained = ml_model.is_trained
    
    def predict(
        self,
        traditional_projection: float,
        ml_features: np.ndarray
    ) -> float:
        """
        Combine traditional and ML predictions.
        
        Args:
            traditional_projection: Projection from traditional engine
            ml_features: Features for ML model
            
        Returns:
            Ensemble prediction
        """
        if not self.is_trained:
            return traditional_projection
        
        ml_prediction = self.ml_model.predict(ml_features.reshape(1, -1))[0]
        
        ensemble_prediction = (
            self.traditional_weight * traditional_projection +
            self.ml_weight * ml_prediction
        )
        
        return ensemble_prediction
    
    def get_explanation(self, traditional_projection: float, ml_prediction: float) -> str:
        """Get explanation of ensemble prediction"""
        diff = ml_prediction - traditional_projection
        
        if abs(diff) < 1.0:
            return "ML model agrees with traditional projection"
        elif diff > 0:
            return f"ML model is {diff:.1f} points higher (more optimistic)"
        else:
            return f"ML model is {abs(diff):.1f} points lower (more conservative)"


class AdvancedEnsembleModel:
    """
    Advanced ensemble combining multiple prediction sources:
    - Traditional projection
    - ML model prediction
    - External prediction services (Pecan, etc.)
    """
    
    def __init__(
        self,
        traditional_weight: float = 0.35,
        ml_weight: float = 0.45,
        external_weight: float = 0.20
    ):
        """
        Args:
            traditional_weight: Weight for traditional projection
            ml_weight: Weight for ML prediction
            external_weight: Weight for external predictions (shared among all)
        """
        self.traditional_weight = traditional_weight
        self.ml_weight = ml_weight
        self.external_weight = external_weight
        self.ml_model = None
        self.is_trained = False
    
    def set_ml_model(self, ml_model: MLProjectionModel):
        """Set the ML model"""
        self.ml_model = ml_model
        self.is_trained = ml_model.is_trained if ml_model else False
    
    def predict_ensemble(
        self,
        traditional_projection: float,
        ml_features: Optional[np.ndarray] = None,
        external_predictions: Optional[List[Dict]] = None
    ) -> Dict:
        """
        Combine predictions from multiple sources.
        
        Args:
            traditional_projection: Traditional projection
            ml_features: Features for ML model (if available)
            external_predictions: List of external predictions
                [{"source": "pecan", "prediction": 20.5, "confidence": 0.8}, ...]
        
        Returns:
            Dict with:
            - ensemble_prediction: Final weighted prediction
            - breakdown: Individual predictions and weights
            - explanation: Text explanation
        """
        predictions = {
            "traditional": traditional_projection,
            "ml": None,
            "external": []
        }
        
        weights = {
            "traditional": self.traditional_weight,
            "ml": 0.0,
            "external": 0.0
        }
        
        # Get ML prediction if available
        ml_prediction = None
        if self.is_trained and ml_features is not None:
            try:
                ml_prediction = self.ml_model.predict(ml_features.reshape(1, -1))[0]
                predictions["ml"] = ml_prediction
                weights["ml"] = self.ml_weight
            except Exception as e:
                print(f"[ENSEMBLE] ML prediction failed: {e}")
        
        # Process external predictions
        valid_external = []
        if external_predictions:
            for ext_pred in external_predictions:
                if ext_pred.get("error"):
                    continue  # Skip failed predictions
                
                pred_value = ext_pred.get("prediction")
                if pred_value is not None and pred_value > 0:
                    valid_external.append(ext_pred)
        
        if valid_external:
            # Average external predictions (weighted by confidence if available)
            external_weights = [
                ext.get("confidence", 0.5) for ext in valid_external
            ]
            if sum(external_weights) > 0:
                external_avg = sum(
                    ext["prediction"] * weight
                    for ext, weight in zip(valid_external, external_weights)
                ) / sum(external_weights)
            else:
                external_avg = sum(ext["prediction"] for ext in valid_external) / len(valid_external)
            
            predictions["external"] = [ext["source"] for ext in valid_external]
            predictions["external_avg"] = external_avg
            weights["external"] = self.external_weight
        
        # Normalize weights
        total_weight = sum(w for w in weights.values() if w > 0)
        if total_weight == 0:
            # Fallback to traditional only
            ensemble_pred = traditional_projection
        else:
            # Calculate weighted ensemble
            ensemble_pred = (
                weights["traditional"] * predictions["traditional"] +
                (weights["ml"] * predictions["ml"] if predictions["ml"] else 0) +
                (weights["external"] * predictions.get("external_avg", 0) if predictions.get("external_avg") else 0)
            ) / total_weight
        
        # Build explanation
        explanation_parts = []
        if predictions["ml"]:
            diff = predictions["ml"] - traditional_projection
            if abs(diff) < 1.0:
                explanation_parts.append("ML model aligns with traditional projection")
            elif diff > 0:
                explanation_parts.append(f"ML model +{diff:.1f} points (more optimistic)")
            else:
                explanation_parts.append(f"ML model {diff:.1f} points (more conservative)")
        
        if valid_external:
            ext_sources = ", ".join([ext["source"] for ext in valid_external])
            ext_diff = predictions.get("external_avg", 0) - traditional_projection
            if abs(ext_diff) < 1.0:
                explanation_parts.append(f"External sources ({ext_sources}) align with traditional")
            elif ext_diff > 0:
                explanation_parts.append(f"External sources ({ext_sources}) +{ext_diff:.1f} points higher")
            else:
                explanation_parts.append(f"External sources ({ext_sources}) {ext_diff:.1f} points lower")
        
        explanation = ". ".join(explanation_parts) if explanation_parts else "Using traditional projection only"
        
        return {
            "ensemble_prediction": float(ensemble_pred),
            "breakdown": {
                "traditional": float(predictions["traditional"]),
                "ml": float(predictions["ml"]) if predictions["ml"] else None,
                "external_avg": float(predictions.get("external_avg", 0)) if predictions.get("external_avg") else None,
                "external_sources": predictions.get("external", []),
                "weights": {k: v for k, v in weights.items() if v > 0}
            },
            "explanation": explanation
        }

