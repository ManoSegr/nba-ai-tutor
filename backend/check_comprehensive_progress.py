"""
Check progress of comprehensive training data collection
"""
import json
from pathlib import Path
from datetime import datetime

def main():
    print("=" * 70)
    print("COMPREHENSIVE TRAINING DATA COLLECTION - PROGRESS")
    print("=" * 70)
    
    # Check progress file
    progress_file = Path("data/ml_training/comprehensive_collection_progress.json")
    if progress_file.exists():
        try:
            with open(progress_file, 'r') as f:
                progress = json.load(f)
            
            processed = len(progress.get('processed_players', []))
            samples = progress.get('samples_collected', 0)
            total = progress.get('total_players', 0)
            last_update = progress.get('last_update', 'Unknown')
            
            print(f"\n[PROGRESS]")
            print(f"  Processed players: {processed}/{total}")
            if total > 0:
                pct = (processed / total) * 100
                print(f"  Progress: {pct:.1f}%")
            print(f"  Samples collected: {samples}")
            print(f"  Last update: {last_update}")
            
            if total > 0:
                remaining = total - processed
                print(f"  Remaining players: {remaining}")
        except Exception as e:
            print(f"[ERROR] Could not read progress file: {e}")
    else:
        print("\n[INFO] Progress file not created yet")
        print("  (Will be created after first 5 players are processed)")
    
    # Check temp file
    temp_file = Path("data/ml_training/training_data_comprehensive_temp.json")
    if temp_file.exists():
        try:
            size_mb = temp_file.stat().st_size / 1024 / 1024
            with open(temp_file, 'r') as f:
                data = json.load(f)
            samples = len(data)
            print(f"\n[TEMP FILE]")
            print(f"  File: {temp_file.name}")
            print(f"  Size: {size_mb:.2f} MB")
            print(f"  Samples: {samples}")
        except Exception as e:
            print(f"\n[ERROR] Could not read temp file: {e}")
    else:
        print("\n[INFO] Temp file not created yet")
    
    # Check final file
    final_file = Path("data/ml_training/training_data_comprehensive.json")
    if final_file.exists():
        try:
            size_mb = final_file.stat().st_size / 1024 / 1024
            with open(final_file, 'r') as f:
                data = json.load(f)
            samples = len(data)
            print(f"\n[FINAL FILE] ✅ COLLECTION COMPLETE!")
            print(f"  File: {final_file.name}")
            print(f"  Size: {size_mb:.2f} MB")
            print(f"  Samples: {samples}")
        except Exception as e:
            print(f"\n[ERROR] Could not read final file: {e}")
    else:
        print("\n[INFO] Final file not created yet (collection still running)")
    
    print("\n" + "=" * 70)
    print("Run this script anytime to check progress!")
    print("=" * 70)

if __name__ == "__main__":
    main()

