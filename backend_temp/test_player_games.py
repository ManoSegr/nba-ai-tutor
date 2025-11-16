"""Test script to debug why player games are not found"""
import pandas as pd
from pathlib import Path

datasets_dir = Path(r"C:\Users\Manos\FYP_Final\nba_data\datasets")
player_id = 1630208

print(f"Testing player {player_id}...")
print("=" * 70)

# Check each season
for season in ['2017', '2018', '2019', '2020', '2021', '2022', '2023', '2024']:
    file = datasets_dir / f"matchups_{season}.csv"
    if file.exists():
        print(f"\nSeason {season}:")
        try:
            df = pd.read_csv(file, nrows=200000, low_memory=False)
            print(f"  Total rows: {len(df)}")
            print(f"  Columns: {df.columns.tolist()[:10]}")
            
            if 'person_id' in df.columns:
                unique_ids = df['person_id'].unique()
                print(f"  Unique person_ids: {len(unique_ids)}")
                print(f"  Sample IDs: {unique_ids[:10].tolist()}")
                
                matches = df[df['person_id'] == player_id]
                print(f"  Player {player_id} found: {len(matches)} rows")
                
                if len(matches) > 0:
                    print(f"  Sample game_ids: {matches['game_id'].unique()[:5].tolist()}")
                    break
        except Exception as e:
            print(f"  Error: {e}")

