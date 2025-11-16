"""
Quick script to check if collection script is running
"""
import subprocess
import sys
from pathlib import Path
from datetime import datetime

print("=" * 70)
print("SCRIPT STATUS CHECK")
print("=" * 70)

# Check output files
output_file = Path("comprehensive_output.txt")
error_file = Path("comprehensive_errors.txt")

if output_file.exists():
    size = output_file.stat().st_size
    mtime = datetime.fromtimestamp(output_file.stat().st_mtime)
    print(f"\n[OUTPUT FILE]")
    print(f"  Exists: Yes")
    print(f"  Size: {size} bytes")
    print(f"  Last modified: {mtime.strftime('%Y-%m-%d %H:%M:%S')}")
    
    # Show last 20 lines
    with open(output_file, 'r', encoding='utf-8', errors='ignore') as f:
        lines = f.readlines()
        print(f"  Total lines: {len(lines)}")
        if lines:
            print(f"\n  Last 20 lines:")
            for line in lines[-20:]:
                print(f"    {line.rstrip()}")
else:
    print(f"\n[OUTPUT FILE] Not created yet")

if error_file.exists():
    size = error_file.stat().st_size
    print(f"\n[ERROR FILE]")
    print(f"  Exists: Yes")
    print(f"  Size: {size} bytes")
    if size > 0:
        with open(error_file, 'r', encoding='utf-8', errors='ignore') as f:
            errors = f.read()
            print(f"  Errors:")
            print(f"    {errors[:500]}")
else:
    print(f"\n[ERROR FILE] No errors (or not created yet)")

# Check progress file
progress_file = Path("data/ml_training/comprehensive_collection_progress.json")
if progress_file.exists():
    import json
    with open(progress_file, 'r') as f:
        progress = json.load(f)
    print(f"\n[PROGRESS FILE]")
    print(f"  Processed players: {len(progress.get('processed_players', []))}")
    print(f"  Samples collected: {progress.get('samples_collected', 0)}")
    print(f"  Last update: {progress.get('last_update', 'Unknown')}")
else:
    print(f"\n[PROGRESS FILE] Not created yet (will be created after first 5 players)")

print("\n" + "=" * 70)

