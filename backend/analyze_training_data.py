"""
Analyze Training Data
"""
import json
from pathlib import Path

data_file = Path("backend/data/ml_training/training_data_points_simple.json")

with open(data_file, 'r') as f:
    data = json.load(f)

print("\n" + "="*60)
print("📊 ML MODEL TRAINING DATA SUMMARY")
print("="*60)

print(f"\n✅ Total Samples: {len(data)}")
print(f"✅ Data Source: NBA API Player Game Logs")
print(f"✅ Collection Method: create_simple_training_data.py")

# Features
features = [k for k in data[0].keys() if not k.startswith('actual_')]
targets = [k for k in data[0].keys() if k.startswith('actual_')]

print(f"\n📈 Features ({len(features)} input features):")
print("  Player Stats:")
print("    - player_ppg_last_10: Average points per game (last 10)")
print("    - player_apg_last_10: Average assists per game (last 10)")
print("    - player_rpg_last_10: Average rebounds per game (last 10)")
print("    - player_avg_minutes_last_10: Average minutes (last 10)")
print("    - player_ppg_last_3: Average points (last 3 games)")
print("    - player_trend: Recent form trend")
print("\n  Advanced Stats:")
print("    - player_usage_rate: Usage percentage")
print("    - player_true_shooting_pct: True shooting percentage")
print("    - player_effective_fg_pct: Effective field goal percentage")
print("    - player_consistency_rating: Consistency rating (0-2)")
print("\n  Game Context:")
print("    - game_pace: Game pace")
print("    - opponent_defensive_rating: Opponent defensive rating")
print("    - opponent_rank_vs_position: Opponent rank vs position")
print("    - is_home_game: Home (1) or Away (0)")
print("    - days_rest: Days of rest")
print("\n  Team Context:")
print("    - team_pace: Team pace")
print("    - team_offensive_rating: Team offensive rating")
print("\n  Additional:")
print("    - injury_status: Injury status (0=healthy)")
print("    - day_of_week: Day of week (0-6)")
print("    - month: Month (1-12)")
print("    - days_since_season_start: Days since season start")

print(f"\n🎯 Target Variables ({len(targets)}):")
print("    - actual_points: Actual points scored in the game")
print("    - actual_points_over_line: Binary (1=over, 0=under)")

# Sample statistics
sample = data[0]
print(f"\n📋 Sample Data Point:")
print(f"    Player PPG (last 10): {sample['player_ppg_last_10']:.1f}")
print(f"    Player Minutes: {sample['player_avg_minutes_last_10']:.1f}")
print(f"    Usage Rate: {sample['player_usage_rate']:.1f}%")
print(f"    True Shooting %: {sample['player_true_shooting_pct']:.1f}%")
print(f"    Home Game: {'Yes' if sample['is_home_game'] else 'No'}")
print(f"    Days Rest: {sample['days_rest']}")
print(f"    Actual Points: {sample['actual_points']:.1f}")
print(f"    Over Line: {'Yes' if sample['actual_points_over_line'] else 'No'}")

# Data collection info
print(f"\n📅 Data Collection:")
print("    - Method: Historical game logs from NBA API")
print("    - Players: ~100 active players")
print("    - Games per player: Last 20 games")
print("    - Time period: Recent NBA games (2024-2025 season)")
print("    - Processing: Each game used as a sample with features from previous 10 games")

print(f"\n✅ Model Type: XGBoost")
print(f"✅ Model File: saved_models/xgboost_training_data_points_simple.pkl")
print("\n" + "="*60)

