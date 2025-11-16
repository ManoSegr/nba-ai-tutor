"""
ML Training Script
------------------
Script to train ML models on historical data.

Usage:
    python -m services.ml_training train --data data/ml_training/training_data_points.json --model xgboost
    python -m services.ml_training evaluate --model saved_models/xgboost_points.pkl
"""

import argparse
import json
import numpy as np
import pandas as pd
from pathlib import Path
from typing import List, Dict
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

from services.ml_model import MLProjectionModel, EnsembleModel


def load_training_data(filepath: str) -> tuple:
    """
    Load training data from JSON file.
    
    Returns:
        (X, y) - features and targets
        feature_names - list of feature names
    """
    with open(filepath, 'r') as f:
        data = json.load(f)
    
    if not data:
        raise ValueError("No training data found")
    
    # Extract features (everything except target columns)
    target_cols = ['actual_points', 'actual_rebounds', 'actual_assists', 
                   'actual_points_over_line', 'actual_rebounds_over_line', 'actual_assists_over_line']
    
    # Get feature names (first sample)
    sample = data[0]
    feature_names = [k for k in sample.keys() if not any(k.startswith(t) for t in target_cols)]
    
    # Build feature matrix
    X = []
    y = []
    
    for sample in data:
        # Features
        features = [sample.get(f, 0) for f in feature_names]
        X.append(features)
        
        # Target (use actual_points for now - would need to detect stat type)
        if 'actual_points' in sample:
            y.append(sample['actual_points'])
        elif 'actual_rebounds' in sample:
            y.append(sample['actual_rebounds'])
        elif 'actual_assists' in sample:
            y.append(sample['actual_assists'])
        else:
            continue
    
    X = np.array(X)
    y = np.array(y)
    
    print(f"✅ Loaded {len(X)} samples with {len(feature_names)} features")
    
    return X, y, feature_names


def train_model(
    data_file: str,
    model_type: str = "xgboost",
    test_size: float = 0.2,
    output_dir: str = "saved_models"
):
    """Train ML model on training data"""
    print(f"🚀 Training {model_type} model...")
    
    # Load data
    X, y, feature_names = load_training_data(data_file)
    
    # Split train/test
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=test_size, random_state=42
    )
    
    print(f"📊 Train: {len(X_train)} samples, Test: {len(X_test)} samples")
    
    # Create and train model
    model = MLProjectionModel(model_type=model_type)
    
    train_metrics = model.train(
        X_train=X_train,
        y_train=y_train,
        X_val=X_test,
        y_val=y_test,
        feature_names=feature_names
    )
    
    # Evaluate
    y_pred = model.predict(X_test)
    test_mae = mean_absolute_error(y_test, y_pred)
    test_rmse = np.sqrt(mean_squared_error(y_test, y_pred))
    test_r2 = r2_score(y_test, y_pred)
    
    print(f"\n📈 Test Metrics:")
    print(f"   MAE: {test_mae:.2f}")
    print(f"   RMSE: {test_rmse:.2f}")
    print(f"   R²: {test_r2:.3f}")
    
    # Feature importance
    importance = model.get_feature_importance()
    if importance:
        print(f"\n🔝 Top 10 Features:")
        sorted_importance = sorted(importance.items(), key=lambda x: x[1], reverse=True)
        for i, (feature, score) in enumerate(sorted_importance[:10], 1):
            print(f"   {i}. {feature}: {score:.2f}")
    
    # Save model
    output_path = Path(output_dir)
    output_path.mkdir(exist_ok=True)
    
    model_file = output_path / f"{model_type}_{Path(data_file).stem}.pkl"
    model.save_model(str(model_file))
    
    print(f"\n💾 Model saved to {model_file}")
    
    return model, {
        'train_mae': train_metrics.get('mae', 0),
        'train_rmse': train_metrics.get('rmse', 0),
        'test_mae': test_mae,
        'test_rmse': test_rmse,
        'test_r2': test_r2,
        'feature_importance': importance
    }


def evaluate_model(model_file: str, data_file: str):
    """Evaluate trained model"""
    print(f"📊 Evaluating model from {model_file}...")
    
    # Load model
    model = MLProjectionModel()
    model.load_model(model_file)
    
    # Load test data
    X, y, _ = load_training_data(data_file)
    
    # Predict
    y_pred = model.predict(X)
    
    # Calculate metrics
    mae = mean_absolute_error(y, y_pred)
    rmse = np.sqrt(mean_squared_error(y, y_pred))
    r2 = r2_score(y, y_pred)
    
    print(f"\n📈 Metrics:")
    print(f"   MAE: {mae:.2f}")
    print(f"   RMSE: {rmse:.2f}")
    print(f"   R²: {r2:.3f}")
    
    # Error distribution
    errors = y_pred - y
    print(f"\n📊 Error Distribution:")
    print(f"   Mean Error: {np.mean(errors):.2f}")
    print(f"   Std Dev: {np.std(errors):.2f}")
    print(f"   Min Error: {np.min(errors):.2f}")
    print(f"   Max Error: {np.max(errors):.2f}")
    
    return {
        'mae': mae,
        'rmse': rmse,
        'r2': r2
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train or evaluate ML models")
    parser.add_argument("action", choices=["train", "evaluate"], help="Action to perform")
    parser.add_argument("--data", required=True, help="Path to training data JSON file")
    parser.add_argument("--model", default="xgboost", choices=["xgboost", "neural_network"], help="Model type")
    parser.add_argument("--model-file", help="Path to saved model (for evaluate)")
    parser.add_argument("--test-size", type=float, default=0.2, help="Test set size (0-1)")
    parser.add_argument("--output-dir", default="saved_models", help="Output directory for models")
    
    args = parser.parse_args()
    
    if args.action == "train":
        train_model(
            data_file=args.data,
            model_type=args.model,
            test_size=args.test_size,
            output_dir=args.output_dir
        )
    elif args.action == "evaluate":
        if not args.model_file:
            print("❌ --model-file required for evaluate action")
            exit(1)
        evaluate_model(args.model_file, args.data)

