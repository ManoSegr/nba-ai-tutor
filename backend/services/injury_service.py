"""
Injury Service
Handles player injury information and status

Note: Rotowire does not have an official public API. This service supports:
1. Manual injury data entry
2. Sample injury data for demo
3. Future integration with other injury data sources (ESPN, etc.)
"""

from typing import List, Dict, Optional
from datetime import datetime, timedelta
import requests
import time
import os
import json
from pathlib import Path

class InjuryService:
    """Service for fetching and managing player injuries"""
    
    def __init__(self, api_key: str | None = None, cookies_file: str | None = None):
        self._cached_injuries = {}
        self._cache_time = None
        self._cache_duration = 3600  # 1 hour cache
        self.rotowire_api_key = api_key or os.getenv("ROTOWIRE_API_KEY")
        self.rotowire_base_url = "https://api.rotowire.com/v1"
        
        # Load cookies for Rotowire scraping
        self.cookies_file = cookies_file or os.getenv("ROTOWIRE_COOKIES_FILE", "rotowire_cookies.json")
        self.rotowire_injury_url = "https://www.rotowire.com/basketball/tables/injury-report.php"
        
        # Load injuries from JSON file (if exists)
        self.injury_data_path = Path(__file__).parent / "injury_data.json"
        self._load_injuries_from_file()
        
        # Load Rotowire player ID mapping (we'll need to map Rotowire IDs to NBA IDs)
        self._rotowire_to_nba_map = {}  # Will be populated when needed
        
    def _fetch_from_rotowire(self, endpoint: str, params: Dict = None) -> Optional[Dict]:
        """Fetch data from Rotowire API"""
        if not self.rotowire_api_key:
            print("⚠️ Rotowire API key not configured")
            return None
        
        url = f"{self.rotowire_base_url}/{endpoint}"
        
        # Rotowire API typically uses API key as query parameter or header
        # Based on documentation, it may be in params or headers
        if params is None:
            params = {}
        
        # Add API key to params (Rotowire often uses this method)
        params['apiKey'] = self.rotowire_api_key
        
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json"
        }
        
        try:
            response = requests.get(url, headers=headers, params=params, timeout=10)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"Error fetching from Rotowire ({url}): {e}")
            if hasattr(e.response, 'text'):
                print(f"Response: {e.response.text}")
            return None
        
    def get_player_injury_status(self, player_id: int, player_name: str = None) -> Optional[Dict]:
        """Get injury status for a specific player"""
        # Try cache first
        if player_id in self._cached_injuries:
            cached = self._cached_injuries[player_id]
            if cached.get('fetched_at') and (datetime.now() - cached['fetched_at']).seconds < self._cache_duration:
                return cached.get('injury')
        
        # Try Rotowire API
        if self.rotowire_api_key:
            injury = self._fetch_player_injury_rotowire(player_id, player_name)
            if injury:
                # Cache it
                self._cached_injuries[player_id] = {
                    'injury': injury,
                    'fetched_at': datetime.now()
                }
                return injury
        
        # Fallback to sample data
        return self._get_sample_injury_for_player(player_id, player_name)
    
    def _fetch_player_injury_rotowire(self, player_id: int, player_name: str = None) -> Optional[Dict]:
        """Fetch injury from Rotowire API"""
        # Rotowire NBA injuries endpoint: /nba/injuries?format=json
        # Get all injuries and filter by player_id
        data = self._fetch_from_rotowire("nba/injuries", {"format": "json"})
        
        if data and isinstance(data, (list, dict)):
            # Rotowire returns either a list or dict with data array
            injuries_list = data if isinstance(data, list) else data.get('injuries', []) or data.get('data', [])
            
            for injury in injuries_list:
                # Match by player_id (may be in different fields)
                if (injury.get('player_id') == player_id or 
                    injury.get('id') == player_id or
                    str(injury.get('player_id')) == str(player_id)):
                    return self._parse_rotowire_injury(injury)
        
        return None
    
    def _parse_rotowire_injury(self, rotowire_data: Dict) -> Dict:
        """Parse Rotowire injury data into our format"""
        # Map Rotowire status to our format
        # Rotowire may use different field names
        status_map = {
            'out': 'out',
            'doubtful': 'doubtful',
            'questionable': 'questionable',
            'probable': 'probable',
            'day-to-day': 'questionable',
            'dtd': 'questionable',
            'injured': 'questionable',
            'injury': 'questionable'
        }
        
        # Try multiple possible status fields
        raw_status = (
            rotowire_data.get('status', '') or 
            rotowire_data.get('injury_status', '') or
            rotowire_data.get('condition', '') or
            rotowire_data.get('status_text', '')
        ).lower()
        
        status = status_map.get(raw_status, 'questionable')
        
        # Try multiple possible injury/description fields
        injury_text = (
            rotowire_data.get('injury', '') or
            rotowire_data.get('body_part', '') or
            rotowire_data.get('injury_type', '') or
            rotowire_data.get('condition_text', '') or
            'Unknown injury'
        )
        
        description = (
            rotowire_data.get('notes', '') or
            rotowire_data.get('description', '') or
            rotowire_data.get('news', '') or
            rotowire_data.get('update', '') or
            ''
        )
        
        return {
            'status': status,
            'injury': injury_text,
            'description': description,
            'severity': self._determine_severity(status),
            'expected_return': (
                rotowire_data.get('expected_return', '') or
                rotowire_data.get('return_date', '') or
                rotowire_data.get('estimated_return', '')
            )
        }
    
    def _determine_severity(self, status: str) -> str:
        """Determine severity based on status"""
        if status == 'out':
            return 'severe'
        elif status == 'doubtful':
            return 'major'
        elif status == 'questionable':
            return 'minor'
        else:
            return 'minor'
    
    def _load_injuries_from_file(self):
        """Load injuries from JSON file if it exists"""
        try:
            if self.injury_data_path.exists():
                with open(self.injury_data_path, 'r') as f:
                    data = json.load(f)
                    injuries = data.get('injuries', {})
                    # Convert to cache format
                    for player_id, injury in injuries.items():
                        # Keep player_id as string or int (handle both)
                        try:
                            key = int(player_id) if str(player_id).isdigit() else player_id
                        except (ValueError, AttributeError):
                            key = player_id
                        self._cached_injuries[key] = {
                            'injury': injury,
                            'fetched_at': datetime.now()
                        }
        except Exception as e:
            print(f"Error loading injuries from file: {e}")
    
    def _get_sample_injury_for_player(self, player_id: int, player_name: str = None) -> Optional[Dict]:
        """Get injury for a player from file or sample data"""
        # First check file-based data
        if player_id in self._cached_injuries:
            cached = self._cached_injuries[player_id]
            if cached.get('injury'):
                return cached['injury']
        
        # Fallback to hardcoded samples
        sample_injuries = self._get_sample_injuries()
        return sample_injuries.get(str(player_id))
    
    def get_todays_injuries(self, game_date: datetime = None) -> Dict[str, Dict]:
        """
        Get all injuries for today's games
        Returns dict mapping player_id -> injury_info
        
        Sources (in order):
        1. JSON file (injury_data.json) - manual updates
        2. Rotowire API (if configured, though official API doesn't exist)
        3. Sample data (fallback)
        """
        if game_date is None:
            game_date = datetime.now()
        
        injuries = {}
        
        # First, try Rotowire web scraping (most up-to-date)
        print(f"🔍 Attempting to fetch injuries from Rotowire for {game_date.strftime('%Y-%m-%d')}...")
        rotowire_injuries = self._fetch_todays_injuries_rotowire(game_date)
        if rotowire_injuries:
            injuries.update(rotowire_injuries)
            print(f"✅ Loaded {len(rotowire_injuries)} injuries from Rotowire")
        else:
            print("⚠️ No injuries fetched from Rotowire, using fallback data")
        
        # Then, load from file-based data (manual overrides)
        if self._cached_injuries:
            for player_id, cached_data in self._cached_injuries.items():
                if cached_data.get('injury'):
                    # File data can override Rotowire (for manual updates)
                    injuries[str(player_id)] = cached_data['injury']
        
        # Fallback to sample data if no other data
        if not injuries:
            sample_injuries = self._get_sample_injuries()
            injuries.update(sample_injuries)
        
        # Update cache (keep IDs as-is, don't force int conversion for unmapped "rw_*" IDs)
        for k, v in injuries.items():
            # Try to convert to int if possible, otherwise keep as string
            try:
                key = int(k) if str(k).isdigit() else k
            except (ValueError, AttributeError):
                key = k
            self._cached_injuries[key] = {'injury': v, 'fetched_at': datetime.now()}
        
        return injuries
    
    def _load_cookies(self) -> Dict[str, str]:
        """Load cookies from JSON file for Rotowire authentication"""
        cookies_dict = {}
        try:
            # Try multiple paths: relative to service, relative to backend, absolute
            possible_paths = [
                Path(self.cookies_file),
                Path(__file__).parent.parent / self.cookies_file,  # backend/rotowire_cookies.json
                Path(__file__).parent.parent.parent / self.cookies_file,  # root/rotowire_cookies.json
            ]
            
            cookies_path = None
            for path in possible_paths:
                if path.exists():
                    cookies_path = path
                    break
            
            if cookies_path:
                print(f"📁 Loading cookies from: {cookies_path}")
                with open(cookies_path, 'r') as f:
                    cookies_list = json.load(f)
                    for cookie in cookies_list:
                        cookies_dict[cookie['name']] = cookie['value']
                    print(f"✅ Loaded {len(cookies_dict)} cookies")
            else:
                print(f"⚠️ Cookies file not found. Tried: {possible_paths}")
        except Exception as e:
            print(f"❌ Error loading cookies: {e}")
        return cookies_dict
    
    def _fetch_injuries_from_rotowire_web(self) -> List[Dict]:
        """Fetch injuries from Rotowire web endpoint (scraping)"""
        try:
            cookies = self._load_cookies()
            
            if not cookies:
                print("⚠️ No cookies loaded, skipping Rotowire fetch")
                return []
            
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                'Accept': 'application/json, text/plain, */*',
                'Referer': 'https://www.rotowire.com/basketball/tables/injury-report.php',
                'Origin': 'https://www.rotowire.com'
            }
            
            params = {
                'team': 'ALL',
                'pos': 'ALL'
            }
            
            print(f"🌐 Fetching injuries from Rotowire: {self.rotowire_injury_url}")
            response = requests.get(
                self.rotowire_injury_url,
                params=params,
                headers=headers,
                cookies=cookies,
                timeout=15
            )
            
            if response.status_code == 200:
                data = response.json()
                if isinstance(data, list):
                    print(f"✅ Successfully fetched {len(data)} injuries from Rotowire")
                    return data
                else:
                    print(f"⚠️ Unexpected response format: {type(data)}")
                    return []
            else:
                print(f"❌ Rotowire web request failed: {response.status_code} - {response.text[:200]}")
                return []
                
        except Exception as e:
            print(f"❌ Error fetching from Rotowire web: {e}")
            import traceback
            traceback.print_exc()
            return []
    
    def _map_rotowire_to_nba_id(self, rotowire_id: str, player_name: str) -> Optional[int]:
        """Map Rotowire player ID to NBA player ID using player name"""
        # Import here to avoid circular dependency
        try:
            from services.nba_data import NBADataService
            nba_service = NBADataService()
            
            # Find player by name
            player = nba_service.find_player(player_name)
            if player:
                return player['id']
        except Exception as e:
            print(f"Error mapping player {player_name}: {e}")
        return None
    
    def _fetch_todays_injuries_rotowire(self, game_date: datetime) -> Dict[str, Dict]:
        """Fetch today's injuries from Rotowire web endpoint"""
        injuries_dict = {}
        
        # Try web scraping first (most reliable since no official API)
        rotowire_data = self._fetch_injuries_from_rotowire_web()
        
        if rotowire_data:
            print(f"✅ Fetched {len(rotowire_data)} injuries from Rotowire")
            
            for injury_data in rotowire_data:
                rotowire_id = injury_data.get('ID')
                player_name = injury_data.get('player', '')
                
                if not rotowire_id or not player_name:
                    continue
                
                # Map Rotowire ID to NBA ID
                nba_id = self._map_rotowire_to_nba_id(rotowire_id, player_name)
                
                if nba_id:
                    # Parse Rotowire format
                    parsed_injury = self._parse_rotowire_web_injury(injury_data)
                    injuries_dict[str(nba_id)] = parsed_injury
                else:
                    # Store by Rotowire ID if we can't map
                    parsed_injury = self._parse_rotowire_web_injury(injury_data)
                    injuries_dict[f"rw_{rotowire_id}"] = parsed_injury
        
        return injuries_dict
    
    def _parse_rotowire_web_injury(self, rotowire_data: Dict) -> Dict:
        """Parse Rotowire web JSON format into our format"""
        # Rotowire format: {"ID": "4122", "player": "Jarrett Allen", "injury": "Finger", "status": "Questionable", ...}
        status_map = {
            'out': 'out',
            'doubtful': 'doubtful',
            'questionable': 'questionable',
            'probable': 'probable',
            'out for season': 'out'
        }
        
        raw_status = rotowire_data.get('status', '').lower()
        status = status_map.get(raw_status, 'questionable')
        
        return {
            'status': status,
            'injury': rotowire_data.get('injury', 'Unknown injury'),
            'description': f"{rotowire_data.get('player', 'Player')} - {rotowire_data.get('injury', 'Injury')}. Status: {raw_status.title()}.",
            'severity': self._determine_severity(status),
            'expected_return': rotowire_data.get('rDate', '') if rotowire_data.get('rDate') and 'Subscribers Only' not in str(rotowire_data.get('rDate', '')) else None,
            'rotowire_id': rotowire_data.get('ID'),
            'team': rotowire_data.get('team', ''),
            'position': rotowire_data.get('position', '')
        }
    
    def _get_sample_injuries(self) -> Dict[str, Dict]:
        """Sample injuries for demonstration"""
        # These would come from real injury API in production
        return {
            # Lakers players
            '2544': {  # LeBron James - example ID
                'status': 'questionable',
                'injury': 'Left ankle soreness',
                'description': 'Day-to-day. Likely to play but may have limited minutes.',
                'severity': 'minor',
                'expected_return': None
            },
            # Add more sample injuries as needed
        }
    
    def check_injury_impact(self, player_id: int, injury: Optional[Dict]) -> float:
        """
        Calculate impact of injury on projection (0.0 = no impact, 1.0 = out)
        Returns adjustment factor for probability
        """
        if not injury:
            return 0.0
        
        status = injury.get('status', '').lower()
        severity = injury.get('severity', '').lower()
        
        # Impact based on status
        if status == 'out' or severity == 'severe':
            return 1.0  # Player is out
        elif status == 'doubtful':
            return 0.75  # Very unlikely to play
        elif status == 'questionable':
            return 0.4  # 50/50 chance
        elif status == 'probable':
            return 0.15  # Minor impact, likely to play
        else:
            return 0.0  # No significant impact
    
    def get_injury_badge(self, injury: Optional[Dict]) -> Dict:
        """Get UI-friendly injury badge info"""
        if not injury:
            return None
        
        status = injury.get('status', '').lower()
        
        badges = {
            'out': {
                'label': 'OUT',
                'color': 'red',
                'bg_color': 'bg-red-500/20',
                'text_color': 'text-red-400',
                'border_color': 'border-red-500/30'
            },
            'doubtful': {
                'label': 'DOUBTFUL',
                'color': 'orange',
                'bg_color': 'bg-orange-500/20',
                'text_color': 'text-orange-400',
                'border_color': 'border-orange-500/30'
            },
            'questionable': {
                'label': 'QUESTIONABLE',
                'color': 'yellow',
                'bg_color': 'bg-yellow-500/20',
                'text_color': 'text-yellow-400',
                'border_color': 'border-yellow-500/30'
            },
            'probable': {
                'label': 'PROBABLE',
                'color': 'blue',
                'bg_color': 'bg-blue-500/20',
                'text_color': 'text-blue-400',
                'border_color': 'border-blue-500/30'
            }
        }
        
        badge = badges.get(status, badges['questionable'])
        return {
            **badge,
            'injury': injury.get('injury', 'Unknown'),
            'description': injury.get('description', '')
        }

