"""
Multi-Source NBA Data Service
------------------------------
Uses multiple data sources to avoid rate limiting and improve data availability:
1. Basketball Reference (scraping)
2. Kaggle datasets (historical)
3. Pre-collected datasets
4. NBA API (fallback)

This allows us to collect training data much faster!
"""

from typing import List, Dict, Optional
from datetime import datetime, date, timedelta
from pathlib import Path
import json
import pandas as pd
import numpy as np
import requests
from bs4 import BeautifulSoup
import time


class BasketballReferenceSource:
    """Basketball Reference scraping for player stats"""
    
    def __init__(self):
        self.base_url = "https://www.basketball-reference.com"
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
    
    def get_player_game_log(self, player_id: str, season: str = "2024-25") -> List[Dict]:
        """
        Get player game log from Basketball Reference
        
        Args:
            player_id: Basketball Reference player ID (e.g., 'jamesle01')
            season: Season in format '2024-25'
        """
        try:
            # Convert season to year
            year = season.split('-')[0]
            
            url = f"{self.base_url}/players/{player_id[0]}/{player_id}/gamelog/{year}"
            
            response = requests.get(url, headers=self.headers, timeout=10)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Find the game log table
            table = soup.find('table', {'id': 'pgl_basic'})
            if not table:
                return []
            
            # Parse table rows
            games = []
            rows = table.find_all('tr')[1:]  # Skip header
            
            for row in rows:
                # Skip non-game rows (headers, separators)
                if 'thead' in str(row.get('class', [])) or not row.find('td'):
                    continue
                
                cells = row.find_all(['th', 'td'])
                if len(cells) < 10:
                    continue
                
                try:
                    game = {
                        'game_date': self._parse_date(cells[0].text.strip()),
                        'age': cells[1].text.strip(),
                        'team': cells[2].text.strip(),
                        'opponent': cells[4].text.strip().replace('@', '').replace('vs', '').strip(),
                        'result': cells[5].text.strip(),
                        'gs': cells[6].text.strip() == '1',
                        'mp': self._parse_minutes(cells[7].text.strip()),
                        'fg': self._parse_int(cells[8].text.strip()),
                        'fga': self._parse_int(cells[9].text.strip()),
                        'fg3': self._parse_int(cells[11].text.strip()),
                        'fg3a': self._parse_int(cells[12].text.strip()),
                        'ft': self._parse_int(cells[14].text.strip()),
                        'fta': self._parse_int(cells[15].text.strip()),
                        'orb': self._parse_int(cells[17].text.strip()),
                        'drb': self._parse_int(cells[18].text.strip()),
                        'trb': self._parse_int(cells[19].text.strip()),
                        'ast': self._parse_int(cells[20].text.strip()),
                        'stl': self._parse_int(cells[21].text.strip()),
                        'blk': self._parse_int(cells[22].text.strip()),
                        'tov': self._parse_int(cells[23].text.strip()),
                        'pf': self._parse_int(cells[24].text.strip()),
                        'pts': self._parse_int(cells[25].text.strip()),
                        'plus_minus': self._parse_int(cells[26].text.strip()) if len(cells) > 26 else 0
                    }
                    
                    # Convert to our format
                    game['points'] = game['pts']
                    game['rebounds'] = game['trb']
                    game['assists'] = game['ast']
                    game['minutes'] = game['mp']
                    game['fg_made'] = game['fg']
                    game['fg_attempted'] = game['fga']
                    game['fg3_made'] = game['fg3']
                    game['ft_made'] = game['ft']
                    game['ft_attempted'] = game['fta']
                    game['turnovers'] = game['tov']
                    
                    games.append(game)
                except Exception as e:
                    continue
            
            return games
            
        except Exception as e:
            print(f"[BREF] Error fetching game log: {e}")
            return []
    
    def _parse_date(self, date_str: str) -> str:
        """Parse date from Basketball Reference format"""
        try:
            # Format: "Wed, Oct 23, 2024"
            dt = datetime.strptime(date_str, "%a, %b %d, %Y")
            return dt.strftime("%Y-%m-%d")
        except:
            return date_str
    
    def _parse_minutes(self, minutes_str: str) -> float:
        """Parse minutes (e.g., '32:45' -> 32.75)"""
        try:
            if ':' in minutes_str:
                parts = minutes_str.split(':')
                return float(parts[0]) + float(parts[1]) / 60.0
            return float(minutes_str)
        except:
            return 0.0
    
    def _parse_int(self, value: str) -> int:
        """Parse integer, handling empty strings"""
        try:
            return int(value) if value else 0
        except:
            return 0


