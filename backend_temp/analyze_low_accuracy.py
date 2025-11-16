"""
Analyze Why Accuracy is Low
----------------------------
Identifies issues and suggests improvements.
"""

import json
import numpy as np
from pathlib import Path

def analyze_data_quality():
    """Analyze training data quality"""
    training_dir = Path("backend/data/ml_training")
    
    # Find largest dataset
    data_files = [
        training_dir / "training_data_points_simple.json",
        training_dir / "training_data_points_enhanced.json",
        training_dir / "training_data_points_fyp_datasets.json"
    ]
    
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
        return None
    
    with open(data_file, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    # Analyze features
    sample = data[0]
    feature_names = [k for k in sample.keys() if not k.startswith('actual_')]
    
    # Check for missing/default values
    missing_features = []
    constant_features = []
    
    for feat in feature_names:
        values = [d.get(feat, None) for d in data]
        non_null = [v for v in values if v is not None]
        
        if len(non_null) < len(data) * 0.9:  # More than 10% missing
            missing_features.append(feat)
        
        if len(set(non_null)) <= 1:  # Constant value
            constant_features.append(feat)
    
    # Check target distribution
    targets = [d.get('actual_points', 0) for d in data]
    target_mean = np.mean(targets)
    target_std = np.std(targets)
    target_range = (min(targets), max(targets))
    
    return {
        'file': data_file.name,
        'samples': len(data),
        'features': len(feature_names),
        'feature_names': feature_names,
        'missing_features': missing_features,
        'constant_features': constant_features,
        'target_mean': target_mean,
        'target_std': target_std,
        'target_range': target_range
    }

def main():
    print("=" * 70)
    print("ANALYSIS: WHY IS ACCURACY LOW?")
    print("=" * 70)
    
    # Current accuracy
    print("\n[CURRENT ACCURACY]")
    print("-" * 70)
    print("  R² Score: 0.466 (46.6% variance explained)")
    print("  Test R²: 0.504 (50.4% variance explained)")
    print("  MAE: ~5.0 points")
    print("  Over/Under Accuracy: 74.2%")
    print("\n  [ISSUE] R² < 0.5 means model explains less than 50% of variance")
    
    # Data analysis
    print("\n" + "=" * 70)
    print("[DATA QUALITY ANALYSIS]")
    print("-" * 70)
    
    analysis = analyze_data_quality()
    if analysis:
        print(f"\n  Dataset: {analysis['file']}")
        print(f"  Samples: {analysis['samples']}")
        print(f"  Features: {analysis['features']}")
        
        # Issues
        issues = []
        
        if analysis['samples'] < 1000:
            issues.append(f"❌ TOO FEW SAMPLES: {analysis['samples']} samples is very small")
            issues.append(f"   → Need at least 10,000+ samples for good ML performance")
            issues.append(f"   → Current: {analysis['samples']} samples")
            issues.append(f"   → Recommended: 50,000+ samples")
        
        if analysis['samples'] < 5000:
            issues.append(f"⚠️  SMALL DATASET: {analysis['samples']} samples limits model learning")
            issues.append(f"   → More data = better generalization")
        
        if analysis['missing_features']:
            issues.append(f"⚠️  MISSING FEATURES: {len(analysis['missing_features'])} features have >10% missing values")
            issues.append(f"   → {', '.join(analysis['missing_features'][:5])}")
        
        if analysis['constant_features']:
            issues.append(f"⚠️  CONSTANT FEATURES: {len(analysis['constant_features'])} features have no variance")
            issues.append(f"   → {', '.join(analysis['constant_features'][:5])}")
        
        print(f"\n  [ISSUES FOUND]:")
        for issue in issues:
            print(f"    {issue}")
        
        # Target analysis
        print(f"\n  Target Distribution:")
        print(f"    Mean: {analysis['target_mean']:.2f} points")
        print(f"    Std: {analysis['target_std']:.2f} points")
        print(f"    Range: {analysis['target_range'][0]:.1f} - {analysis['target_range'][1]:.1f} points")
        
        if analysis['target_std'] < 5:
            print(f"    ⚠️  Low variance in targets - harder to predict")
    
    # Solutions
    print("\n" + "=" * 70)
    print("[SOLUTIONS TO IMPROVE ACCURACY]")
    print("-" * 70)
    
    print("\n  1. COLLECT MUCH MORE DATA (CRITICAL)")
    print("     → Current: 870 samples")
    print("     → Target: 50,000+ samples")
    print("     → Action: Run comprehensive data collection:")
    print("        python backend/create_training_data_from_fyp_datasets.py")
    print("     → This will collect ALL players, ALL seasons, ALL games")
    print("     → Expected time: 4-8 hours")
    print("     → Expected samples: 50,000-200,000+")
    
    print("\n  2. IMPROVE FEATURE ENGINEERING")
    print("     → Add more advanced stats")
    print("     → Add matchup-specific features")
    print("     → Add player form indicators")
    print("     → Add team chemistry metrics")
    print("     → Add injury/rest impact features")
    
    print("\n  3. TRY DIFFERENT MODEL ARCHITECTURES")
    print("     → Current: XGBoost (good but may need more data)")
    print("     → Try: LightGBM (faster, sometimes better)")
    print("     → Try: Neural Networks (with more data)")
    print("     → Try: Ensemble of multiple models")
    
    print("\n  4. FEATURE SELECTION")
    print("     → Remove constant/missing features")
    print("     → Use feature importance to select best features")
    print("     → Remove redundant features")
    
    print("\n  5. DATA PREPROCESSING")
    print("     → Handle missing values better")
    print("     → Normalize/standardize features")
    print("     → Remove outliers")
    print("     → Balance dataset (if needed)")
    
    # Priority actions
    print("\n" + "=" * 70)
    print("[PRIORITY ACTIONS]")
    print("-" * 70)
    
    print("\n  🔴 CRITICAL (Do First):")
    print("     1. Collect comprehensive dataset (50,000+ samples)")
    print("        → This is the #1 issue - not enough data!")
    print("        → Run: python backend/create_training_data_from_fyp_datasets.py")
    
    print("\n  🟡 HIGH PRIORITY (Do Next):")
    print("     2. Retrain model with more data")
    print("     3. Re-run hyperparameter tuning with larger dataset")
    print("     4. Add more features (matchup history, advanced stats)")
    
    print("\n  🟢 MEDIUM PRIORITY (After data collection):")
    print("     5. Try different models (LightGBM, Neural Networks)")
    print("     6. Feature selection and engineering")
    print("     7. Ensemble methods")
    
    # Expected improvements
    print("\n" + "=" * 70)
    print("[EXPECTED IMPROVEMENTS]")
    print("-" * 70)
    
    print("\n  With 50,000+ samples:")
    print("    Current R²: 0.466")
    print("    Expected R²: 0.60-0.75 (30-60% improvement)")
    print("    Current MAE: 5.0 points")
    print("    Expected MAE: 3.5-4.0 points (20-30% improvement)")
    print("    Current Over/Under: 74.2%")
    print("    Expected Over/Under: 78-82% (5-10% improvement)")
    
    print("\n  With 100,000+ samples + better features:")
    print("    Expected R²: 0.70-0.80")
    print("    Expected MAE: 3.0-3.5 points")
    print("    Expected Over/Under: 80-85%")
    
    print("\n" + "=" * 70)
    print("[CONCLUSION]")
    print("-" * 70)
    print("\n  The main issue is INSUFFICIENT DATA (870 samples).")
    print("  ML models need thousands of samples to learn patterns.")
    print("  Collect comprehensive dataset first, then retrain.")
    print("\n  Next step: Run comprehensive data collection script")
    print("=" * 70)

if __name__ == "__main__":
    main()

