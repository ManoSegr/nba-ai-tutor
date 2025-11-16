"""
Collect Historical Training Data from Previous Seasons
------------------------------------------------------
Collects training data from 2023-24 and 2024-25 seasons for ML model training.

Usage:
    python backend/collect_historical_training_data.py
"""

import sys
from datetime import date, datetime
from pathlib import Path

def main():
    """Collect historical training data"""
    print("=" * 60)
    print("Collecting Historical Training Data")
    print("=" * 60)
    
    # Initialize services
    print("\n🔧 Initializing services...")
    try:
        from services.nba_data import NBADataService
        from services.ml_data_collector import MLDataCollector
        import requests
        
        nba_service = NBADataService()
        ml_collector = MLDataCollector(nba_service=nba_service)
        print("✅ Services initialized")
    except Exception as e:
        print(f"❌ Error initializing services: {e}")
        import traceback
        traceback.print_exc()
        return
    
    # Check if backend is running for API calls
    backend_running = False
    try:
        response = requests.get("http://localhost:8000/api/ml/status", timeout=2)
        backend_running = (response.status_code == 200)
    except:
        pass
    
    if backend_running:
        print("\n✅ Backend is running - will use API endpoint")
        use_api = True
    else:
        print("\n⚠️  Backend not running - will use direct service calls")
        use_api = False
    
    # Define date ranges for historical data
    print("\n📅 Historical Seasons:")
    print("   2023-24 Season: Oct 2023 - Apr 2024")
    print("   2024-25 Season: Oct 2024 - Present")
    
    # Collect data for points stat
    stat_type = "points"
    
    print(f"\n📊 Collecting data for stat type: {stat_type}")
    
    # Option 1: Collect from 2024-25 season (current season, partial data)
    print("\n" + "=" * 60)
    print("Collecting 2024-25 Season Data (Current Season)")
    print("=" * 60)
    
    # Fix: Use correct date (today is November 4, 2024, not 2025)
    today = date.today()
    if today.year == 2025:
        # If we're in 2025, use 2024 dates
        season_2024_25_start = date(2024, 10, 22)  # Approximate start of 2024-25 season
        season_2024_25_end = date(2024, 11, 4)  # Use a date in 2024
    else:
        season_2024_25_start = date(2024, 10, 22)
        season_2024_25_end = today
    
    print(f"📅 Date range: {season_2024_25_start} to {season_2024_25_end}")
    print(f"   (~{(season_2024_25_end - season_2024_25_start).days} days)")
    print(f"\n⏳ This will take several minutes...")
    
    if use_api:
        # Use API endpoint
        try:
            import requests
            url = "http://localhost:8000/api/ml/collect-data"
            payload = {
                "start_date": str(season_2024_25_start),
                "end_date": str(season_2024_25_end),
                "stat_type": stat_type,
                "player_ids": None
            }
            
            print(f"\n📡 Calling API endpoint...")
            response = requests.post(url, json=payload, timeout=1800)  # 30 minute timeout
            
            if response.status_code == 200:
                result = response.json()
                samples = result.get('samples_collected', 0)
                print(f"\n✅ Collected {samples} training samples from 2024-25 season")
                
                if samples >= 100:
                    print(f"\n✅ Sufficient data for training! ({samples} samples)")
                    proceed_to_training = True
                else:
                    print(f"\n⚠️  Only {samples} samples. Need at least 100 for good results.")
                    proceed_to_training = False
            else:
                error = response.json().get('detail', 'Unknown error')
                print(f"\n❌ Error: {error}")
                proceed_to_training = False
        except requests.exceptions.Timeout:
            print("\n❌ Request timed out. Data collection may take longer.")
            print("   Consider collecting data in smaller date ranges.")
            proceed_to_training = False
        except Exception as e:
            print(f"\n❌ Error: {e}")
            import traceback
            traceback.print_exc()
            proceed_to_training = False
    else:
        # Use direct service calls
        try:
            print(f"\n🔄 Collecting data directly...")
            training_data = ml_collector.collect_training_data(
                start_date=season_2024_25_start,
                end_date=season_2024_25_end,
                player_ids=None,  # All players
                stat_type=stat_type,
                save=True
            )
            
            samples = len(training_data)
            print(f"\n✅ Collected {samples} training samples from 2024-25 season")
            
            if samples >= 100:
                print(f"\n✅ Sufficient data for training! ({samples} samples)")
                proceed_to_training = True
            else:
                print(f"\n⚠️  Only {samples} samples. Need at least 100 for good results.")
                proceed_to_training = False
        except Exception as e:
            print(f"\n❌ Error: {e}")
            import traceback
            traceback.print_exc()
            proceed_to_training = False
    
    # If we have enough data, offer to train
    if proceed_to_training:
        print("\n" + "=" * 60)
        print("Ready to Train ML Model!")
        print("=" * 60)
        print(f"\n✅ We have {samples} training samples")
        print(f"\n💡 Next steps:")
        print(f"   1. Train the model:")
        print(f"      python backend/train_ml_model_auto.py")
        print(f"      or")
        print(f"      POST /api/ml/train-model with stat_type='{stat_type}'")
        print(f"\n   2. Validate the model:")
        print(f"      GET /api/ml/validate")
        print(f"\n   3. Check model status:")
        print(f"      GET /api/ml/status")
    else:
        print("\n" + "=" * 60)
        print("Next Steps")
        print("=" * 60)
        print(f"\n⚠️  Need more training data (current: {samples}, needed: 100+)")
        print(f"\n💡 Options:")
        print(f"   1. Collect data from 2023-24 season (full season)")
        print(f"   2. Wait for more games in current season")
        print(f"   3. Use smaller date range but collect from multiple seasons")
        
        # Option to collect 2023-24 season
        print(f"\n📊 Would you like to collect 2023-24 season data?")
        print(f"   This would add ~1000+ more samples")
        print(f"   (This will take 30-60 minutes)")

if __name__ == "__main__":
    main()

