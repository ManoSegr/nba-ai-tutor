"""
Auto ML Model Training Script (Non-Interactive)
------------------------------------------------
Automatically trains ML model with default settings.
"""

import requests
import json
from datetime import date, timedelta

def print_section(title):
    """Print a formatted section header"""
    print("\n" + "=" * 60)
    print(title)
    print("=" * 60)

def check_backend():
    """Check if backend is running"""
    try:
        response = requests.get("http://localhost:8000/api/ml/status", timeout=5)
        if response.status_code == 200:
            print("✅ Backend is running")
            return True
        else:
            print(f"❌ Backend returned status {response.status_code}")
            return False
    except requests.exceptions.ConnectionError:
        print("❌ Cannot connect to backend. Is it running?")
        print("   Start backend with: python main.py")
        return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def collect_data(start_date: str, end_date: str, stat_type: str = "points"):
    """Collect training data"""
    print_section("Step 1: Collecting Training Data")
    
    url = "http://localhost:8000/api/ml/collect-data"
    payload = {
        "start_date": start_date,
        "end_date": end_date,
        "stat_type": stat_type,
        "player_ids": None
    }
    
    print(f"📅 Date range: {start_date} to {end_date}")
    print(f"📊 Stat type: {stat_type}")
    print(f"⏳ This may take several minutes...")
    
    try:
        response = requests.post(url, json=payload, timeout=600)  # 10 minute timeout
        
        if response.status_code == 200:
            result = response.json()
            samples = result.get('samples_collected', 0)
            print(f"\n✅ Collected {samples} training samples")
            return True, samples
        else:
            error = response.json().get('detail', 'Unknown error')
            print(f"\n❌ Error: {error}")
            return False, 0
            
    except requests.exceptions.Timeout:
        print("\n❌ Request timed out. Data collection may take longer than expected.")
        return False, 0
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return False, 0

def train_model(stat_type: str = "points", model_type: str = "xgboost"):
    """Train ML model"""
    print_section("Step 2: Training ML Model")
    
    url = "http://localhost:8000/api/ml/train-model"
    payload = {
        "stat_type": stat_type,
        "model_type": model_type,
        "train_test_split": 0.8
    }
    
    print(f"🤖 Model type: {model_type}")
    print(f"📊 Stat type: {stat_type}")
    print(f"⏳ Training in progress...")
    
    try:
        response = requests.post(url, json=payload, timeout=600)  # 10 minute timeout
        
        if response.status_code == 200:
            result = response.json()
            
            print(f"\n✅ Model trained successfully!")
            print(f"\n📊 Training Metrics:")
            train_metrics = result.get('train_metrics', {})
            print(f"   MAE: {train_metrics.get('mae', 0):.2f}")
            print(f"   RMSE: {train_metrics.get('rmse', 0):.2f}")
            
            print(f"\n📈 Test Metrics:")
            test_metrics = result.get('test_metrics', {})
            print(f"   MAE: {test_metrics.get('mae', 0):.2f}")
            print(f"   RMSE: {test_metrics.get('rmse', 0):.2f}")
            print(f"   R²: {test_metrics.get('r2', 0):.3f}")
            
            print(f"\n📦 Samples:")
            samples = result.get('samples', {})
            print(f"   Total: {samples.get('total', 0)}")
            print(f"   Train: {samples.get('train', 0)}")
            print(f"   Test: {samples.get('test', 0)}")
            
            top_features = result.get('top_features', [])
            if top_features:
                print(f"\n🔝 Top 5 Features:")
                for i, feat in enumerate(top_features[:5], 1):
                    print(f"   {i}. {feat['feature']}: {feat['importance']:.2f}")
            
            model_file = result.get('model_file', '')
            print(f"\n💾 Model saved to: {model_file}")
            
            return True
        else:
            error = response.json().get('detail', 'Unknown error')
            print(f"\n❌ Error: {error}")
            return False
            
    except requests.exceptions.Timeout:
        print("\n❌ Request timed out. Training may take longer than expected.")
        return False
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return False

def validate_model():
    """Validate trained model"""
    print_section("Step 3: Validating Model")
    
    url = "http://localhost:8000/api/ml/validate"
    
    try:
        response = requests.get(url, timeout=30)
        
        if response.status_code == 200:
            result = response.json()
            
            print(f"Overall Status: {result.get('overall_status', 'Unknown')}")
            print(f"\n✅ Model Available: {result.get('model_available', False)}")
            print(f"✅ Model Trained: {result.get('model_trained', False)}")
            print(f"✅ Feature Extraction: {result.get('feature_extraction_works', False)}")
            print(f"✅ Feature Matching: {result.get('feature_matching', False)}")
            print(f"✅ Prediction Pipeline: {result.get('prediction_works', False)}")
            
            warnings = result.get('warnings', [])
            if warnings:
                print(f"\n⚠️  Warnings:")
                for warning in warnings:
                    print(f"   - {warning}")
            
            errors = result.get('errors', [])
            if errors:
                print(f"\n❌ Errors:")
                for error in errors:
                    print(f"   - {error}")
            
            return result.get('model_trained', False) and result.get('prediction_works', False)
        else:
            print(f"❌ Validation failed: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def main():
    """Main training workflow"""
    print_section("ML Model Training Workflow (Auto)")
    
    # Check backend
    if not check_backend():
        return
    
    # Use default settings
    stat_type = "points"
    model_type = "xgboost"
    
    # Calculate date range (last 30 days)
    end_date = date.today()
    start_date = end_date - timedelta(days=30)
    
    print(f"\n📋 Using default settings:")
    print(f"   Stat type: {stat_type}")
    print(f"   Model type: {model_type}")
    print(f"   Date range: {start_date} to {end_date}")
    print(f"   (30 days of data)")
    
    # Step 1: Collect data
    success, samples = collect_data(str(start_date), str(end_date), stat_type)
    if not success:
        print("\n❌ Data collection failed. Cannot proceed with training.")
        return
    
    if samples < 100:
        print(f"\n⚠️  Warning: Only {samples} samples collected.")
        print("   This may not be enough for good results.")
        if samples < 50:
            print("   Training may fail. Consider collecting more data.")
            return
    
    # Step 2: Train model
    success = train_model(stat_type, model_type)
    if not success:
        print("\n❌ Training failed. Check error messages above.")
        return
    
    # Step 3: Validate model
    print("\n⏳ Validating model...")
    validated = validate_model()
    
    if validated:
        print_section("✅ Training Complete!")
        print("Your ML model is now trained and ready to use!")
        print("\nNext steps:")
        print("1. Check model status: GET /api/ml/status")
        print("2. Get player projections - ML predictions will now be included")
        print("3. Monitor accuracy: GET /api/accuracy/metrics")
    else:
        print_section("⚠️  Training Complete with Warnings")
        print("Model was trained but validation found some issues.")
        print("Check the warnings above.")

if __name__ == "__main__":
    main()

