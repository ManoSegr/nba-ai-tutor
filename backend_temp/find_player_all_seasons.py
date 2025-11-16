"""Find a player who played in all seasons for better caching"""
import pandas as pd
from pathlib import Path
from collections import defaultdict

datasets_dir = Path(r"C:\Users\Manos\FYP_Final\nba_data\datasets")
seasons = ['2017', '2018', '2019', '2020', '2021', '2022', '2023', '2024']

print("Finding players who played in ALL seasons...")
print("=" * 70)

# Count players per season
player_seasons = defaultdict(set)

for season in seasons:
    file = datasets_dir / f"matchups_{season}.csv"
    if file.exists():
        print(f"Loading {season}...")
        try:
            df = pd.read_csv(file, nrows=500000, low_memory=False, usecols=['person_id'])
            unique_players = df['person_id'].unique()
            print(f"  Found {len(unique_players)} unique players")
            
            for player_id in unique_players:
                if pd.notna(player_id):
                    player_seasons[int(player_id)].add(season)
        except Exception as e:
            print(f"  Error: {e}")

# Find players in all seasons
all_season_players = []
for player_id, seasons_set in player_seasons.items():
    if len(seasons_set) == len(seasons):
        all_season_players.append(player_id)

print(f"\n{'=' * 70}")
print(f"Players who played in ALL {len(seasons)} seasons: {len(all_season_players)}")
print(f"{'=' * 70}")

if all_season_players:
    # Get first few
    print(f"\nFirst 10 players (use one of these as first player):")
    for i, player_id in enumerate(all_season_players[:10], 1):
        print(f"  {i}. Player ID: {player_id}")
    
    # Get player name for first one
    if all_season_players:
        first_player = all_season_players[0]
        print(f"\n{'=' * 70}")
        print(f"RECOMMENDED: Start with Player ID {first_player}")
        print(f"{'=' * 70}")
        
        # Try to get name
        for season in seasons:
            file = datasets_dir / f"matchups_{season}.csv"
            if file.exists():
                try:
                    df = pd.read_csv(file, nrows=10000, low_memory=False)
                    player_row = df[df['person_id'] == first_player]
                    if not player_row.empty:
                        name = player_row.iloc[0].get('name_i', player_row.iloc[0].get('first_name', '') + ' ' + player_row.iloc[0].get('family_name', ''))
                        print(f"Player name: {name}")
                        break
                except:
                    pass
else:
    print("\nNo players found in ALL seasons. Finding players in most seasons...")
    # Find players in most seasons
    sorted_players = sorted(player_seasons.items(), key=lambda x: len(x[1]), reverse=True)
    print(f"\nTop 10 players (by number of seasons):")
    for i, (player_id, seasons_set) in enumerate(sorted_players[:10], 1):
        print(f"  {i}. Player ID {player_id}: {len(seasons_set)} seasons ({', '.join(sorted(seasons_set))})")