class KaggleDatasetSource:
    """Load data from Kaggle datasets"""
    
    def __init__(self, data_dir: str = "data/kaggle_datasets"):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
    
    def load_player_game_logs(self, dataset_name: str = "nba_player_game_logs") -> pd.DataFrame:
        """
        Load player game logs from Kaggle dataset
        
        Popular Kaggle datasets:
        - nba-player-game-logs
        - nba-players-stats
        - nba-2023-24-season
        """
        dataset_file = self.data_dir / f"{dataset_name}.csv"
        
        if not dataset_file.exists():
            print(f"[KAGGLE] Dataset not found: {dataset_file}")
            print(f"[KAGGLE] Download from: https://www.kaggle.com/datasets")
            print(f"[KAGGLE] Save to: {dataset_file}")
            return pd.DataFrame()
        
        try:
            df = pd.read_csv(dataset_file)
            print(f"[KAGGLE] Loaded {len(df)} rows from {dataset_name}")
            return df
        except Exception as e:
            print(f"[KAGGLE] Error loading dataset: {e}")
            return pd.DataFrame()
    
    def download_kaggle_dataset(self, dataset_name: str, username: str, api_key: str):
        """
        Download dataset from Kaggle using API
        
        Requires: pip install kaggle
        Setup: https://www.kaggle.com/docs/api
        """
        try:
            import kaggle
            from kaggle.api.kaggle_api_extended import KaggleApi
            
            api = KaggleApi()
            api.authenticate()
            
            # Download dataset
            kaggle.api.dataset_download_files(
                f"{username}/{dataset_name}",
                path=str(self.data_dir),
                unzip=True
            )
            
            print(f"[KAGGLE] Downloaded {dataset_name}")
            return True
        except Exception as e:
            print(f"[KAGGLE] Error downloading: {e}")
            print(f"[KAGGLE] Install: pip install kaggle")
            print(f"[KAGGLE] Setup: https://www.kaggle.com/docs/api")
            return False


class PreCollectedDatasetSource:
    """Load pre-collected datasets from local storage"""
    
    def __init__(self, data_dir: str = "data/pre_collected"):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
    
    def save_game_logs(self, player_id: int, game_logs: List[Dict], season: str):
        """Save game logs to local storage"""
        player_file = self.data_dir / f"player_{player_id}_{season}.json"
        
        with open(player_file, 'w') as f:
            json.dump(game_logs, f, indent=2, default=str)
    
    def load_game_logs(self, player_id: int, season: str) -> List[Dict]:
        """Load game logs from local storage"""
        player_file = self.data_dir / f"player_{player_id}_{season}.json"
        
        if not player_file.exists():
            return []
        
        try:
            with open(player_file, 'r') as f:
                return json.load(f)
        except:
            return []
    
    def list_available_seasons(self) -> List[str]:
        """List all available seasons in pre-collected data"""
        seasons = set()
        for file in self.data_dir.glob("*.json"):
            parts = file.stem.split('_')
            if len(parts) >= 3:
                seasons.add(parts[2])
        return sorted(list(seasons))


