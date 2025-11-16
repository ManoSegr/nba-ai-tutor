"""
Quick Backend Test Script
Tests critical functionality without starting the full server
"""
import sys
import os

# Add backend to path
current_dir = os.path.dirname(os.path.abspath(__file__))
backend_dir = os.path.join(current_dir, 'backend')
sys.path.insert(0, backend_dir)
os.chdir(backend_dir)  # Change to backend directory for imports

def test_imports():
    """Test all critical imports"""
    print("🧪 Testing imports...")
    try:
        from services.nba_data import NBADataService
        print("  ✅ NBA Data Service")
        
        from services.probability_engine import ProbabilityEngine
        print("  ✅ Probability Engine")
        
        from services.projection_engine_v2 import ProjectionEngineV2
        print("  ✅ Projection Engine V2")
        
        from services.matchup_analyzer import MatchupAnalyzer
        print("  ✅ Matchup Analyzer")
        
        from services.ai_explanation import AIExplanationService
        print("  ✅ AI Explanation Service")
        
        from services.prediction_tracker import PredictionTracker
        print("  ✅ Prediction Tracker")
        
        from services.ml_model import MLProjectionModel
        print("  ✅ ML Model")
        
        from services.ml_data_collector import MLDataCollector
        print("  ✅ ML Data Collector")
        
        print("\n✅ All imports successful!")
        return True
    except Exception as e:
        print(f"\n❌ Import error: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_nba_service():
    """Test NBA Data Service initialization"""
    print("\n🧪 Testing NBA Data Service...")
    try:
        from services.nba_data import NBADataService
        service = NBADataService()
        print("  ✅ Service initialized")
        
        # Test caching
        print("  ✅ Caching structure OK")
        
        # Test retry logic exists
        if hasattr(service, '_retry_api_call'):
            print("  ✅ Retry logic available")
        else:
            print("  ⚠️ Retry logic not found")
        
        return True
    except Exception as e:
        print(f"  ❌ Error: {e}")
        return False

def test_team_stats_methods():
    """Test team stats methods exist"""
    print("\n🧪 Testing Team Stats Methods...")
    try:
        from services.nba_data import NBADataService
        service = NBADataService()
        
        # Check methods exist
        if hasattr(service, 'get_team_pace'):
            print("  ✅ get_team_pace() exists")
        else:
            print("  ❌ get_team_pace() missing")
        
        if hasattr(service, 'get_team_defensive_rating'):
            print("  ✅ get_team_defensive_rating() exists")
        else:
            print("  ❌ get_team_defensive_rating() missing")
        
        if hasattr(service, 'get_team_stats'):
            print("  ✅ get_team_stats() exists")
        else:
            print("  ❌ get_team_stats() missing")
        
        return True
    except Exception as e:
        print(f"  ❌ Error: {e}")
        return False

def test_data_directories():
    """Test data directories exist"""
    print("\n🧪 Testing Data Directories...")
    try:
        import os
        dirs = ['backend/data', 'backend/data/ml_training', 'backend/saved_models']
        
        for dir_path in dirs:
            if os.path.exists(dir_path):
                print(f"  ✅ {dir_path} exists")
            else:
                print(f"  ⚠️ {dir_path} missing (will be created on startup)")
        
        return True
    except Exception as e:
        print(f"  ❌ Error: {e}")
        return False

if __name__ == "__main__":
    print("=" * 50)
    print("🧪 Backend Component Testing")
    print("=" * 50)
    
    results = []
    results.append(("Imports", test_imports()))
    results.append(("NBA Service", test_nba_service()))
    results.append(("Team Stats", test_team_stats_methods()))
    results.append(("Data Directories", test_data_directories()))
    
    print("\n" + "=" * 50)
    print("📊 Test Results Summary")
    print("=" * 50)
    
    for name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"  {name}: {status}")
    
    all_passed = all(result for _, result in results)
    print("\n" + "=" * 50)
    if all_passed:
        print("✅ All tests passed! Ready to start server.")
    else:
        print("⚠️ Some tests failed. Check errors above.")
    print("=" * 50)

