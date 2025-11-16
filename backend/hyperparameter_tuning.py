"""
Hyperparameter Tuning for XGBoost Model
----------------------------------------
Tests different parameter combinations to find the best model configuration.
Uses cross-validation for robust evaluation.

Usage:
    python backend/hyperparameter_tuning.py
"""

import json
import numpy as np
import pandas as pd
from pathlib import Path
from typing import Dict, List, Tuple, Any
from itertools import product
import time
from datetime import datetime
import xgboost as xgb
from sklearn.model_selection import KFold, cross_val_score
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
import warnings
warnings.filterwarnings('ignore')


def load_training_data(filepath: str) -> Tuple[np.ndarray, np.ndarray, List[str]]:
    """Load training data from JSON file"""
    print(f"[LOAD] Loading training data from {filepath}...")
    
    with open(filepath, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    if not data:
        raise ValueError("No data found in file")
    
    # Extract features and target
    feature_names = [k for k in data[0].keys() if k not in ['actual_points', 'actual_points_over_line']]
    
    X = []
    y = []
    
    for sample in data:
        features = [sample.get(f, 0) for f in feature_names]
        X.append(features)
        y.append(sample.get('actual_points', 0))
    
    X = np.array(X, dtype=np.float32)
    y = np.array(y, dtype=np.float32)
    
    print(f"[OK] Loaded {len(X)} samples with {len(feature_names)} features")
    
    return X, y, feature_names


def evaluate_model_cv(
    X: np.ndarray,
    y: np.ndarray,
    params: Dict[str, Any],
    n_splits: int = 5,
    n_rounds: int = 100
) -> Dict[str, float]:
    """
    Evaluate model with cross-validation
    
    Returns:
        Dictionary with metrics: mae, rmse, r2, over_under_accuracy
    """
    kf = KFold(n_splits=n_splits, shuffle=True, random_state=42)
    
    mae_scores = []
    rmse_scores = []
    r2_scores = []
    over_under_accuracies = []
    
    for train_idx, val_idx in kf.split(X):
        X_train_fold, X_val_fold = X[train_idx], X[val_idx]
        y_train_fold, y_val_fold = y[train_idx], y[val_idx]
        
        # Create DMatrix
        dtrain = xgb.DMatrix(X_train_fold, label=y_train_fold)
        dval = xgb.DMatrix(X_val_fold, label=y_val_fold)
        
        # Train model
        model = xgb.train(
            params,
            dtrain,
            num_boost_round=n_rounds,
            evals=[(dtrain, 'train'), (dval, 'val')],
            early_stopping_rounds=10,
            verbose_eval=False
        )
        
        # Predict
        y_pred = model.predict(dval)
        
        # Calculate metrics
        mae = mean_absolute_error(y_val_fold, y_pred)
        rmse = np.sqrt(mean_squared_error(y_val_fold, y_pred))
        r2 = r2_score(y_val_fold, y_pred)
        
        # Over/Under accuracy (predicting if player scores over their average)
        y_avg = np.mean(y_train_fold)
        actual_over = (y_val_fold > y_avg).astype(int)
        pred_over = (y_pred > y_avg).astype(int)
        over_under_acc = np.mean(actual_over == pred_over)
        
        mae_scores.append(mae)
        rmse_scores.append(rmse)
        r2_scores.append(r2)
        over_under_accuracies.append(over_under_acc)
    
    return {
        'mae': np.mean(mae_scores),
        'mae_std': np.std(mae_scores),
        'rmse': np.mean(rmse_scores),
        'rmse_std': np.std(rmse_scores),
        'r2': np.mean(r2_scores),
        'r2_std': np.std(r2_scores),
        'over_under_accuracy': np.mean(over_under_accuracies),
        'over_under_accuracy_std': np.std(over_under_accuracies)
    }


def test_parameter_combinations(
    X: np.ndarray,
    y: np.ndarray,
    param_grid: Dict[str, List[Any]],
    n_splits: int = 5
) -> List[Dict[str, Any]]:
    """
    Test all parameter combinations in grid
    
    Returns:
        List of results, sorted by best score
    """
    results = []
    
    # Get all combinations
    param_names = list(param_grid.keys())
    param_values = list(param_grid.values())
    combinations = list(product(*param_values))
    
    total_combinations = len(combinations)
    print(f"\n[GRID SEARCH] Testing {total_combinations} parameter combinations...")
    print(f"  Using {n_splits}-fold cross-validation")
    print(f"  This may take a while...\n")
    
    start_time = time.time()
    
    for i, combo in enumerate(combinations, 1):
        params = dict(zip(param_names, combo))
        
        # Build XGBoost params
        xgb_params = {
            'objective': 'reg:squarederror',
            'eval_metric': 'rmse',
            **params
        }
        
        print(f"[{i}/{total_combinations}] Testing: {params}")
        
        try:
            # Evaluate with CV
            metrics = evaluate_model_cv(X, y, xgb_params, n_splits=n_splits)
            
            result = {
                'parameters': params,
                'metrics': metrics,
                'score': metrics['r2']  # Primary metric for ranking
            }
            
            results.append(result)
            
            print(f"  MAE: {metrics['mae']:.3f} ± {metrics['mae_std']:.3f}")
            print(f"  RMSE: {metrics['rmse']:.3f} ± {metrics['rmse_std']:.3f}")
            print(f"  R²: {metrics['r2']:.3f} ± {metrics['r2_std']:.3f}")
            print(f"  Over/Under Acc: {metrics['over_under_accuracy']:.3f} ± {metrics['over_under_accuracy_std']:.3f}")
            print()
            
        except Exception as e:
            print(f"  [ERROR] Failed: {e}\n")
            continue
    
    elapsed = time.time() - start_time
    print(f"[OK] Completed in {elapsed/60:.1f} minutes")
    
    # Sort by score (R²)
    results.sort(key=lambda x: x['score'], reverse=True)
    
    return results


def save_results(results: List[Dict], output_file: str):
    """Save tuning results to JSON"""
    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Convert numpy types to native Python types for JSON
    def convert_to_json(obj):
        if isinstance(obj, np.integer):
            return int(obj)
        elif isinstance(obj, np.floating):
            return float(obj)
        elif isinstance(obj, np.ndarray):
            return obj.tolist()
        elif isinstance(obj, dict):
            return {k: convert_to_json(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [convert_to_json(item) for item in obj]
        return obj
    
    json_results = convert_to_json(results)
    
    with open(output_path, 'w') as f:
        json.dump(json_results, f, indent=2)
    
    print(f"[SAVE] Results saved to {output_file}")


def train_final_model(
    X: np.ndarray,
    y: np.ndarray,
    feature_names: List[str],
    best_params: Dict[str, Any],
    output_file: str,
    test_size: float = 0.2
):
    """Train final model with best parameters"""
    from sklearn.model_selection import train_test_split
    
    print(f"\n[TRAIN] Training final model with best parameters...")
    print(f"  Parameters: {best_params}")
    
    # Split data
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=test_size, random_state=42
    )
    
    # Build XGBoost params
    xgb_params = {
        'objective': 'reg:squarederror',
        'eval_metric': 'rmse',
        **best_params
    }
    
    # Train
    dtrain = xgb.DMatrix(X_train, label=y_train)
    dtest = xgb.DMatrix(X_test, label=y_test)
    
    model = xgb.train(
        xgb_params,
        dtrain,
        num_boost_round=200,  # More rounds for final model
        evals=[(dtrain, 'train'), (dtest, 'test')],
        early_stopping_rounds=20,
        verbose_eval=10
    )
    
    # Evaluate
    train_pred = model.predict(dtrain)
    test_pred = model.predict(dtest)
    
    train_mae = mean_absolute_error(y_train, train_pred)
    train_rmse = np.sqrt(mean_squared_error(y_train, train_pred))
    train_r2 = r2_score(y_train, train_pred)
    
    test_mae = mean_absolute_error(y_test, test_pred)
    test_rmse = np.sqrt(mean_squared_error(y_test, test_pred))
    test_r2 = r2_score(y_test, test_pred)
    
    # Over/Under accuracy
    y_avg = np.mean(y_train)
    test_actual_over = (y_test > y_avg).astype(int)
    test_pred_over = (test_pred > y_avg).astype(int)
    test_over_under_acc = np.mean(test_actual_over == test_pred_over)
    
    print(f"\n[RESULTS] Final Model Performance:")
    print(f"  Train MAE: {train_mae:.3f}")
    print(f"  Train RMSE: {train_rmse:.3f}")
    print(f"  Train R²: {train_r2:.3f}")
    print(f"  Test MAE: {test_mae:.3f}")
    print(f"  Test RMSE: {test_rmse:.3f}")
    print(f"  Test R²: {test_r2:.3f}")
    print(f"  Test Over/Under Accuracy: {test_over_under_acc:.3f}")
    
    # Feature importance
    importance = model.get_score(importance_type='gain')
    feature_importance = {
        feature_names[int(f.replace('f', ''))]: importance[f]
        for f in importance.keys()
    }
    
    # Save model
    import pickle
    model_data = {
        'model': model,
        'feature_names': feature_names,
        'feature_importance': feature_importance,
        'parameters': best_params,
        'train_metrics': {
            'mae': float(train_mae),
            'rmse': float(train_rmse),
            'r2': float(train_r2)
        },
        'test_metrics': {
            'mae': float(test_mae),
            'rmse': float(test_rmse),
            'r2': float(test_r2),
            'over_under_accuracy': float(test_over_under_acc)
        },
        'trained_at': datetime.now().isoformat()
    }
    
    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_path, 'wb') as f:
        pickle.dump(model_data, f)
    
    print(f"\n[SAVE] Final model saved to {output_file}")
    
    return model, model_data


def main():
    print("=" * 70)
    print("HYPERPARAMETER TUNING FOR XGBOOST MODEL")
    print("=" * 70)
    
    # Find training data file - prioritize larger datasets
    training_dir = Path("backend/data/ml_training")
    data_files = [
        training_dir / "training_data_points_fyp_datasets.json",
        training_dir / "training_data_points_simple.json",
        training_dir / "training_data_points_enhanced.json"
    ]
    
    # Find the dataset with most samples
    data_file = None
    max_samples = 0
    
    for f in data_files:
        if f.exists():
            try:
                with open(f, 'r', encoding='utf-8') as file:
                    data = json.load(file)
                    sample_count = len(data) if isinstance(data, list) else 0
                    if sample_count > max_samples:
                        max_samples = sample_count
                        data_file = f
            except:
                continue
    
    if not data_file:
        print("\n[ERROR] No training data file found!")
        print("  Expected one of:")
        for f in data_files:
            print(f"    - {f}")
        return
    
    print(f"\n[INFO] Using training data: {data_file.name} ({max_samples} samples)")
    
    # Load data
    try:
        X, y, feature_names = load_training_data(str(data_file))
    except Exception as e:
        print(f"\n[ERROR] Failed to load data: {e}")
        return
    
    if len(X) < 100:
        print(f"\n[WARNING] Only {len(X)} samples available. Need at least 100 for reliable tuning.")
        print("  Results may not be optimal. Consider collecting more data first.")
        print("  Continuing with available data...")
    
    # Define parameter grid
    # Start with a focused grid to find good ranges
    print("\n[CONFIG] Parameter Grid:")
    param_grid = {
        'max_depth': [4, 5, 6, 7, 8],
        'learning_rate': [0.05, 0.1, 0.15, 0.2],
        'subsample': [0.7, 0.8, 0.9],
        'colsample_bytree': [0.7, 0.8, 0.9],
        'min_child_weight': [1, 3, 5],
        'gamma': [0, 0.1, 0.2]
    }
    
    total_combos = 1
    for v in param_grid.values():
        total_combos *= len(v)
    
    print(f"  Total combinations: {total_combos}")
    print(f"  Estimated time: {total_combos * 2 / 60:.1f} - {total_combos * 5 / 60:.1f} minutes")
    
    # Ask user if they want to proceed (non-interactive mode for automation)
    print("\n[INFO] This will test all combinations with 5-fold CV")
    print("[INFO] Starting automatically...")
    proceed = True
    
    # Run grid search
    results = test_parameter_combinations(X, y, param_grid, n_splits=5)
    
    if not results:
        print("\n[ERROR] No successful results!")
        return
    
    # Save results
    results_file = training_dir / "hyperparameter_tuning_results.json"
    save_results(results, str(results_file))
    
    # Show top 10 results
    print("\n" + "=" * 70)
    print("TOP 10 PARAMETER COMBINATIONS")
    print("=" * 70)
    
    for i, result in enumerate(results[:10], 1):
        print(f"\n{i}. Score (R²): {result['score']:.4f}")
        print(f"   Parameters: {result['parameters']}")
        print(f"   MAE: {result['metrics']['mae']:.3f} ± {result['metrics']['mae_std']:.3f}")
        print(f"   RMSE: {result['metrics']['rmse']:.3f} ± {result['metrics']['rmse_std']:.3f}")
        print(f"   R²: {result['metrics']['r2']:.3f} ± {result['metrics']['r2_std']:.3f}")
        print(f"   Over/Under Acc: {result['metrics']['over_under_accuracy']:.3f} ± {result['metrics']['over_under_accuracy_std']:.3f}")
    
    # Get best parameters
    best_result = results[0]
    best_params = best_result['parameters']
    
    print("\n" + "=" * 70)
    print("BEST PARAMETERS")
    print("=" * 70)
    print(f"  {best_params}")
    print(f"  R² Score: {best_result['score']:.4f}")
    print(f"  MAE: {best_result['metrics']['mae']:.3f}")
    print(f"  RMSE: {best_result['metrics']['rmse']:.3f}")
    print(f"  Over/Under Accuracy: {best_result['metrics']['over_under_accuracy']:.3f}")
    
    # Train final model automatically
    train_final = True
    if train_final:
        model_dir = Path("backend/data/ml_models")
        model_file = model_dir / "xgboost_tuned_best.pkl"
        
        train_final_model(
            X, y, feature_names,
            best_params,
            str(model_file)
        )
        
        print("\n" + "=" * 70)
        print("TUNING COMPLETE!")
        print("=" * 70)
        print(f"  Best model saved to: {model_file}")
        print(f"  Results saved to: {results_file}")
        print("\n  Next steps:")
        print("  1. Review the tuning results")
        print("  2. Update ml_model.py to use best parameters")
        print("  3. Test the model on new predictions")


if __name__ == "__main__":
    main()

