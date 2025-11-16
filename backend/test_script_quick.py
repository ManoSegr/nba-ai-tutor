"""
Quick test to verify script will run correctly
"""
import sys
from pathlib import Path

print("=" * 70)
print("QUICK SCRIPT VALIDATION TEST")
print("=" * 70)

# Test 1: Check imports
print("\n[TEST 1] Checking imports...")
try:
    from services.nba_data import NBADataService
    from services.dataset_loader import FYPDatasetLoader
    from services.elo_rating import EloRatingSystem
    from services.matchup_analyzer import MatchupAnalyzer
    from services.game_data_extractor import GameDataExtractor
    from services.rotowire_scraper import RotowireInjuryDatabase
    print("✅ All imports OK")
except Exception as e:
    print(f"❌ Import error: {e}")
    sys.exit(1)

# Test 2: Check datasets directory
print("\n[TEST 2] Checking datasets directory...")
datasets_dir = Path(r"C:\Users\Manos\FYP_Final\nba_data\datasets")
if datasets_dir.exists():
    matchup_files = list(datasets_dir.glob("matchups_*.csv"))
    print(f"✅ Datasets dir exists: {len(matchup_files)} matchup files found")
    if matchup_files:
        print(f"   First 3: {[f.name for f in matchup_files[:3]]}")
else:
    print(f"❌ Datasets dir not found: {datasets_dir}")
    sys.exit(1)

# Test 3: Check injury database
print("\n[TEST 3] Checking injury database...")
injury_db_path = Path("data/injury_database.json")
if injury_db_path.exists():
    import json
    with open(injury_db_path, 'r') as f:
        injury_data = json.load(f)
    print(f"✅ Injury database exists: {len(injury_data)} records")
else:
    print("⚠️  Injury database not found (will use defaults)")

# Test 4: Initialize services
print("\n[TEST 4] Initializing services...")
try:
    nba_service = NBADataService()
    fyp_loader = FYPDatasetLoader(str(datasets_dir))
    elo_system = EloRatingSystem()
    matchup_analyzer = MatchupAnalyzer()
    game_extractor = GameDataExtractor(str(datasets_dir))
    print("✅ All services initialized")
except Exception as e:
    print(f"❌ Service initialization error: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# Test 5: Get seasons
print("\n[TEST 5] Getting available seasons...")
try:
    seasons = fyp_loader.get_all_seasons()
    print(f"✅ Found {len(seasons)} seasons: {seasons}")
except Exception as e:
    print(f"❌ Error getting seasons: {e}")
    sys.exit(1)

# Test 6: Get sample player IDs
print("\n[TEST 6] Getting sample player IDs...")
try:
    if seasons:
        sample_season = seasons[0]
        player_ids = fyp_loader.get_player_ids_from_matchups(sample_season)
        print(f"✅ Found {len(player_ids)} players in season {sample_season}")
        if player_ids:
            print(f"   Sample player IDs: {player_ids[:5]}")
except Exception as e:
    print(f"❌ Error getting player IDs: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# Test 7: Check output directory
print("\n[TEST 7] Checking output directory...")
output_dir = Path("data/ml_training")
output_dir.mkdir(parents=True, exist_ok=True)
print(f"✅ Output directory ready: {output_dir}")

print("\n" + "=" * 70)
print("✅ ALL TESTS PASSED - Script should run correctly!")
print("=" * 70)
print("\nYou can now run:")
print("  python create_comprehensive_training_data.py")

