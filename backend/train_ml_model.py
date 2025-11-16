"""
Quick ML Model Training Script
------------------------------
This script helps you train the ML model step by step.

Usage:
    python train_ml_model.py
"""

import requests
import json
from datetime import date, timedelta
from pathlib import Path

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
        "player_ids": None  # Collect for all players
    }
    
    print(f"📅 Date range: {start_date} to {end_date}")
    print(f"📊 Stat type: {stat_type}")
    print(f"⏳ This may take several minutes...")
    
    try:
        response = requests.post(url, json=payload, timeout=300)  # 5 minute timeout
        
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
        response = requests.post(url, json=payload, timeout=300)  # 5 minute timeout
        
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
    print_section("ML Model Training Workflow")
    
    # Check backend
    if not check_backend():
        return
    
    # Check if data already exists
    data_dir = Path("data/ml_training")
    existing_data = list(data_dir.glob("training_data_*.json")) if data_dir.exists() else []
    
    if existing_data:
        print(f"\n📁 Found {len(existing_data)} existing training data file(s)")
        use_existing = input("Use existing data? (y/n): ").lower() == 'y'
    else:
        use_existing = False
    
    # Step 1: Collect data (if needed)
    if not use_existing:
        # Calculate date range (last 30 days as example)
        end_date = date.today()
        start_date = end_date - timedelta(days=30)
        
        print(f"\n💡 Recommended: Collect at least 30 days of data for good results")
        print(f"   For better results, collect 60-90 days or entire season")
        
        custom_range = input("Use custom date range? (y/n): ").lower() == 'y'
        
        if custom_range:
            start_input = input(f"Start date (YYYY-MM-DD) [default: {start_date}]: ").strip()
            end_input = input(f"End date (YYYY-MM-DD) [default: {end_date}]: ").strip()
            
            if start_input:
                start_date = start_input
            if end_input:
                end_date = end_input
        
        stat_type = input("Stat type (points/rebounds/assists) [default: points]: ").strip() or "points"
        
        success, samples = collect_data(str(start_date), str(end_date), stat_type)
        if not success or samples < 100:
            print(f"\n⚠️  Warning: Only {samples} samples collected. Need at least 100 for good results.")
            if samples < 50:
                print("   Training may fail or produce poor results.")
                proceed = input("Continue anyway? (y/n): ").lower() == 'y'
                if not proceed:
                    return
    else:
        stat_type = input("Stat type (points/rebounds/assists) [default: points]: ").strip() or "points"
    
    # Step 2: Train model
    model_type = input("Model type (xgboost/neural_network) [default: xgboost]: ").strip() or "xgboost"
    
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

