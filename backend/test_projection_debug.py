"""
Debug script for player projection endpoint
"""
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from services.nba_data import NBADataService

def test_player_search():
    """Test if we can find a player"""
    print("Testing player search...")
    service = NBADataService()
    
    # Test finding LeBron James
    player = service.find_player("LeBron James")
    if player:
        print(f"[OK] Found player: {player['full_name']} (ID: {player['id']})")
        return player
    else:
        print("[ERROR] Player not found")
        return None

def test_player_info(player_id):
    """Test getting player info"""
    print(f"\nTesting player info for ID {player_id}...")
    service = NBADataService()
    
    try:
        info = service.get_player_info(player_id)
        if info:
            print(f"[OK] Player info: {info.get('name', 'N/A')}")
            print(f"  Team: {info.get('team', 'N/A')}")
            print(f"  Position: {info.get('position', 'N/A')}")
            return info
        else:
            print("[ERROR] Could not get player info")
            return None
    except Exception as e:
        print(f"[ERROR] Exception: {e}")
        import traceback
        traceback.print_exc()
        return None

def test_game_log(player_id):
    """Test getting game log"""
    print(f"\nTesting game log for player ID {player_id}...")
    service = NBADataService()
    
    try:
        games = service.get_player_game_log(player_id, last_n_games=5)
        if games:
            print(f"[OK] Found {len(games)} recent games")
            print(f"  Latest game: {games[0].get('date', 'N/A')} - {games[0].get('points', 0)} points")
            return games
        else:
            print("[ERROR] No games found")
            return None
    except Exception as e:
        print(f"[ERROR] Exception: {e}")
        import traceback
        traceback.print_exc()
        return None

if __name__ == "__main__":
    print("=" * 50)
    print("Player Projection Debug Script")
    print("=" * 50)
    
    # Test 1: Find player
    player = test_player_search()
    if not player:
        print("\n[FAIL] Cannot proceed without player")
        sys.exit(1)
    
    # Test 2: Get player info
    info = test_player_info(player['id'])
    
    # Test 3: Get game log
    games = test_game_log(player['id'])
    
    print("\n" + "=" * 50)
    if player and info and games:
        print("[OK] All basic tests passed!")
        print("The issue might be in the projection calculation.")
    else:
        print("[WARNING] Some tests failed. Check errors above.")
    print("=" * 50)

