"""
Prepare script for cloud deployment
Updates Windows paths to Linux paths
"""

import re
from pathlib import Path

def update_paths_for_cloud(script_path: str, cloud_datasets_path: str = "/home/ubuntu/FYP_Final/nba_data/datasets"):
    """Update Windows paths to Linux paths in the script"""
    
    with open(script_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Windows path pattern
    windows_path = r'C:\\Users\\Manos\\FYP_Final\\nba_data\\datasets'
    
    # Replace with cloud path
    content = re.sub(
        windows_path.replace('\\', r'\\'),
        cloud_datasets_path,
        content
    )
    
    # Also handle raw string format
    content = re.sub(
        r'r"C:\\Users\\Manos\\FYP_Final\\nba_data\\datasets"',
        f'r"{cloud_datasets_path}"',
        content
    )
    
    # Write back
    output_path = script_path.replace('.py', '_cloud.py')
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(content)
    
    print(f"[OK] Created cloud-ready script: {output_path}")
    print(f"[INFO] Updated datasets path to: {cloud_datasets_path}")
    return output_path

if __name__ == "__main__":
    script = "create_comprehensive_training_data_parallel.py"
    if Path(script).exists():
        update_paths_for_cloud(script)
    else:
        print(f"[ERROR] Script not found: {script}")

