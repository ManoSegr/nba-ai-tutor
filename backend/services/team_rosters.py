"""
NBA Team Rosters - Key Players by Team
This maps team names to their key players for generating projections
"""

# Map of team names to their top 3-4 key players
# These are the players we'll generate projections for when their team plays
TEAM_KEY_PLAYERS = {
    # Atlantic Division
    "Boston Celtics": ["Jayson Tatum", "Jaylen Brown", "Kristaps Porzingis"],
    "Brooklyn Nets": ["Mikal Bridges", "Cameron Thomas", "Nicolas Claxton"],
    "New York Knicks": ["Jalen Brunson", "Julius Randle", "RJ Barrett"],
    "Philadelphia 76ers": ["Joel Embiid", "Tyrese Maxey", "Tobias Harris"],
    "Toronto Raptors": ["Scottie Barnes", "Pascal Siakam", "Jakob Poeltl"],
    
    # Central Division
    "Chicago Bulls": ["Zach LaVine", "DeMar DeRozan", "Nikola Vucevic"],
    "Cleveland Cavaliers": ["Donovan Mitchell", "Darius Garland", "Jarrett Allen"],
    "Detroit Pistons": ["Cade Cunningham", "Jaden Ivey", "Bojan Bogdanovic"],
    "Indiana Pacers": ["Tyrese Haliburton", "Myles Turner", "Bennedict Mathurin"],
    "Milwaukee Bucks": ["Giannis Antetokounmpo", "Damian Lillard", "Khris Middleton"],
    
    # Southeast Division
    "Atlanta Hawks": ["Trae Young", "Dejounte Murray", "Clint Capela"],
    "Charlotte Hornets": ["LaMelo Ball", "Terry Rozier", "Miles Bridges"],
    "Miami Heat": ["Jimmy Butler", "Bam Adebayo", "Tyler Herro"],
    "Orlando Magic": ["Paolo Banchero", "Franz Wagner", "Wendell Carter Jr."],
    "Washington Wizards": ["Kyle Kuzma", "Jordan Poole", "Tyus Jones"],
    
    # Northwest Division
    "Denver Nuggets": ["Nikola Jokic", "Jamal Murray", "Michael Porter Jr."],
    "Minnesota Timberwolves": ["Anthony Edwards", "Karl-Anthony Towns", "Rudy Gobert"],
    "Oklahoma City Thunder": ["Shai Gilgeous-Alexander", "Chet Holmgren", "Josh Giddey"],
    "Portland Trail Blazers": ["Damian Lillard", "Anfernee Simons", "Jerami Grant"],
    "Utah Jazz": ["Lauri Markkanen", "Jordan Clarkson", "Collin Sexton"],
    
    # Pacific Division
    "Golden State Warriors": ["Stephen Curry", "Klay Thompson", "Andrew Wiggins"],
    "LA Clippers": ["Kawhi Leonard", "Paul George", "James Harden"],
    "Los Angeles Lakers": ["LeBron James", "Anthony Davis", "D'Angelo Russell"],
    "Phoenix Suns": ["Kevin Durant", "Devin Booker", "Bradley Beal"],
    "Sacramento Kings": ["De'Aaron Fox", "Domantas Sabonis", "Kevin Huerter"],
    
    # Southwest Division
    "Dallas Mavericks": ["Luka Doncic", "Kyrie Irving", "Dereck Lively II"],
    "Houston Rockets": ["Alperen Sengun", "Jalen Green", "Fred VanVleet"],
    "Memphis Grizzlies": ["Ja Morant", "Jaren Jackson Jr.", "Desmond Bane"],
    "New Orleans Pelicans": ["Zion Williamson", "Brandon Ingram", "CJ McCollum"],
    "San Antonio Spurs": ["Victor Wembanyama", "Devin Vassell", "Keldon Johnson"],
}

# Alternative team names (for matching purposes)
TEAM_NAME_ALIASES = {
    "LA Lakers": "Los Angeles Lakers",
    "LAL": "Los Angeles Lakers",
    "Lakers": "Los Angeles Lakers",
    
    "LA Clippers": "Los Angeles Clippers",
    "LAC": "Los Angeles Clippers",
    "Clippers": "Los Angeles Clippers",
    
    "Golden State": "Golden State Warriors",
    "GSW": "Golden State Warriors",
    "Warriors": "Golden State Warriors",
    
    "Phoenix": "Phoenix Suns",
    "PHX": "Phoenix Suns",
    "Suns": "Phoenix Suns",
    
    "Denver": "Denver Nuggets",
    "DEN": "Denver Nuggets",
    "Nuggets": "Denver Nuggets",
    
    "Boston": "Boston Celtics",
    "BOS": "Boston Celtics",
    "Celtics": "Boston Celtics",
    
    "Milwaukee": "Milwaukee Bucks",
    "MIL": "Milwaukee Bucks",
    "Bucks": "Milwaukee Bucks",
    
    "Philadelphia": "Philadelphia 76ers",
    "PHI": "Philadelphia 76ers",
    "76ers": "Philadelphia 76ers",
    "Sixers": "Philadelphia 76ers",
}


def get_key_players_for_team(team_name: str) -> list:
    """
    Get the key players for a given team
    
    Args:
        team_name: The team name (can be full name or alias)
        
    Returns:
        List of player names (empty list if team not found)
    """
    # Try exact match first
    if team_name in TEAM_KEY_PLAYERS:
        return TEAM_KEY_PLAYERS[team_name]
    
    # Try alias
    if team_name in TEAM_NAME_ALIASES:
        canonical_name = TEAM_NAME_ALIASES[team_name]
        return TEAM_KEY_PLAYERS.get(canonical_name, [])
    
    # Try partial match
    team_name_lower = team_name.lower()
    for full_name, players in TEAM_KEY_PLAYERS.items():
        if team_name_lower in full_name.lower():
            return players
    
    return []


def get_all_key_players() -> list:
    """
    Get all key players across all teams
    
    Returns:
        List of all player names
    """
    all_players = []
    for players in TEAM_KEY_PLAYERS.values():
        all_players.extend(players)
    return all_players

