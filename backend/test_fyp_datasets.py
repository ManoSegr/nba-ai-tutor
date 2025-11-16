"""
Quick test of FYP dataset loader
"""
import sys
from pathlib import Path

print("Testing FYP Dataset Loader...")
print("=" * 60)

try:
    from services.dataset_loader import FYPDatasetLoader
    
    loader = FYPDatasetLoader(r"C:\Users\Manos\FYP_Final\nba_data\datasets")
    
    # Get available seasons
    seasons = loader.get_all_seasons()
    print(f"\n[OK] Available seasons: {seasons[:5]}... (showing first 5)")
    
    # Get player IDs from 2024
    player_ids = loader.get_player_ids_from_matchups("2024")
    print(f"[OK] Found {len(player_ids)} players in 2024 season")
    
    if player_ids:
        # Test loading one player
        test_player_id = player_ids[0]
        print(f"\n[TEST] Loading game log for player ID: {test_player_id}")
        
        games = loader.get_player_game_log_from_matchups(
            player_id=test_player_id,
            season="2024",
            include_playoffs=False
        )
        
        print(f"[OK] Loaded {len(games)} games")
        
        if games:
            print(f"\n[OK] First game sample:")
            first_game = games[0]
            print(f"   Game ID: {first_game.get('game_id')}")
            print(f"   Points: {first_game.get('points')}")
            print(f"   Assists: {first_game.get('assists')}")
            print(f"   Team: {first_game.get('team')}")
            print(f"   Opponent: {first_game.get('opponent')}")
            
            print(f"\n[OK] Dataset loader works!")
        else:
            print(f"[WARNING] No games found for player {test_player_id}")
    else:
        print("[ERROR] No players found in dataset")
    
except Exception as e:
    print(f"[ERROR] {e}")
    import traceback
    traceback.print_exc()

