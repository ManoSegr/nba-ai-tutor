"""
Detailed Progress Checker
-------------------------
Checks if the comprehensive training data collection script is making progress.
Shows if the script is stuck or actually working.
"""

import json
from pathlib import Path
from datetime import datetime
import os
import time

def check_progress():
    """Check detailed progress of the script"""
    
    print("=" * 70)
    print("DETAILED PROGRESS CHECK")
    print("=" * 70)
    
    # Check if process is running
    output_file = Path("comprehensive_output.txt")
    error_file = Path("comprehensive_errors.txt")
    progress_file = Path("backend/data/ml_training/comprehensive_collection_progress.json")
    temp_file = Path("backend/data/ml_training/training_data_comprehensive_temp.json")
    
    # Check output file
    if output_file.exists():
        output_size = output_file.stat().st_size
        output_mtime = datetime.fromtimestamp(output_file.stat().st_mtime)
        time_since_update = (datetime.now() - output_mtime).total_seconds()
        
        print(f"\n[OUTPUT FILE]")
        print(f"  Exists: Yes")
        print(f"  Size: {output_size:,} bytes")
        print(f"  Last modified: {output_mtime.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"  Time since last update: {time_since_update:.0f} seconds ({time_since_update/60:.1f} minutes)")
        
        if time_since_update > 300:  # 5 minutes
            print(f"  ⚠️  WARNING: No output for {time_since_update/60:.1f} minutes - script may be stuck!")
        elif time_since_update < 60:
            print(f"  ✅ Output updated recently - script is active!")
        else:
            print(f"  ⚠️  Output hasn't updated in {time_since_update/60:.1f} minutes")
        
        # Show last few lines
        try:
            with open(output_file, 'r', encoding='utf-8', errors='ignore') as f:
                lines = f.readlines()
                print(f"\n  Last 10 lines:")
                for line in lines[-10:]:
                    print(f"    {line.rstrip()}")
        except:
            pass
    else:
        print(f"\n[OUTPUT FILE] Not found")
    
    # Check progress file
    if progress_file.exists():
        try:
            with open(progress_file, 'r') as f:
                progress = json.load(f)
            
            processed_count = len(progress.get('processed_players', []))
            samples = progress.get('samples_collected', 0)
            progress_pct = progress.get('progress_pct', 0)
            last_update = progress.get('last_update', '')
            
            print(f"\n[PROGRESS FILE]")
            print(f"  Processed players: {processed_count}")
            print(f"  Samples collected: {samples:,}")
            print(f"  Progress: {progress_pct}%")
            print(f"  Last update: {last_update}")
            
            # Check if progress file was updated recently
            progress_mtime = datetime.fromtimestamp(progress_file.stat().st_mtime)
            time_since_progress = (datetime.now() - progress_mtime).total_seconds()
            
            if time_since_progress < 600:  # 10 minutes
                print(f"  ✅ Progress file updated {time_since_progress/60:.1f} minutes ago - script is working!")
            else:
                print(f"  ⚠️  Progress file not updated in {time_since_progress/60:.1f} minutes")
        except Exception as e:
            print(f"\n[PROGRESS FILE] Error reading: {e}")
    else:
        print(f"\n[PROGRESS FILE] Not created yet (will be created after first 5 players)")
        print(f"  ⚠️  If script has been running > 30 minutes, it may be stuck on first player")
    
    # Check temp file
    if temp_file.exists():
        temp_size = temp_file.stat().st_size
        temp_mtime = datetime.fromtimestamp(temp_file.stat().st_mtime)
        time_since_temp = (datetime.now() - temp_mtime).total_seconds()
        
        print(f"\n[TEMP DATA FILE]")
        print(f"  Exists: Yes")
        print(f"  Size: {temp_size:,} bytes ({temp_size / (1024*1024):.2f} MB)")
        print(f"  Last modified: {temp_mtime.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"  Time since last update: {time_since_temp:.0f} seconds ({time_since_temp/60:.1f} minutes)")
        
        if time_since_temp < 600:  # 10 minutes
            print(f"  ✅ Temp file updated recently - script is saving data!")
        else:
            print(f"  ⚠️  Temp file not updated in {time_since_temp/60:.1f} minutes")
        
        # Try to count samples
        try:
            with open(temp_file, 'r') as f:
                temp_data = json.load(f)
                print(f"  Samples in file: {len(temp_data):,}")
        except:
            pass
    else:
        print(f"\n[TEMP DATA FILE] Not created yet")
    
    # Check error file
    if error_file.exists():
        error_size = error_file.stat().st_size
        if error_size > 0:
            print(f"\n[ERROR FILE]")
            print(f"  ⚠️  WARNING: Error file has {error_size} bytes!")
            print(f"  Last 5 lines:")
            try:
                with open(error_file, 'r', encoding='utf-8', errors='ignore') as f:
                    lines = f.readlines()
                    for line in lines[-5:]:
                        print(f"    {line.rstrip()}")
            except:
                pass
        else:
            print(f"\n[ERROR FILE] Empty (no errors)")
    else:
        print(f"\n[ERROR FILE] Not found")
    
    # Summary
    print(f"\n" + "=" * 70)
    print("SUMMARY")
    print("=" * 70)
    
    # Determine status
    is_working = False
    warnings = []
    
    if output_file.exists():
        output_mtime = datetime.fromtimestamp(output_file.stat().st_mtime)
        time_since_update = (datetime.now() - output_mtime).total_seconds()
        if time_since_update < 300:  # 5 minutes
            is_working = True
        else:
            warnings.append(f"Output not updated in {time_since_update/60:.1f} minutes")
    
    if progress_file.exists():
        progress_mtime = datetime.fromtimestamp(progress_file.stat().st_mtime)
        time_since_progress = (datetime.now() - progress_mtime).total_seconds()
        if time_since_progress < 600:  # 10 minutes
            is_working = True
        else:
            warnings.append(f"Progress not updated in {time_since_progress/60:.1f} minutes")
    
    if temp_file.exists():
        temp_mtime = datetime.fromtimestamp(temp_file.stat().st_mtime)
        time_since_temp = (datetime.now() - temp_mtime).total_seconds()
        if time_since_temp < 600:  # 10 minutes
            is_working = True
        else:
            warnings.append(f"Temp file not updated in {time_since_temp/60:.1f} minutes")
    
    if is_working:
        print("✅ SCRIPT IS WORKING - Files are being updated!")
    else:
        print("⚠️  SCRIPT MAY BE STUCK - No recent updates detected")
        if warnings:
            print("\nWarnings:")
            for warning in warnings:
                print(f"  - {warning}")
        print("\nRecommendation: Check if process is still running and consuming CPU")
    
    print("=" * 70)

if __name__ == "__main__":
    check_progress()

