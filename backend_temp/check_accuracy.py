"""
Check Model Accuracy Metrics
-----------------------------
Shows accuracy metrics from hyperparameter tuning and trained models.
"""

import json
import pickle
from pathlib import Path
from datetime import datetime

def format_percentage(value):
    """Format as percentage"""
    return f"{value * 100:.2f}%"

def format_metric(value, decimals=3):
    """Format metric value"""
    return f"{value:.{decimals}f}"

def load_tuning_results():
    """Load hyperparameter tuning results"""
    results_file = Path("backend/data/ml_training/hyperparameter_tuning_results.json")
    if not results_file.exists():
        return None
    
    with open(results_file, 'r') as f:
        results = json.load(f)
    
    if not results:
        return None
    
    # Get best result
    best = results[0]
    return {
        'best_parameters': best['parameters'],
        'cv_metrics': best['metrics'],
        'total_combinations_tested': len(results)
    }

def load_trained_model():
    """Load trained model and get metrics"""
    model_file = Path("backend/data/ml_models/xgboost_tuned_best.pkl")
    if not model_file.exists():
        return None
    
    with open(model_file, 'rb') as f:
        model_data = pickle.load(f)
    
    return {
        'parameters': model_data.get('parameters', {}),
        'train_metrics': model_data.get('train_metrics', {}),
        'test_metrics': model_data.get('test_metrics', {}),
        'trained_at': model_data.get('trained_at', 'Unknown')
    }

def main():
    print("=" * 70)
    print("MODEL ACCURACY METRICS")
    print("=" * 70)
    
    # Load tuning results
    print("\n[HYPERPARAMETER TUNING RESULTS]")
    print("-" * 70)
    
    tuning = load_tuning_results()
    if tuning:
        print(f"\n  Total Combinations Tested: {tuning['total_combinations_tested']}")
        print(f"\n  Best Parameters:")
        for param, value in tuning['best_parameters'].items():
            print(f"    {param}: {value}")
        
        cv = tuning['cv_metrics']
        print(f"\n  Cross-Validation Metrics (5-fold):")
        print(f"    R² Score: {format_metric(cv['r2'])} ± {format_metric(cv['r2_std'])}")
        print(f"    MAE: {format_metric(cv['mae'])} ± {format_metric(cv['mae_std'])}")
        print(f"    RMSE: {format_metric(cv['rmse'])} ± {format_metric(cv['rmse_std'])}")
        print(f"    Over/Under Accuracy: {format_percentage(cv['over_under_accuracy'])} ± {format_percentage(cv['over_under_accuracy_std'])}")
    else:
        print("\n  No tuning results found")
    
    # Load trained model
    print("\n" + "=" * 70)
    print("[TRAINED MODEL PERFORMANCE]")
    print("-" * 70)
    
    model = load_trained_model()
    if model:
        print(f"\n  Model File: xgboost_tuned_best.pkl")
        print(f"  Trained At: {model['trained_at']}")
        
        train_metrics = model.get('train_metrics', {})
        test_metrics = model.get('test_metrics', {})
        
        if train_metrics:
            print(f"\n  Training Set Metrics:")
            print(f"    MAE: {format_metric(train_metrics.get('mae', 0))}")
            print(f"    RMSE: {format_metric(train_metrics.get('rmse', 0))}")
            print(f"    R²: {format_metric(train_metrics.get('r2', 0))}")
        
        if test_metrics:
            print(f"\n  Test Set Metrics:")
            print(f"    MAE: {format_metric(test_metrics.get('mae', 0))}")
            print(f"    RMSE: {format_metric(test_metrics.get('rmse', 0))}")
            print(f"    R²: {format_metric(test_metrics.get('r2', 0))}")
            if 'over_under_accuracy' in test_metrics:
                print(f"    Over/Under Accuracy: {format_percentage(test_metrics['over_under_accuracy'])}")
    else:
        print("\n  No trained model found")
    
    # Summary
    print("\n" + "=" * 70)
    print("[ACCURACY SUMMARY]")
    print("-" * 70)
    
    if tuning and model:
        cv = tuning['cv_metrics']
        test = model.get('test_metrics', {})
        
        print(f"\n  Best Cross-Validation Performance:")
        print(f"    R²: {format_metric(cv['r2'])} (explains {format_percentage(cv['r2'])} of variance)")
        print(f"    MAE: {format_metric(cv['mae'])} points (average error)")
        print(f"    RMSE: {format_metric(cv['rmse'])} points (root mean squared error)")
        print(f"    Over/Under Accuracy: {format_percentage(cv['over_under_accuracy'])}")
        
        if test:
            print(f"\n  Final Model Test Performance:")
            print(f"    R²: {format_metric(test.get('r2', 0))} (explains {format_percentage(test.get('r2', 0))} of variance)")
            print(f"    MAE: {format_metric(test.get('mae', 0))} points")
            print(f"    RMSE: {format_metric(test.get('rmse', 0))} points")
            if 'over_under_accuracy' in test:
                print(f"    Over/Under Accuracy: {format_percentage(test['over_under_accuracy'])}")
        
        # Interpretation
        print(f"\n  Interpretation:")
        r2 = cv['r2']
        if r2 > 0.5:
            print(f"    Excellent: R² > 0.5 means the model explains more than 50% of variance")
        elif r2 > 0.3:
            print(f"    Good: R² > 0.3 means the model explains more than 30% of variance")
        elif r2 > 0.1:
            print(f"    Fair: R² > 0.1 means the model explains more than 10% of variance")
        else:
            print(f"    Poor: R² < 0.1 means the model explains less than 10% of variance")
        
        mae = cv['mae']
        print(f"    Average prediction error: ±{format_metric(mae)} points")
        
        over_under = cv['over_under_accuracy']
        if over_under > 0.7:
            print(f"    Excellent: {format_percentage(over_under)} accuracy predicting over/under")
        elif over_under > 0.6:
            print(f"    Good: {format_percentage(over_under)} accuracy predicting over/under")
        else:
            print(f"    Fair: {format_percentage(over_under)} accuracy predicting over/under")
    
    print("\n" + "=" * 70)

if __name__ == "__main__":
    main()

