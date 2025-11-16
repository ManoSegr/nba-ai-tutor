"""
Test script - process only 1 player to verify everything works
"""
import json
from pathlib import Path
from datetime import datetime, date
from typing import List, Dict, Optional
import numpy as np

print("=" * 70)
print("TEST: Processing 1 Player")
print("=" * 70)

try:
    from services.nba_data import NBADataService
    from services.dataset_loader import FYPDatasetLoader
    from services.elo_rating import EloRatingSystem
    from services.matchup_analyzer import MatchupAnalyzer
    from services.game_data_extractor import GameDataExtractor
    
    nba_service = NBADataService()
    fyp_loader = FYPDatasetLoader(r"C:\Users\Manos\FYP_Final\nba_data\datasets")
    elo_system = EloRatingSystem()
    matchup_analyzer = MatchupAnalyzer()
    game_extractor = GameDataExtractor(r"C:\Users\Manos\FYP_Final\nba_data\datasets")
    
    print("[OK] Services initialized")
    
    # Get first season
    seasons = fyp_loader.get_all_seasons()
    print(f"[OK] Found {len(seasons)} seasons: {seasons}")
    
    # Get first player
    if seasons:
        season = seasons[0]
        player_ids = fyp_loader.get_player_ids_from_matchups(season)
        if player_ids:
            test_player_id = player_ids[0]
            print(f"[TEST] Using player ID: {test_player_id}")
            
            # Get player info
            player_info = nba_service.get_player_info(test_player_id)
            if player_info:
                print(f"[OK] Player: {player_info.get('full_name', 'Unknown')}")
                
                # Get games
                games = fyp_loader.get_player_game_log_from_matchups(
                    player_id=test_player_id,
                    season=season,
                    include_playoffs=False
                )
                print(f"[OK] Found {len(games)} games")
                
                if games:
                    print(f"[OK] First game: {games[0].get('game_id')}")
                    print("[SUCCESS] Script should work!")
                else:
                    print("[WARNING] No games found for this player")
            else:
                print(f"[ERROR] Could not get player info for {test_player_id}")
        else:
            print("[ERROR] No players found")
    else:
        print("[ERROR] No seasons found")
        
except Exception as e:
    print(f"[ERROR] {e}")
    import traceback
    traceback.print_exc()

