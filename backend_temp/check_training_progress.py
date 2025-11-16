"""
Check Training Data Collection Progress
"""
import time
from pathlib import Path

print("Monitoring training data collection...")
print("=" * 60)

output_file = Path("backend/data/ml_training/training_data_points_fyp_datasets.json")

if output_file.exists():
    import json
    with open(output_file, 'r') as f:
        data = json.load(f)
    print(f"\n[OK] Collection COMPLETE!")
    print(f"   Samples collected: {len(data)}")
    if data:
        print(f"   Features per sample: {len([k for k in data[0].keys() if not k.startswith('actual_')])}")
        print(f"   First sample player PPG: {data[0].get('player_ppg_last_10', 0):.1f}")
else:
    print(f"\n[IN PROGRESS] Collection in progress...")
    print(f"   Output file: {output_file}")
    print(f"   Status: Waiting for script to complete")
    print(f"\n[INFO] The script is processing:")
    print(f"   - Loading player game logs from FYP datasets")
    print(f"   - Calculating advanced stats")
    print(f"   - Computing Elo ratings")
    print(f"   - Creating training features")
    print(f"\n   This takes a few minutes...")

print("\n" + "=" * 60)

