"""Test script to see what features are missing"""
import json
from pathlib import Path

# Check if temp file exists
temp_file = Path("training_data_comprehensive_temp.json")
if temp_file.exists():
    with open(temp_file, 'r') as f:
        data = json.load(f)
    
    print(f"Total samples in temp file: {len(data)}")
    
    if len(data) > 0:
        # Check first sample
        sample = data[0]
        print(f"\nFirst sample keys: {len(sample)}")
        
        # Check for None values
        none_features = [k for k, v in sample.items() if v is None]
        print(f"\nFeatures with None values: {len(none_features)}")
        if none_features:
            print(f"  {none_features[:20]}")
else:
    print("Temp file not found")

