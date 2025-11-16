"""
Rotowire Scraper Service
-------------------------
Scrapes injury reports, lineup information, and player status from Rotowire.
Requires subscription/login credentials.

Features:
- Historical injury reports
- Real-time injury status
- Lineup information
- Player game status (probable/questionable/doubtful/out)
- Game notes and updates
"""

from typing import Dict, List, Optional
from datetime import datetime, date, timedelta
import requests
from bs4 import BeautifulSoup
import time
import json
from pathlib import Path
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException, NoSuchElementException
import os


class RotowireScraper:
    """
    Scraper for Rotowire injury reports and player status.
    
    Requires:
    - Rotowire subscription credentials
    - Chrome/Chromium browser (for Selenium)
    """
    
    BASE_URL = "https://www.rotowire.com"
    INJURY_URL = f"{BASE_URL}/basketball/injury-report.php"
    INJURY_API_URL = f"{BASE_URL}/basketball/tables/injury-report.php"  # API endpoint
    LINEUP_URL = f"{BASE_URL}/basketball/daily-lineups.php"
    
    def __init__(
        self,
        username: Optional[str] = None,
        password: Optional[str] = None,
        cookies_file: Optional[str] = None,
        headless: bool = True,
        cache_dir: str = "data/rotowire_cache"
    ):
        """
        Initialize Rotowire scraper.
        
        Args:
            username: Rotowire username (or from env ROTOWIRE_USERNAME)
            password: Rotowire password (or from env ROTOWIRE_PASSWORD)
            cookies_file: Path to cookies JSON file (alternative to login)
            headless: Run browser in headless mode
            cache_dir: Directory to cache scraped data
        """
        self.username = username or os.getenv('ROTOWIRE_USERNAME')
        self.password = password or os.getenv('ROTOWIRE_PASSWORD')
        self.cookies_file = cookies_file or r"C:\Users\Manos\nba-ai-tutor\rotowire_cookies.json"
        self.headless = headless
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        
        self.driver = None
        self.session = requests.Session()
        
        # Player name to ID mapping (will be populated)
        self.player_name_map = {}
        
    def _init_driver(self):
        """Initialize Selenium WebDriver"""
        if self.driver:
            return
        
        chrome_options = Options()
        if self.headless:
            chrome_options.add_argument('--headless')
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--disable-blink-features=AutomationControlled')
        chrome_options.add_argument('user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')
        
        try:
            self.driver = webdriver.Chrome(options=chrome_options)
        except Exception as e:
            print(f"[ROTOWIRE] Error initializing Chrome driver: {e}")
            print("[ROTOWIRE] Make sure ChromeDriver is installed and in PATH")
            raise
    
    def _load_cookies(self) -> bool:
        """Load cookies from file"""
        if not self.cookies_file or not Path(self.cookies_file).exists():
            return False
        
        try:
            with open(self.cookies_file, 'r') as f:
                cookies = json.load(f)
            
            self._init_driver()
            
            # Navigate to base URL first
            self.driver.get(self.BASE_URL)
            
            # Add cookies
            for cookie in cookies:
                try:
                    # Remove domain if present (Selenium handles it)
                    if 'domain' in cookie:
                        del cookie['domain']
                    self.driver.add_cookie(cookie)
                except Exception as e:
                    print(f"[ROTOWIRE] Warning: Could not add cookie: {e}")
                    continue
            
            # Refresh to apply cookies
            self.driver.refresh()
            time.sleep(2)
            
            # Check if we're logged in
            if "logout" in self.driver.page_source.lower() or "my account" in self.driver.page_source.lower():
                print("[ROTOWIRE] Cookies loaded successfully")
                return True
            else:
                print("[ROTOWIRE] Cookies loaded but may not be valid")
                return False
                
        except Exception as e:
            print(f"[ROTOWIRE] Error loading cookies: {e}")
            return False
    
    def _login(self) -> bool:
        """Login to Rotowire (or load cookies if available)"""
        # Try cookies first
        if self.cookies_file and Path(self.cookies_file).exists():
            if self._load_cookies():
                return True
            print("[ROTOWIRE] Cookies failed, trying login...")
        
        # Fall back to login
        if not self.username or not self.password:
            print("[ROTOWIRE] No credentials or cookies provided - will try to scrape without login")
            return False
        
        try:
            self._init_driver()
            
            # Navigate to login page
            login_url = f"{self.BASE_URL}/users/login.php"
            self.driver.get(login_url)
            
            # Wait for login form
            wait = WebDriverWait(self.driver, 10)
            username_field = wait.until(EC.presence_of_element_located((By.NAME, "username")))
            password_field = self.driver.find_element(By.NAME, "password")
            
            # Enter credentials
            username_field.send_keys(self.username)
            password_field.send_keys(self.password)
            
            # Submit form
            login_button = self.driver.find_element(By.CSS_SELECTOR, "input[type='submit']")
            login_button.click()
            
            # Wait for redirect (check if we're logged in)
            time.sleep(2)
            
            # Check if login was successful (look for logout link or user menu)
            if "logout" in self.driver.page_source.lower() or "my account" in self.driver.page_source.lower():
                print("[ROTOWIRE] Login successful")
                
                # Save cookies for future use
                self._save_cookies()
                
                return True
            else:
                print("[ROTOWIRE] Login failed - check credentials")
                return False
                
        except Exception as e:
            print(f"[ROTOWIRE] Error during login: {e}")
            return False
    
    def _save_cookies(self):
        """Save cookies to file for future use"""
        if not self.driver:
            return
        
        try:
            cookies = self.driver.get_cookies()
            cookies_file = Path(self.cookies_file)
            cookies_file.parent.mkdir(parents=True, exist_ok=True)
            
            with open(cookies_file, 'w') as f:
                json.dump(cookies, f, indent=2)
            
            print(f"[ROTOWIRE] Cookies saved to {cookies_file}")
        except Exception as e:
            print(f"[ROTOWIRE] Error saving cookies: {e}")
    
    def get_injury_report(self, game_date: Optional[date] = None) -> List[Dict]:
        """
        Get injury report for a specific date using the API endpoint.
        
        Args:
            game_date: Date to get injury report for (default: today)
            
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
        
        # Check cache first
        cache_file = self.cache_dir / f"injuries_{game_date.isoformat()}.json"
        if cache_file.exists():
            try:
                with open(cache_file, 'r') as f:
                    return json.load(f)
            except:
                pass
        
        injuries = []
        
        try:
            # First, ensure we're logged in (get cookies)
            self._init_driver()
            if not self._login():
                print("[ROTOWIRE] Not logged in - cannot fetch injuries")
                return []
            
            # Get cookies from browser
            cookies_dict = {}
            for cookie in self.driver.get_cookies():
                cookies_dict[cookie['name']] = cookie['value']
            
            # Use the API endpoint directly
            api_url = f"{self.INJURY_API_URL}?team=ALL&pos=ALL"
            
            # Add date parameter if needed (check if API supports it)
            # Some APIs use date parameter, others return current day
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                'Accept': 'application/json, text/plain, */*',
                'Referer': f'{self.INJURY_URL}?date={game_date.strftime("%Y-%m-%d")}',
                'Origin': self.BASE_URL
            }
            
            print(f"[ROTOWIRE] Fetching injuries from API: {api_url}")
            print(f"[ROTOWIRE] Using {len(cookies_dict)} cookies")
            
            response = self.session.get(api_url, cookies=cookies_dict, headers=headers, timeout=15)
            
            print(f"[ROTOWIRE] Response status: {response.status_code}")
            print(f"[ROTOWIRE] Response content-type: {response.headers.get('Content-Type', 'N/A')}")
            print(f"[ROTOWIRE] Response length: {len(response.text)} characters")
            
            # Debug: Show first 1000 chars of response
            if len(response.text) > 0:
                print(f"[ROTOWIRE] Response preview: {response.text[:1000]}")
            
            if response.status_code == 200:
                # Check if response is JSON or HTML
                content_type = response.headers.get('Content-Type', '').lower()
                
                if 'json' in content_type:
                    try:
                        # Try to parse as JSON first
                        data = response.json()
                        
                        # Handle different response formats
                        if isinstance(data, list):
                            # Direct list of injuries
                            for item in data:
                                injuries.append(self._parse_api_injury(item, game_date))
                        elif isinstance(data, dict):
                            # Might be wrapped in a dict
                            if 'data' in data:
                                for item in data['data']:
                                    injuries.append(self._parse_api_injury(item, game_date))
                            elif 'injuries' in data:
                                for item in data['injuries']:
                                    injuries.append(self._parse_api_injury(item, game_date))
                            else:
                                # Try to find any list in the dict
                                for key, value in data.items():
                                    if isinstance(value, list):
                                        for item in value:
                                            injuries.append(self._parse_api_injury(item, game_date))
                                        break
                        
                        print(f"[ROTOWIRE] Loaded {len(injuries)} injuries from API")
                        
                    except json.JSONDecodeError as e:
                        print(f"[ROTOWIRE] JSON decode error: {e}")
                        print(f"[ROTOWIRE] First 500 chars of response: {response.text[:500]}")
                        # Try HTML parsing as fallback
                        soup = BeautifulSoup(response.text, 'html.parser')
                        injuries = self._parse_html_injuries(soup, game_date)
                else:
                    # Not JSON, try HTML parsing
                    print(f"[ROTOWIRE] Response is HTML, parsing as table...")
                    soup = BeautifulSoup(response.text, 'html.parser')
                    injuries = self._parse_html_injuries(soup, game_date)
                    
                    # Debug: Save response for inspection
                    debug_file = self.cache_dir / f"api_response_{game_date.isoformat()}.html"
                    with open(debug_file, 'w', encoding='utf-8') as f:
                        f.write(response.text)
                    print(f"[ROTOWIRE] Saved API response to: {debug_file}")
            else:
                print(f"[ROTOWIRE] API request failed: {response.status_code}")
                print(f"[ROTOWIRE] Response: {response.text[:200]}")
                
        except Exception as e:
            print(f"[ROTOWIRE] Error getting injury report: {e}")
            import traceback
            traceback.print_exc()
            return []
        
        # Cache results
        if injuries:
            try:
                with open(cache_file, 'w') as f:
                    json.dump(injuries, f, indent=2)
            except:
                pass
        
        return injuries
    
    def get_historical_injuries(
        self,
        start_date: date,
        end_date: date,
        player_id: Optional[int] = None
    ) -> List[Dict]:
        """
        Get historical injury data for a date range.
        
        Args:
            start_date: Start date
            end_date: End date
            player_id: Optional player ID to filter
            
        Returns:
            List of injury dicts
        """
        all_injuries = []
        current_date = start_date
        
        while current_date <= end_date:
            injuries = self.get_injury_report(current_date)
            all_injuries.extend(injuries)
            current_date += timedelta(days=1)
            time.sleep(1)  # Rate limiting
        
        return all_injuries
    
    def get_player_injury_status(
        self,
        player_name: str,
        game_date: date
    ) -> Optional[Dict]:
        """
        Get injury status for a specific player on a specific date.
        
        Args:
            player_name: Player name
            game_date: Game date
            
        Returns:
            Injury dict or None if not found
        """
        injuries = self.get_injury_report(game_date)
        
        # Try to match player name (fuzzy matching might be needed)
        for injury in injuries:
            if player_name.lower() in injury['player_name'].lower() or \
               injury['player_name'].lower() in player_name.lower():
                return injury
        
        return None
    
    def _parse_api_injury(self, item: Dict, game_date: date) -> Dict:
        """Parse injury item from API response"""
        # Rotowire API format: {"ID":"3445","URL":"/basketball/player/...","firstname":"Steven","lastname":"Adams","player":"Steven Adams","team":"HOU","position":"C","injury":"Hip","status":"Questionable","rDate":"11/7/2025"}
        
        # Use the exact field names from Rotowire API
        player_name = item.get('player', '') or f"{item.get('firstname', '')} {item.get('lastname', '')}".strip()
        team = item.get('team', '')
        position = item.get('position', '')
        status = item.get('status', '')
        description = item.get('injury', '')
        return_date = item.get('rDate', '')
        
        # Build full description with return date if available
        if description and return_date:
            full_description = f"{description} (Return: {return_date})"
        else:
            full_description = description
        
        return {
            'player_name': player_name,
            'team': team,
            'position': position,
            'injury_status': self._parse_status(status),
            'injury_description': full_description,
            'game_date': game_date.isoformat(),
            'return_date': return_date,
            'rotowire_id': item.get('ID', '')
        }
    
    def _parse_html_injuries(self, soup: BeautifulSoup, game_date: date) -> List[Dict]:
        """Parse injuries from HTML table"""
        injuries = []
        
        # Find table
        table = soup.find('table')
        if not table:
            return injuries
        
        rows = table.find_all('tr')[1:]  # Skip header
        
        for row in rows:
            cells = row.find_all(['td', 'th'])
            if len(cells) >= 3:
                try:
                    player_name = cells[0].get_text(strip=True)
                    team = cells[1].get_text(strip=True) if len(cells) > 1 else ""
                    position = cells[2].get_text(strip=True) if len(cells) > 2 else ""
                    status = cells[3].get_text(strip=True).lower() if len(cells) > 3 else ""
                    description = cells[4].get_text(strip=True) if len(cells) > 4 else ""
                    
                    if player_name and player_name.lower() not in ['player', 'name', '']:
                        injuries.append({
                            'player_name': player_name,
                            'team': team,
                            'position': position,
                            'injury_status': self._parse_status(status),
                            'injury_description': description,
                            'game_date': game_date.isoformat()
                        })
                except:
                    continue
        
        return injuries
    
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
        
        # Handle "Out For Season" first (highest priority)
        if 'out for season' in status_lower or 'season' in status_lower:
            return 4
        status_map = {
            'probable': 1, 'questionable': 1, 'doubtful': 2,
            'out': 3, 'healthy': 0, 'gtd': 1, 'injured': 2
        }
        
        for key, value in status_map.items():
            if key in status_lower:
                return value
        return 0
    
    def close(self):
        """Close browser and cleanup"""
        if self.driver:
            self.driver.quit()
            self.driver = None


class RotowireInjuryDatabase:
    """
    Database for storing and querying historical injury data.
    """
    
    def __init__(self, db_path: str = "data/injury_database.json"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.injuries = self._load_database()
    
    def _load_database(self) -> Dict:
        """Load injury database from file"""
        if self.db_path.exists():
            try:
                with open(self.db_path, 'r') as f:
                    return json.load(f)
            except:
                return {}
        return {}
    
    def _save_database(self):
        """Save injury database to file"""
        with open(self.db_path, 'w') as f:
            json.dump(self.injuries, f, indent=2)
    
    def add_injury(self, game_id: int, player_id: int, injury_status: int, injury_description: str = ""):
        """Add injury record to database"""
        key = f"{game_id}_{player_id}"
        self.injuries[key] = {
            'game_id': game_id,
            'player_id': player_id,
            'injury_status': injury_status,
            'injury_description': injury_description
        }
        self._save_database()
    
    def get_injury_status(self, game_id: int, player_id: int) -> int:
        """
        Get injury status for a player in a game.
        
        Returns:
            0 = healthy, 1 = questionable, 2 = doubtful, 3 = out
        """
        key = f"{game_id}_{player_id}"
        injury = self.injuries.get(key)
        if injury:
            return injury['injury_status']
        return 0  # Default to healthy if not found
    
    def get_teammate_injuries(
        self,
        game_id: int,
        team_tricode: str,
        player_id: int,
        datasets_dir: Optional[str] = None
    ) -> Dict:
        """
        Get injury info for teammates.
        
        Args:
            game_id: Game ID
            team_tricode: Team tricode (e.g., 'LAL', 'BOS')
            player_id: Player ID (to exclude from teammates)
            datasets_dir: Optional path to datasets directory for getting team roster
        
        Returns:
            Dict with:
            - teammates_injured_count: Number of injured teammates
            - key_teammate_out: 1 if key teammate out, 0 otherwise
        """
        teammates_injured_count = 0
        key_teammate_out = 0
        
        # Get team roster for this game
        teammate_ids = self._get_team_roster_for_game(game_id, team_tricode, player_id, datasets_dir)
        
        if not teammate_ids:
            # If we can't get roster, return defaults
            return {
                'teammates_injured_count': 0,
                'key_teammate_out': 0
            }
        
        # Get key players for this team (to identify key teammates)
        try:
            from services.team_rosters import get_key_players_for_team
            from services.nba_data import NBADataService
            nba_service = NBADataService()
            
            # Get key player names and convert to IDs
            key_player_names = get_key_players_for_team(team_tricode)
            key_player_ids = set()
            for name in key_player_names:
                player = nba_service.find_player(name)
                if player:
                    key_player_ids.add(player.get('id'))
        except:
            key_player_ids = set()
        
        # Check injuries for each teammate
        for teammate_id in teammate_ids:
            injury_status = self.get_injury_status(game_id, teammate_id)
            
            # Count injured teammates (status 2=doubtful or 3=out)
            if injury_status >= 2:
                teammates_injured_count += 1
                
                # Check if it's a key teammate
                if teammate_id in key_player_ids:
                    key_teammate_out = 1
        
        return {
            'teammates_injured_count': teammates_injured_count,
            'key_teammate_out': key_teammate_out
        }
    
    def _get_team_roster_for_game(
        self,
        game_id: int,
        team_tricode: str,
        exclude_player_id: int,
        datasets_dir: Optional[str] = None
    ) -> List[int]:
        """
        Get list of player IDs on the same team for a specific game.
        
        Args:
            game_id: Game ID
            team_tricode: Team tricode
            exclude_player_id: Player ID to exclude (the player we're checking for)
            datasets_dir: Path to datasets directory
        
        Returns:
            List of teammate player IDs
        """
        if not datasets_dir:
            # Try default path
            datasets_dir = r"C:\Users\Manos\FYP_Final\nba_data\datasets"
        
        try:
            from pathlib import Path
            import pandas as pd
            
            datasets_path = Path(datasets_dir)
            
            # Try to find season from game_id (approximate - games are usually sequential)
            # Or try all seasons
            seasons = ['2024', '2023', '2022', '2021', '2020']
            
            for season in seasons:
                matchup_file = datasets_path / f"matchups_{season}.csv"
                if not matchup_file.exists():
                    matchup_file = datasets_path / f"matchups_po_{season}.csv"
                
                if not matchup_file.exists():
                    continue
                
                try:
                    df = pd.read_csv(matchup_file, low_memory=False)
                    
                    # Filter for this game and team
                    game_team_df = df[
                        (df['game_id'] == game_id) & 
                        (df['team_tricode'] == team_tricode)
                    ]
                    
                    if not game_team_df.empty:
                        # Get unique player IDs (person_id) for this team in this game
                        if 'person_id' in game_team_df.columns:
                            teammate_ids = game_team_df['person_id'].unique().tolist()
                            # Exclude the player we're checking for
                            teammate_ids = [pid for pid in teammate_ids if pid != exclude_player_id]
                            return [int(pid) for pid in teammate_ids if pd.notna(pid)]
                except Exception as e:
                    continue
            
            return []
        except Exception as e:
            return []

