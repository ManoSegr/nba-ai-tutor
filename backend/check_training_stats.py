"""
Check Training Data Statistics
-------------------------------
Shows statistics about collected training data and model training status.
"""

import json
from pathlib import Path
import os

def format_number(num):
    """Format number with commas"""
    return f"{num:,}"

def analyze_dataset(file_path):
    """Analyze a training dataset file"""
    if not file_path.exists():
        return None
    
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        if not data:
            return {
                'file': file_path.name,
                'samples': 0,
                'status': 'Empty'
            }
        
        # Get sample info
        sample = data[0]
        features = list(sample.keys())
        
        # Count unique players (if player_id exists)
        # Calculate stats
        actual_points = [d.get('actual_points', 0) for d in data if 'actual_points' in d]
        avg_points = sum(actual_points) / len(actual_points) if actual_points else 0
        
        # File size
        file_size_mb = file_path.stat().st_size / (1024 * 1024)
        
        return {
            'file': file_path.name,
            'samples': len(data),
            'features': len(features),
            'feature_names': features,
            'avg_actual_points': round(avg_points, 2),
            'file_size_mb': round(file_size_mb, 2),
            'status': 'Complete'
        }
    except Exception as e:
        return {
            'file': file_path.name,
            'error': str(e),
            'status': 'Error'
        }

def check_model_files():
    """Check for trained model files"""
    model_dir = Path("backend/data/ml_models")
    if not model_dir.exists():
        return []
    
    models = []
    for file in model_dir.glob("*.pkl"):
        file_size_mb = file.stat().st_size / (1024 * 1024)
        models.append({
            'name': file.name,
            'size_mb': round(file_size_mb, 2),
            'modified': file.stat().st_mtime
        })
    
    return models

def main():
    print("=" * 70)
    print("TRAINING DATA STATISTICS")
    print("=" * 70)
    print()
    
    # Check training data files
    training_dir = Path("backend/data/ml_training")
    if not training_dir.exists():
        print("[ERROR] Training data directory not found!")
        return
    
    print("[TRAINING DATASETS]")
    print("-" * 70)
    
    datasets = [
        training_dir / "training_data_points_simple.json",
        training_dir / "training_data_points_enhanced.json",
        training_dir / "training_data_points_fyp_datasets.json",
        training_dir / "training_data_points_fyp_datasets_temp.json"
    ]
    
    total_samples = 0
    for dataset_path in datasets:
        stats = analyze_dataset(dataset_path)
        if stats:
            print(f"\n  File: {stats['file']}")
            if stats.get('error'):
                print(f"    Status: ERROR - {stats['error']}")
            elif stats['samples'] == 0:
                print(f"    Status: {stats['status']}")
            else:
                print(f"    Status: {stats['status']}")
                print(f"    Samples: {format_number(stats['samples'])}")
                print(f"    Features: {stats['features']}")
                print(f"    Avg Points: {stats['avg_actual_points']}")
                print(f"    File Size: {stats['file_size_mb']} MB")
                total_samples += stats['samples']
    
    print(f"\n  TOTAL SAMPLES: {format_number(total_samples)}")
    
    # Check progress files
    print("\n" + "=" * 70)
    print("[COLLECTION PROGRESS]")
    print("-" * 70)
    
    progress_file = training_dir / "fyp_collection_progress.json"
    if progress_file.exists():
        try:
            with open(progress_file, 'r') as f:
                progress = json.load(f)
            
            processed = len(progress.get('processed_players', []))
            total_players = progress.get('total_players', 0)
            samples_collected = progress.get('samples_collected', 0)
            progress_pct = progress.get('progress_pct', 0)
            last_update = progress.get('last_update', 'Unknown')
            
            print(f"\n  Progress File: fyp_collection_progress.json")
            print(f"    Processed Players: {processed}/{total_players}")
            print(f"    Progress: {progress_pct}%")
            print(f"    Samples Collected: {format_number(samples_collected)}")
            print(f"    Last Update: {last_update}")
            
            if progress_pct < 100:
                remaining = total_players - processed
                print(f"    Remaining Players: {remaining}")
        except Exception as e:
            print(f"  [ERROR] Could not read progress file: {e}")
    else:
        print("\n  No progress file found - collection not started or completed")
    
    # Check temp file
    temp_file = training_dir / "training_data_points_fyp_datasets_temp.json"
    if temp_file.exists():
        stats = analyze_dataset(temp_file)
        if stats and stats['samples'] > 0:
            print(f"\n  Temp File: {stats['file']}")
            print(f"    Samples: {format_number(stats['samples'])}")
            print(f"    File Size: {stats['file_size_mb']} MB")
            print(f"    [NOTE] This is partial data - will be merged when complete")
    
    # Check model files
    print("\n" + "=" * 70)
    print("[TRAINED MODELS]")
    print("-" * 70)
    
    models = check_model_files()
    if models:
        for model in models:
            print(f"\n  Model: {model['name']}")
            print(f"    Size: {model['size_mb']} MB")
    else:
        print("\n  No trained models found")
        print("  [INFO] Train a model with: python backend/train_ml_model.py")
    
    # Summary
    print("\n" + "=" * 70)
    print("[SUMMARY]")
    print("-" * 70)
    
    if total_samples > 0:
        print(f"\n  Total Training Samples Available: {format_number(total_samples)}")
        
        # Estimate training time
        if total_samples < 1000:
            print(f"  Status: SMALL dataset - may need more data for good results")
        elif total_samples < 10000:
            print(f"  Status: MEDIUM dataset - good for initial training")
        elif total_samples < 50000:
            print(f"  Status: LARGE dataset - excellent for training")
        else:
            print(f"  Status: VERY LARGE dataset - optimal for training")
        
        if not models:
            print(f"\n  [ACTION] Ready to train model with {format_number(total_samples)} samples!")
    else:
        print(f"\n  [WARNING] No training data found!")
        print(f"  [ACTION] Run data collection script first")
    
    print("\n" + "=" * 70)

if __name__ == "__main__":
    main()

