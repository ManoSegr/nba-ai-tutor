"""
Monitor training data collection progress
"""
import time
from pathlib import Path

print("Monitoring training data collection...")
print("Press Ctrl+C to stop monitoring")
print("=" * 60)

output_file = Path("backend/data/ml_training/training_data_points_fyp_datasets.json")

check_count = 0
while True:
    check_count += 1
    print(f"\n[CHECK #{check_count}] {time.strftime('%H:%M:%S')}")
    
    if output_file.exists():
        import json
        try:
            with open(output_file, 'r') as f:
                data = json.load(f)
            print(f"[OK] Collection COMPLETE!")
            print(f"   Samples collected: {len(data)}")
            if data:
                features = [k for k in data[0].keys() if not k.startswith('actual_')]
                print(f"   Features per sample: {len(features)}")
                print(f"   First sample player PPG: {data[0].get('player_ppg_last_10', 0):.1f}")
            print("\n" + "=" * 60)
            break
        except Exception as e:
            print(f"[WARNING] File exists but error reading: {e}")
    else:
        print(f"[IN PROGRESS] Still collecting...")
        print(f"   Waiting for: {output_file.name}")
    
    time.sleep(30)  # Check every 30 seconds

