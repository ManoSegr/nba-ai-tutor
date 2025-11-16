"""
Analyze Multi-Stat Support
---------------------------
Check what statistics the system can predict and what needs to be added.
"""

import json
from pathlib import Path

def check_stat_types_supported():
    """Check what stat types are supported in the codebase"""
    
    print("=" * 70)
    print("MULTI-STAT SUPPORT ANALYSIS")
    print("=" * 70)
    
    # Expected stat types from schema
    expected_stats = [
        "points", "rebounds", "assists", 
        "three_pointers", "steals", "blocks", 
        "turnovers", "minutes",
        # Team stats
        "team_points", "team_rebounds", "team_assists"
    ]
    
    print("\n[EXPECTED STAT TYPES]")
    print("-" * 70)
    print("  Player Stats:")
    for stat in expected_stats[:8]:
        print(f"    - {stat}")
    print("\n  Team Stats:")
    for stat in expected_stats[8:]:
        print(f"    - {stat}")
    
    # Check what's in training data
    print("\n" + "=" * 70)
    print("[CURRENT TRAINING DATA]")
    print("-" * 70)
    
    training_dir = Path("backend/data/ml_training")
    data_files = [
        training_dir / "training_data_points_simple.json",
        training_dir / "training_data_points_enhanced.json"
    ]
    
    for data_file in data_files:
        if data_file.exists():
            with open(data_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            if data:
                sample = data[0]
                actual_cols = [k for k in sample.keys() if k.startswith('actual_')]
                
                print(f"\n  File: {data_file.name}")
                print(f"    Samples: {len(data)}")
                print(f"    Actual columns: {actual_cols}")
                
                # Check what stats are collected
                if 'actual_points' in sample:
                    print(f"    ✅ Points collected")
                if 'actual_rebounds' in sample:
                    print(f"    ✅ Rebounds collected")
                if 'actual_assists' in sample:
                    print(f"    ✅ Assists collected")
                if 'actual_steals' in sample:
                    print(f"    ✅ Steals collected")
                if 'actual_blocks' in sample:
                    print(f"    ✅ Blocks collected")
                if 'actual_turnovers' in sample:
                    print(f"    ✅ Turnovers collected")
    
    # Check ML model support
    print("\n" + "=" * 70)
    print("[ML MODEL SUPPORT]")
    print("-" * 70)
    
    print("\n  Current Status:")
    print("    ❌ Training data collection: ONLY points")
    print("    ⚠️  ML model: Supports stat_type parameter but trained only on points")
    print("    ⚠️  Hyperparameter tuning: Done only for points")
    print("    ✅ Projection engine: Supports multiple stat types")
    print("    ✅ API: Supports stat_type parameter")
    
    # Issues
    print("\n" + "=" * 70)
    print("[ISSUES FOUND]")
    print("-" * 70)
    
    issues = [
        "❌ CRITICAL: Training data collection script only collects POINTS",
        "❌ CRITICAL: ML model trained only on points data",
        "❌ CRITICAL: Hyperparameter tuning done only for points",
        "⚠️  Missing: Training data for rebounds, assists, steals, blocks, turnovers",
        "⚠️  Missing: Team stat predictions (team points, rebounds, assists)",
        "⚠️  Missing: Multi-stat ML models (separate models per stat type)"
    ]
    
    for issue in issues:
        print(f"  {issue}")
    
    # Solutions
    print("\n" + "=" * 70)
    print("[SOLUTIONS]")
    print("-" * 70)
    
    print("\n  1. UPDATE TRAINING DATA COLLECTION")
    print("     → Modify create_training_data_from_fyp_datasets.py")
    print("     → Collect data for ALL stat types:")
    print("       - points, rebounds, assists")
    print("       - steals, blocks, turnovers")
    print("       - three_pointers, minutes")
    print("     → Save separate training files per stat type")
    print("     → OR: Save one file with all stats as features")
    
    print("\n  2. TRAIN MULTIPLE ML MODELS")
    print("     → Train separate model for each stat type:")
    print("       - xgboost_points.pkl")
    print("       - xgboost_rebounds.pkl")
    print("       - xgboost_assists.pkl")
    print("       - xgboost_steals.pkl")
    print("       - xgboost_blocks.pkl")
    print("       - xgboost_turnovers.pkl")
    print("     → Each model optimized for its stat type")
    
    print("\n  3. HYPERPARAMETER TUNING PER STAT")
    print("     → Run tuning for each stat type separately")
    print("     → Different stats may need different parameters")
    print("     → Points vs rebounds vs assists have different patterns")
    
    print("\n  4. ADD TEAM STAT PREDICTIONS")
    print("     → Collect team-level training data")
    print("     → Train team stat models")
    print("     → Predict team totals, spreads, etc.")
    
    print("\n" + "=" * 70)
    print("[PRIORITY ACTIONS]")
    print("-" * 70)
    
    print("\n  🔴 CRITICAL:")
    print("     1. Update training data collection to collect ALL stats")
    print("     2. Retrain ML models for each stat type")
    print("     3. Run hyperparameter tuning for each stat")
    
    print("\n  🟡 HIGH PRIORITY:")
    print("     4. Add team stat predictions")
    print("     5. Update API to use correct model per stat type")
    
    print("\n  🟢 MEDIUM PRIORITY:")
    print("     6. Add advanced stat predictions (PER, TS%, etc.)")
    print("     7. Add combo predictions (points+rebounds, etc.)")
    
    print("\n" + "=" * 70)
    print("[CONCLUSION]")
    print("-" * 70)
    print("\n  Current system only predicts POINTS.")
    print("  Need to expand to ALL player stats + team stats.")
    print("  This requires:")
    print("    - Multi-stat data collection")
    print("    - Multi-model training")
    print("    - Per-stat hyperparameter tuning")
    print("=" * 70)

if __name__ == "__main__":
    check_stat_types_supported()

