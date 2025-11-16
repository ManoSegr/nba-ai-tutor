"""
Run comprehensive training data collection with better logging
"""
import subprocess
import sys
from pathlib import Path

print("=" * 70)
print("STARTING COMPREHENSIVE TRAINING DATA COLLECTION")
print("=" * 70)
print("\nThis will:")
print("  - Process ALL seasons (2017-2024)")
print("  - Process ALL players (500+)")
print("  - Use Exact Data Policy (no defaults)")
print("  - Save progress every 5 players")
print("\nOutput will be saved to: comprehensive_collection_output.txt")
print("=" * 70)
print()

# Run the script and capture output
output_file = Path("comprehensive_collection_output.txt")
log_file = open(output_file, 'w', encoding='utf-8')

try:
    process = subprocess.Popen(
        [sys.executable, "create_comprehensive_training_data.py"],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
        universal_newlines=True
    )
    
    print(f"[STARTED] Process ID: {process.pid}")
    print(f"[LOG] Output being saved to: {output_file}")
    print("\nFirst 20 lines of output:\n")
    
    line_count = 0
    for line in process.stdout:
        log_file.write(line)
        log_file.flush()
        
        if line_count < 20:
            print(line, end='')
            line_count += 1
        elif line_count == 20:
            print("\n... (output continues in log file)")
            line_count += 1
    
    process.wait()
    log_file.close()
    
    print(f"\n[COMPLETE] Process finished with exit code: {process.returncode}")
    print(f"[LOG] Full output saved to: {output_file}")
    
except KeyboardInterrupt:
    print("\n[STOPPED] Process interrupted by user")
    process.terminate()
    log_file.close()
except Exception as e:
    print(f"\n[ERROR] {e}")
    log_file.close()

