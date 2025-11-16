"""
Check which teams the injured players belong to
"""
import pandas as pd
from pathlib import Path
import json

def main():
    datasets_dir = Path(r"C:\Users\Manos\FYP_Final\nba_data\datasets")
    injury_db_path = Path("data/injury_database.json")
    
    # Load injury database
    with open(injury_db_path, 'r') as f:
        injuries = json.load(f)
    
    # Test game
    test_game_id = 22400064
    test_team = "ATL"
    
    print(f"Game ID: {test_game_id}")
    print(f"Team: {test_team}\n")
    
    # Get injured players for this game
    injured_players = []
    for key, injury in injuries.items():
        if injury['game_id'] == test_game_id:
            injured_players.append(injury['player_id'])
    
    print(f"Injured player IDs: {injured_players}\n")
    
    # Check which team each injured player belongs to in this game
    matchup_file = datasets_dir / "matchups_2024.csv"
    if matchup_file.exists():
        df = pd.read_csv(matchup_file, low_memory=False)
        game_df = df[df['game_id'] == test_game_id]
        
        print("Teams for injured players:")
        for player_id in injured_players:
            player_df = game_df[game_df['person_id'] == player_id]
            if not player_df.empty:
                team = player_df.iloc[0]['team_tricode']
                print(f"  Player {player_id}: Team {team} ({'MATCH' if team == test_team else 'DIFFERENT'})")
            else:
                print(f"  Player {player_id}: NOT FOUND in game")
        
        # Get all ATL players in this game
        atl_players = game_df[game_df['team_tricode'] == test_team]['person_id'].unique()
        print(f"\nAll ATL players in game: {sorted(atl_players)}")
        print(f"ATL players count: {len(atl_players)}")

if __name__ == "__main__":
    main()

