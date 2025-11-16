"""
Quick Backend Test Script
Tests critical functionality without starting the full server
"""
import sys
import os

def test_imports():
    """Test all critical imports"""
    print("Testing imports...")
    try:
        from services.nba_data import NBADataService
        print("  [OK] NBA Data Service")
        
        from services.probability_engine import ProbabilityEngine
        print("  [OK] Probability Engine")
        
        from services.projection_engine_v2 import ProjectionEngineV2
        print("  [OK] Projection Engine V2")
        
        from services.matchup_analyzer import MatchupAnalyzer
        print("  [OK] Matchup Analyzer")
        
        from services.ai_explanation import AIExplanationService
        print("  [OK] AI Explanation Service")
        
        from services.prediction_tracker import PredictionTracker
        print("  [OK] Prediction Tracker")
        
        from services.ml_model import MLProjectionModel
        print("  [OK] ML Model")
        
        from services.ml_data_collector import MLDataCollector
        print("  [OK] ML Data Collector")
        
        print("\n[OK] All imports successful!")
        return True
    except Exception as e:
        print(f"\n[ERROR] Import error: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_nba_service():
    """Test NBA Data Service initialization"""
    print("\nTesting NBA Data Service...")
    try:
        from services.nba_data import NBADataService
        service = NBADataService()
        print("  [OK] Service initialized")
        
        # Test retry logic exists
        if hasattr(service, '_retry_api_call'):
            print("  [OK] Retry logic available")
        else:
            print("  [WARNING] Retry logic not found")
        
        return True
    except Exception as e:
        print(f"  [ERROR] Error: {e}")
        return False

def test_team_stats_methods():
    """Test team stats methods exist"""
    print("\nTesting Team Stats Methods...")
    try:
        from services.nba_data import NBADataService
        service = NBADataService()
        
        # Check methods exist
        if hasattr(service, 'get_team_pace'):
            print("  [OK] get_team_pace() exists")
        else:
            print("  [ERROR] get_team_pace() missing")
        
        if hasattr(service, 'get_team_defensive_rating'):
            print("  [OK] get_team_defensive_rating() exists")
        else:
            print("  [ERROR] get_team_defensive_rating() missing")
        
        if hasattr(service, 'get_team_stats'):
            print("  [OK] get_team_stats() exists")
        else:
            print("  [ERROR] get_team_stats() missing")
        
        return True
    except Exception as e:
        print(f"  [ERROR] Error: {e}")
        return False

def test_data_directories():
    """Test data directories exist"""
    print("\nTesting Data Directories...")
    try:
        dirs = ['data', 'data/ml_training', 'saved_models']
        
        for dir_path in dirs:
            if os.path.exists(dir_path):
                print(f"  [OK] {dir_path} exists")
            else:
                print(f"  [INFO] {dir_path} missing (will be created on startup)")
        
        return True
    except Exception as e:
        print(f"  [ERROR] Error: {e}")
        return False

if __name__ == "__main__":
    print("=" * 50)
    print("Backend Component Testing")
    print("=" * 50)
    
    results = []
    results.append(("Imports", test_imports()))
    results.append(("NBA Service", test_nba_service()))
    results.append(("Team Stats", test_team_stats_methods()))
    results.append(("Data Directories", test_data_directories()))
    
    print("\n" + "=" * 50)
    print("Test Results Summary")
    print("=" * 50)
    
    for name, result in results:
        status = "[PASS]" if result else "[FAIL]"
        print(f"  {name}: {status}")
    
    all_passed = all(result for _, result in results)
    print("\n" + "=" * 50)
    if all_passed:
        print("[OK] All tests passed! Ready to start server.")
        print("\nTo start the backend server, run:")
        print("  python main.py")
    else:
        print("[WARNING] Some tests failed. Check errors above.")
    print("=" * 50)

