"""
ESPN Injury Scraper
-------------------
Scrapes injury reports from ESPN.com for NBA players using the ESPN API.

Fast and reliable - no Selenium needed!
"""

import requests
from typing import List, Dict, Optional
from datetime import date, datetime
from pathlib import Path
import json
import traceback


class ESPNInjuryScraper:
    """
    Scrape injury data from ESPN.com using the ESPN API (fast, no Selenium needed).
    """
    
    BASE_URL = "https://www.espn.com"
    INJURY_URL = f"{BASE_URL}/nba/injuries"
    
    def __init__(self, cache_dir: str = "data/espn_cache", headless: bool = True):
        """
        Initialize ESPN scraper.
        
        Args:
            cache_dir: Directory to cache API responses
            headless: Ignored (kept for compatibility, but no Selenium is used)
        """
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        })
    
    def close(self):
        """Close session (no-op, kept for compatibility)"""
        pass
    
    def get_injury_report(self, game_date: Optional[date] = None) -> List[Dict]:
        """
        Get injury report from ESPN using API (fast, no Selenium).
        
        Note: ESPN API returns current injuries. For historical data, 
        we use the current injury report (injuries are usually reported 
        before games, so this works for most cases).
        
        Args:
            game_date: Date to get injury report for (default: today)
                      Note: ESPN API returns current injuries only
            
        Returns:
            List of injury dicts with:
            - player_name: Player name
            - team: Team abbreviation
            - position: Player position
            - injury_status: probable/questionable/doubtful/out
            - injury_description: Description of injury
            - game_date: Date of the game
        """
        if game_date is None:
            game_date = date.today()
        
        # Check cache first (use today's cache for all dates since ESPN only has current)
        today_cache = self.cache_dir / f"injuries_{date.today().isoformat()}.json"
        if today_cache.exists():
            try:
                cached = json.load(open(today_cache, 'r'))
                # Update game_date for all cached injuries
                for injury in cached:
                    injury['game_date'] = game_date.isoformat()
                return cached
            except:
                pass
        
        injuries = []
        
        try:
            # Use ESPN API endpoint (fast, no Selenium needed)
            # This is the official ESPN API endpoint for injuries
            api_url = "https://site.web.api.espn.com/apis/site/v2/sports/basketball/nba/injuries"
            
            response = self.session.get(api_url, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                injuries = self._parse_espn_api_response(data, game_date)
                
                # Cache for today (can reuse for other dates)
                if injuries:
                    with open(today_cache, 'w') as f:
                        json.dump(injuries, f, indent=2)
                
                return injuries
            else:
                print(f"[ESPN] API returned status {response.status_code}")
                return []
                
        except Exception as e:
            print(f"[ESPN] Error fetching injuries: {e}")
            traceback.print_exc()
            return []
    
    def _parse_status(self, status_str: str) -> int:
        """Parse injury status string to int
        
        Status mapping:
        0 = Healthy/Probable
        1 = Questionable/GTD (Game Time Decision)
        2 = Doubtful
        3 = Out
        4 = Out For Season
        """
        if not status_str:
            return 0
        
        status_lower = status_str.lower().strip()
        
        # Handle "Out For Season" first
        if 'out for season' in status_lower or 'season' in status_lower:
            return 4
        
        # Map common status strings
        if 'out' in status_lower:
            return 3
        elif 'doubtful' in status_lower:
            return 2
        elif 'questionable' in status_lower or 'gtd' in status_lower or 'day-to-day' in status_lower:
            return 1
        elif 'probable' in status_lower or 'healthy' in status_lower:
            return 0
        
        return 0
    
    def _parse_espn_api_response(self, data: Dict, game_date: date) -> List[Dict]:
        """Parse ESPN API JSON response
        
        ESPN API structure:
        {
            "injuries": [
                {
                    "id": "1",
                    "displayName": "Atlanta Hawks",
                    "injuries": [
                        {
                            "id": "501710",
                            "status": "Out",
                            "date": "2025-11-01T23:31Z",
                            "athlete": {
                                "firstName": "Trae",
                                "lastName": "Young",
                                "displayName": "Trae Young",
                                ...
                            },
                            "shortComment": "...",
                            "longComment": "..."
                        }
                    ]
                }
            ]
        }
        """
        injuries = []
        
        if not isinstance(data, dict):
            return injuries
        
        # Get injuries array
        injuries_data = data.get('injuries', [])
        
        for team_data in injuries_data:
            team_name = team_data.get('displayName', '')
            team_injuries = team_data.get('injuries', [])
            
            # Get team abbreviation
            team_abbr_map = {
                'Atlanta Hawks': 'ATL', 'Boston Celtics': 'BOS', 'Brooklyn Nets': 'BKN',
                'Charlotte Hornets': 'CHA', 'Chicago Bulls': 'CHI', 'Cleveland Cavaliers': 'CLE',
                'Dallas Mavericks': 'DAL', 'Denver Nuggets': 'DEN', 'Detroit Pistons': 'DET',
                'Golden State Warriors': 'GSW', 'Houston Rockets': 'HOU', 'Indiana Pacers': 'IND',
                'LA Clippers': 'LAC', 'Los Angeles Lakers': 'LAL', 'Memphis Grizzlies': 'MEM',
                'Miami Heat': 'MIA', 'Milwaukee Bucks': 'MIL', 'Minnesota Timberwolves': 'MIN',
                'New Orleans Pelicans': 'NOP', 'New York Knicks': 'NYK', 'Oklahoma City Thunder': 'OKC',
                'Orlando Magic': 'ORL', 'Philadelphia 76ers': 'PHI', 'Phoenix Suns': 'PHX',
                'Portland Trail Blazers': 'POR', 'Sacramento Kings': 'SAC', 'San Antonio Spurs': 'SAS',
                'Toronto Raptors': 'TOR', 'Utah Jazz': 'UTA', 'Washington Wizards': 'WAS'
            }
            team_abbr = team_abbr_map.get(team_name, '')
            
            for injury_data in team_injuries:
                athlete = injury_data.get('athlete', {})
                player_name = athlete.get('displayName', '') or f"{athlete.get('firstName', '')} {athlete.get('lastName', '')}".strip()
                
                if not player_name:
                    continue
                
                # Use team abbreviation from outer loop
                team = team_abbr
                
                status = injury_data.get('status', '')
                description = injury_data.get('shortComment', '') or injury_data.get('longComment', '')
                
                # Get position from athlete data if available
                position = athlete.get('position', {}).get('abbreviation', '') if isinstance(athlete.get('position'), dict) else ''
                
                injuries.append({
                    'player_name': player_name,
                    'team': team,
                    'position': position,
                    'injury_status': self._parse_status(status),
                    'injury_description': description,
                    'game_date': game_date.isoformat(),
                    'espn_id': injury_data.get('id', '')
                })
        
        return injuries


def main():
    """Test ESPN scraper"""
    scraper = ESPNInjuryScraper()
    injuries = scraper.get_injury_report()
    
    print(f"\nFound {len(injuries)} injuries:")
    for i, injury in enumerate(injuries[:10], 1):
        print(f"  {i}. {injury['player_name']} ({injury['team']}) - {injury['injury_status']}")


if __name__ == "__main__":
    main()