class MultiSourceDataService:
    """
    Unified data service that uses multiple sources
    Priority: FYP Datasets > Pre-collected > Kaggle > Basketball Reference > NBA API
    """
    
    def __init__(self, nba_api_service=None, fyp_datasets_dir: str = None):
        self.nba_api = nba_api_service
        self.bref = BasketballReferenceSource()
        self.kaggle = KaggleDatasetSource()
        self.pre_collected = PreCollectedDatasetSource()
        
        # FYP Datasets (highest priority - local, fast, comprehensive)
        if fyp_datasets_dir:
            try:
                from services.dataset_loader import FYPDatasetLoader
                self.fyp_loader = FYPDatasetLoader(fyp_datasets_dir)
                print(f"[MULTI-SOURCE] FYP datasets loaded from: {fyp_datasets_dir}")
            except Exception as e:
                print(f"[MULTI-SOURCE] Could not load FYP datasets: {e}")
                self.fyp_loader = None
        else:
            self.fyp_loader = None
        
        # Cache for player ID mappings
        self.player_id_mapping = {}
        self._load_player_mappings()
    
    def _load_player_mappings(self):
        """Load mappings between NBA API IDs and Basketball Reference IDs"""
        mapping_file = Path("data/player_id_mappings.json")
        if mapping_file.exists():
            try:
                with open(mapping_file, 'r') as f:
                    self.player_id_mapping = json.load(f)
            except:
                pass
    
    def get_player_game_log(
        self,
        player_id: int,
        player_name: str = None,
        season: str = "2024-25",
        last_n_games: int = 30
    ) -> List[Dict]:
        """
        Get player game log from best available source
        
        Tries sources in order:
        1. FYP Datasets (local, fast, comprehensive) 🆕
        2. Pre-collected data
        3. Kaggle dataset (if available)
        4. Basketball Reference (scraping, no rate limits)
        5. NBA API (fallback, has rate limits)
        """
        # Extract year from season (e.g., "2024-25" -> "2024")
        season_year = season.split('-')[0] if '-' in season else season
        
        # Try FYP datasets first (BEST option - local, fast, no API calls!)
        if self.fyp_loader:
            try:
                print(f"[MULTI-SOURCE] Loading from FYP datasets for player {player_id}...")
                fyp_games = self.fyp_loader.get_player_game_log_from_matchups(
                    player_id=player_id,
                    season=season_year,
                    include_playoffs=False
                )
                if fyp_games and len(fyp_games) >= last_n_games:
                    print(f"[MULTI-SOURCE] ✅ Found {len(fyp_games)} games from FYP datasets")
                    return fyp_games[:last_n_games]
                elif fyp_games:
                    print(f"[MULTI-SOURCE] Found {len(fyp_games)} games from FYP datasets (less than requested)")
                    return fyp_games
            except Exception as e:
                print(f"[MULTI-SOURCE] Error loading from FYP datasets: {e}")
        
        # Try pre-collected
        pre_collected = self.pre_collected.load_game_logs(player_id, season)
        if pre_collected and len(pre_collected) >= last_n_games:
            print(f"[MULTI-SOURCE] Using pre-collected data for player {player_id}")
            return pre_collected[:last_n_games]
        
        # Try Basketball Reference (no rate limits!)
        if player_name:
            bref_id = self._get_bref_id(player_id, player_name)
            if bref_id:
                print(f"[MULTI-SOURCE] Fetching from Basketball Reference for {player_name}")
                bref_games = self.bref.get_player_game_log(bref_id, season)
                if bref_games:
                    # Save for future use
                    self.pre_collected.save_game_logs(player_id, bref_games, season)
                    return bref_games[:last_n_games]
        
        # Fallback to NBA API (slow, rate limited)
        if self.nba_api:
            print(f"[MULTI-SOURCE] Falling back to NBA API for player {player_id}")
            return self.nba_api.get_player_game_log(player_id, season=season, last_n_games=last_n_games)
        
        return []
    
    def _get_bref_id(self, nba_id: int, player_name: str) -> Optional[str]:
        """Get Basketball Reference ID from NBA player ID/name"""
        # Check cache
        if nba_id in self.player_id_mapping:
            return self.player_id_mapping[nba_id]
        
        # Try to find from name (simplified - would need full mapping)
        # Format: first 5 letters of last name + first 2 letters of first name + 01
        # Example: "LeBron James" -> "jamesle01"
        try:
            parts = player_name.split()
            if len(parts) >= 2:
                last_name = parts[-1].lower()[:5]
                first_name = parts[0].lower()[:2]
                bref_id = f"{last_name}{first_name}01"
                
                # Cache it
                self.player_id_mapping[nba_id] = bref_id
                self._save_player_mappings()
                
                return bref_id
        except:
            pass
        
        return None
    
    def _save_player_mappings(self):
        """Save player ID mappings"""
        mapping_file = Path("data/player_id_mappings.json")
        mapping_file.parent.mkdir(parents=True, exist_ok=True)
        
        with open(mapping_file, 'w') as f:
            json.dump(self.player_id_mapping, f, indent=2)
    
    def bulk_collect_from_bref(
        self,
        player_list: List[Dict],
        season: str = "2024-25"
    ) -> Dict[int, List[Dict]]:
        """
        Bulk collect game logs from Basketball Reference
        
        Much faster than NBA API - no rate limits!
        """
        print(f"[MULTI-SOURCE] Bulk collecting from Basketball Reference...")
        print(f"   Players: {len(player_list)}, Season: {season}")
        
        results = {}
        for i, player in enumerate(player_list):
            player_id = player.get('id')
            player_name = player.get('full_name', '')
            
            if not player_id or not player_name:
                continue
            
            try:
                bref_id = self._get_bref_id(player_id, player_name)
                if bref_id:
                    games = self.bref.get_player_game_log(bref_id, season)
                    if games:
                        results[player_id] = games
                        # Save immediately
                        self.pre_collected.save_game_logs(player_id, games, season)
                    
                    # Small delay to be respectful
                    time.sleep(0.5)
                
                if (i + 1) % 10 == 0:
                    print(f"   Progress: {i+1}/{len(player_list)} players")
                    
            except Exception as e:
                print(f"   Error for {player_name}: {e}")
                continue
        
        print(f"[MULTI-SOURCE] Collected {len(results)} player game logs")
        return results

