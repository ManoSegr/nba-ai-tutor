"""
Check Progress of Complete Dataset Collection
"""
import json
from pathlib import Path
from datetime import datetime

def main():
    print("=" * 70)
    print("[PROGRESS] COMPLETE DATASET COLLECTION - PROGRESS CHECK")
    print("=" * 70)
    
    progress_file = Path("backend/data/ml_training/fyp_collection_progress.json")
    temp_file = Path("backend/data/ml_training/training_data_points_fyp_datasets_temp.json")
    final_file = Path("backend/data/ml_training/training_data_points_fyp_datasets.json")
    
    # Check final file
    if final_file.exists():
        print("\n✅ FINAL FILE EXISTS!")
        try:
            with open(final_file, 'r') as f:
                data = json.load(f)
            file_size_mb = final_file.stat().st_size / (1024 * 1024)
            print(f"   Samples: {len(data)}")
            print(f"   File size: {file_size_mb:.2f} MB")
            print(f"\n[OK] COLLECTION COMPLETE!")
            return
        except Exception as e:
            print(f"   Error reading file: {e}")
    
    # Check progress file
    if progress_file.exists():
        print("\n[PROGRESS] PROGRESS FILE:")
        try:
            with open(progress_file, 'r') as f:
                progress = json.load(f)
            
            processed = progress.get('processed_players', [])
            samples = progress.get('samples_collected', 0)
            total = progress.get('total_players', 0)
            pct = progress.get('progress_pct', 0)
            last_update = progress.get('last_update', 'Unknown')
            
            print(f"   Processed: {len(processed)}/{total} players ({pct}%)")
            print(f"   Samples collected: {samples:,}")
            print(f"   Last update: {last_update}")
            
            if total > 0:
                remaining = total - len(processed)
                print(f"   Remaining: {remaining} players")
                
        except Exception as e:
            print(f"   Error reading progress: {e}")
    else:
        print("\n[WAIT] No progress file yet - collection just started")
    
    # Check temp file
    if temp_file.exists():
        print("\n[TEMP] TEMP FILE:")
        try:
            with open(temp_file, 'r') as f:
                temp_data = json.load(f)
            temp_size_mb = temp_file.stat().st_size / (1024 * 1024)
            print(f"   Samples: {len(temp_data):,}")
            print(f"   File size: {temp_size_mb:.2f} MB")
            print(f"   (This is saved every 10 players)")
        except Exception as e:
            print(f"   Error reading temp file: {e}")
    else:
        print("\n[WAIT] No temp file yet - waiting for first save (10 players)")
    
    print("\n" + "=" * 70)
    print("[INFO] The script is running in the background.")
    print("[INFO] Run this again to check updated progress!")
    print("=" * 70)

if __name__ == "__main__":
    main()

