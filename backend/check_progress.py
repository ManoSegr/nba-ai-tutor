"""Quick script to check the progress of comprehensive training data collection"""
import json
from pathlib import Path
from datetime import datetime

print("=" * 70)
print("COMPREHENSIVE TRAINING DATA COLLECTION - PROGRESS")
print("=" * 70)

# Check if script is running
progress_file = Path("comprehensive_collection_progress.json")
temp_file = Path("training_data_comprehensive_temp.json")
output_file = Path("comprehensive_output.txt")
error_file = Path("comprehensive_errors.txt")

# Check output file
if output_file.exists():
    output_size = output_file.stat().st_size
    output_modified = datetime.fromtimestamp(output_file.stat().st_mtime)
    output_age = datetime.now() - output_modified
    
    print(f"\n[OUTPUT FILE]")
    print(f"  Size: {output_size:,} bytes")
    print(f"  Last modified: {output_modified.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"  Age: {output_age}")
    
    # Show last 10 lines
    try:
        with open(output_file, 'r', encoding='utf-8') as f:
            lines = f.readlines()
            if lines:
                print(f"\n  Last 10 lines:")
                for line in lines[-10:]:
                    print(f"    {line.rstrip()}")
    except:
        pass
else:
    print("\n[OUTPUT FILE] Not found")

# Check error file
if error_file.exists():
    error_size = error_file.stat().st_size
    if error_size > 0:
        print(f"\n[ERROR FILE]")
        print(f"  Size: {error_size:,} bytes")
        try:
            with open(error_file, 'r', encoding='utf-8') as f:
                errors = f.read()
                if errors.strip():
                    print(f"  Errors found:")
                    print(f"    {errors[:500]}")
        except:
            pass

# Check progress file
if progress_file.exists():
    try:
        with open(progress_file, 'r') as f:
            progress = json.load(f)
        
        processed = progress.get('processed_players', 0)
        total = progress.get('total_players', 0)
        percentage = (processed / total * 100) if total > 0 else 0
        
        print(f"\n[PROGRESS]")
        print(f"  Processed: {processed}/{total} players ({percentage:.1f}%)")
        print(f"  Remaining: {total - processed} players")
        
        if processed > 0:
            estimated_total_time = progress.get('estimated_total_time', 'N/A')
            print(f"  Estimated total time: {estimated_total_time}")
    except Exception as e:
        print(f"\n[PROGRESS] Error reading: {e}")
else:
    print(f"\n[PROGRESS] Progress file not found yet (will be created after first 5 players)")

# Check temp data file
if temp_file.exists():
    try:
        with open(temp_file, 'r') as f:
            data = json.load(f)
        
        sample_count = len(data) if isinstance(data, list) else 0
        file_size = temp_file.stat().st_size
        
        print(f"\n[DATA]")
        print(f"  Samples collected: {sample_count:,}")
        print(f"  File size: {file_size:,} bytes ({file_size / 1024 / 1024:.2f} MB)")
        
        if sample_count > 0 and isinstance(data, list):
            # Show sample features
            sample = data[0]
            print(f"  Features per sample: {len(sample)}")
            print(f"  Sample keys: {list(sample.keys())[:10]}...")
    except Exception as e:
        print(f"\n[DATA] Error reading: {e}")
else:
    print(f"\n[DATA] Temp data file not found yet")

print("\n" + "=" * 70)
print("To see live updates, run this script again in a few minutes")
print("=" * 70)

