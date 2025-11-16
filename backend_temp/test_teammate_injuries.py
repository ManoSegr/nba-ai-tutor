"""
Test Teammate Injuries Functionality
"""
import json
from services.rotowire_scraper import RotowireInjuryDatabase

def main():
    print("=" * 70)
    print("TESTING TEAMMATE INJURIES")
    print("=" * 70)
    
    injury_db = RotowireInjuryDatabase()
    
    # Test with a known game and player
    # Using game 22400064 (from injury database) - Trae Young (1629027) was injured
    test_game_id = 22400064
    test_team = "ATL"  # Atlanta Hawks
    test_player_id = 1629027  # Trae Young
    
    print(f"\n[TEST] Game ID: {test_game_id}")
    print(f"[TEST] Team: {test_team}")
    print(f"[TEST] Player ID: {test_player_id}")
    
    # Get player injury status
    player_injury = injury_db.get_injury_status(test_game_id, test_player_id)
    print(f"\n[PLAYER] Injury status: {player_injury} (0=healthy, 1=questionable, 2=doubtful, 3=out)")
    
    # Check all injuries for this game
    print(f"\n[INJURIES] All injuries for game {test_game_id}:")
    game_injuries = []
    for key, injury in injury_db.injuries.items():
        if injury['game_id'] == test_game_id:
            game_injuries.append(injury)
            print(f"  Player {injury['player_id']}: Status {injury['injury_status']} - {injury.get('injury_description', '')[:50]}")
    
    print(f"\n[INFO] Total injuries in database for game {test_game_id}: {len(game_injuries)}")
    
    # Get teammate roster
    print(f"\n[ROSTER] Getting team roster...")
    teammate_ids = injury_db._get_team_roster_for_game(
        test_game_id,
        test_team,
        test_player_id,
        datasets_dir=r"C:\Users\Manos\FYP_Final\nba_data\datasets"
    )
    print(f"[ROSTER] Found {len(teammate_ids)} teammates")
    if teammate_ids:
        print(f"[ROSTER] First 10 teammate IDs: {teammate_ids[:10]}")
    
    # Get teammate injuries
    print(f"\n[TEAMMATES] Getting teammate injuries...")
    teammate_injuries = injury_db.get_teammate_injuries(
        test_game_id,
        test_team,
        test_player_id,
        datasets_dir=r"C:\Users\Manos\FYP_Final\nba_data\datasets"
    )
    
    print(f"[RESULT] Teammates injured count: {teammate_injuries['teammates_injured_count']}")
    print(f"[RESULT] Key teammate out: {teammate_injuries['key_teammate_out']}")
    
    # Check which injured players are teammates
    if teammate_ids and game_injuries:
        print(f"\n[MATCH] Checking which injured players are teammates...")
        injured_teammate_ids = []
        for injury in game_injuries:
            if injury['player_id'] in teammate_ids and injury['injury_status'] >= 2:
                injured_teammate_ids.append(injury['player_id'])
                print(f"  Teammate {injury['player_id']} is injured (status {injury['injury_status']})")
        
        print(f"[MATCH] Found {len(injured_teammate_ids)} injured teammates")
    
    print("=" * 70)

if __name__ == "__main__":
    main()

