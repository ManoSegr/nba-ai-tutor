"""
Train ML Model from Training Data File
--------------------------------------
Trains the model directly from a training data file, without needing backend.

Usage:
    python backend/train_model_from_file.py
"""

import sys
from pathlib import Path

def main():
    """Train model from training data file"""
    print("=" * 60)
    print("Training ML Model from File")
    print("=" * 60)
    
    # Find training data file
    data_dir = Path("backend/data/ml_training")
    training_files = list(data_dir.glob("training_data_points*.json"))
    
    if not training_files:
        print("\n❌ No training data files found!")
        print("   Run: python backend/create_simple_training_data.py")
        return
    
    # Use the simple one (most recent)
    training_file = sorted(training_files, key=lambda x: x.stat().st_mtime, reverse=True)[0]
    print(f"\n📊 Using training data: {training_file.name}")
    
    # Import training functions
    try:
        from services.ml_training import train_model
        print("✅ Training functions loaded")
    except Exception as e:
        print(f"❌ Error importing training functions: {e}")
        import traceback
        traceback.print_exc()
        return
    
    # Train model
    print(f"\n🚀 Training XGBoost model...")
    print(f"   Data file: {training_file}")
    print(f"   This will take 1-2 minutes...")
    
    try:
        model, metrics = train_model(
            data_file=str(training_file),
            model_type="xgboost",
            test_size=0.2,
            output_dir="backend/saved_models"
        )
        
        print("\n" + "=" * 60)
        print("✅ Training Complete!")
        print("=" * 60)
        
        print(f"\n📊 Training Metrics:")
        print(f"   MAE: {metrics['train_mae']:.2f}")
        print(f"   RMSE: {metrics['train_rmse']:.2f}")
        
        print(f"\n📈 Test Metrics:")
        print(f"   MAE: {metrics['test_mae']:.2f}")
        print(f"   RMSE: {metrics['test_rmse']:.2f}")
        print(f"   R²: {metrics['test_r2']:.3f}")
        
        if 'feature_importance' in metrics and metrics['feature_importance']:
            print(f"\n🔝 Top 10 Features:")
            sorted_importance = sorted(metrics['feature_importance'].items(), key=lambda x: x[1], reverse=True)
            for i, (feature, score) in enumerate(sorted_importance[:10], 1):
                print(f"   {i}. {feature}: {score:.2f}")
        
        print(f"\n💾 Model saved to: backend/saved_models/")
        print(f"\n✅ Model is now trained and ready to use!")
        print(f"\n💡 Next steps:")
        print(f"   1. Restart backend to load the trained model")
        print(f"   2. Check model status: GET /api/ml/status")
        print(f"   3. Validate model: GET /api/ml/validate")
        print(f"   4. Get projections - ML predictions will now be included!")
        
    except Exception as e:
        print(f"\n❌ Training failed: {e}")
        import traceback
        traceback.print_exc()
        print(f"\n💡 Make sure XGBoost is installed: pip install xgboost")

if __name__ == "__main__":
    main()

