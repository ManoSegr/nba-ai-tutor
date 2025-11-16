"""
Download NBA Data Directly on Cloud (2010-2025) - ONLY FROM GITHUB, ALL DATA TYPES
-----------------------------------------------------------------------------------
Downloads NBA data directly on AWS/Google Cloud without needing to upload files.

Uses:
1. GitHub nba_data repository (ALL available data types for 2010-2025)
   https://github.com/shufinskiy/nba_data
   - Matchups (2017-2024)
   - Play-by-play (2010-2024): datanba, nbastats, pbpstats, cdnnba, nbastatsv3
   - Shot details (2010-2024)

This avoids uploading large dataset files!
"""

import json
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Optional, Union, Sequence
import pandas as pd
import requests
from bs4 import BeautifulSoup
import time
import os
from urllib.request import urlopen
import tarfile
from io import BytesIO, TextIOWrapper
import csv
from itertools import product

# Try to import Kaggle API (optional)
try:
    import kaggle
    from kaggle.api.kaggle_api_extended import KaggleApi
    KAGGLE_AVAILABLE = True
except ImportError:
    KAGGLE_AVAILABLE = False
    print("[INFO] Kaggle API not installed. Install with: pip install kaggle")


class GitHubNBADataDownloader:
    """
    Download NBA data from GitHub repository: https://github.com/shufinskiy/nba_data
    
    Contains:
    - Play-by-play data (1996-2024)
    - Matchups data (2017-2024)
    - Shot details (1996-2024)
    - Multiple sources: stats.nba.com, data.nba.com, pbpstats.com
    """
    
    def __init__(self, output_dir: str = "~/FYP_Final/nba_data/datasets"):
        self.output_dir = Path(output_dir).expanduser()
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.repo_url = "https://raw.githubusercontent.com/shufinskiy/nba_data/main/list_data.txt"
    
    def load_nba_data(
        self,
        seasons: Union[Sequence, int] = range(2017, 2025),
        data: Union[Sequence, str] = ("matchups", "datanba", "nbastats", "pbpstats", "shotdetail", "cdnnba", "nbastatsv3"),
        seasontype: str = 'rg',
        league: str = 'nba',
        untar: bool = True,
        in_memory: bool = False,
        use_pandas: bool = True
    ) -> Optional[Union[List, pd.DataFrame]]:
        """
        Load NBA data from GitHub repository
        
        Args:
            seasons: Years (e.g., range(2017, 2025) for 2017-2024)
            data: Data types to load ('matchups', 'datanba', 'nbastats', etc.)
            seasontype: 'rg' (regular), 'po' (playoffs), or 'both'
            league: 'nba' or 'wnba'
            untar: Extract tar.xz files
            in_memory: Load into memory (not saved to disk)
            use_pandas: Return pandas DataFrame (if in_memory=True)
        """
        if isinstance(seasons, int):
            seasons = (seasons,)
        if isinstance(data, str):
            data = (data,)
        
        if (len(data) > 1) & in_memory:
            raise ValueError("Parameter in_memory=True available only when loading a single data type")
        
        # Build file names
        if seasontype == 'rg':
            need_data = tuple(["_".join([d, str(season)]) for (d, season) in product(data, seasons)])
        elif seasontype == 'po':
            need_data = tuple(["_".join([d, seasontype, str(season)]) 
                              for (d, seasontype, season) in product(data, (seasontype,), seasons)])
        else:  # both
            need_data_rg = tuple(["_".join([d, str(season)]) for (d, season) in product(data, seasons)])
            need_data_po = tuple(["_".join([d, seasontype, str(season)]) 
                                  for (d, seasontype, season) in product(data, ('po',), seasons)])
            need_data = need_data_rg + need_data_po
        
        if league.lower() == 'wnba':
            need_data = ['wnba_' + x for x in need_data]
        
        # Check what already exists
        check_data = [file + ".csv" if untar else file + ".tar.xz" for file in need_data]
        not_exists = [not self.output_dir.joinpath(check_file).is_file() for check_file in check_data]
        need_data = [file for (file, not_exist) in zip(need_data, not_exists) if not_exist]
        
        if not need_data:
            print("[GITHUB] All requested files already exist!")
            return None
        
        # Get file list from repository
        print(f"[GITHUB] Fetching file list from repository...")
        with urlopen(self.repo_url) as f:
            v = f.read().decode('utf-8').strip()
        
        name_v = [string.split("=")[0] for string in v.split("\n")]
        element_v = [string.split("=")[1] for string in v.split("\n")]
        
        need_name = [name for name in name_v if name in need_data]
        need_element = [element for (name, element) in zip(name_v, element_v) if name in need_data]
        
        if not need_name:
            print(f"[WARNING] No matching files found for requested data")
            return None
        
        print(f"[GITHUB] Found {len(need_name)} files to download")
        
        if in_memory:
            if use_pandas:
                table = pd.DataFrame()
            else:
                table = []
        
        # Download files
        for i, (name, url) in enumerate(zip(need_name, need_element)):
            print(f"[GITHUB] Downloading {i+1}/{len(need_name)}: {name}...")
            try:
                with urlopen(url) as response:
                    if response.status != 200:
                        print(f"[ERROR] Failed to download {name}: HTTP {response.status}")
                        continue
                    file_content = response.read()
                    
                    if in_memory:
                        with tarfile.open(fileobj=BytesIO(file_content), mode='r:xz') as tar:
                            csv_file_name = "".join([name, ".csv"])
                            csv_file = tar.extractfile(csv_file_name)
                            if csv_file:
                                if use_pandas:
                                    table = pd.concat([table, pd.read_csv(csv_file)], axis=0, ignore_index=True)
                                else:
                                    csv_reader = csv.reader(TextIOWrapper(csv_file, encoding="utf-8"))
                                    for row in csv_reader:
                                        table.append(row)
                    else:
                        # Save tar.xz file
                        tar_file = self.output_dir / "".join([name, ".tar.xz"])
                        with tar_file.open(mode='wb') as f:
                            f.write(file_content)
                        
                        if untar:
                            # Extract CSV
                            with tarfile.open(tar_file) as tar:
                                tar.extract("".join([name, ".csv"]), self.output_dir)
                            # Delete tar.xz
                            tar_file.unlink()
                            print(f"[OK] Extracted {name}.csv")
                        else:
                            print(f"[OK] Saved {name}.tar.xz")
                
                time.sleep(0.5)  # Be respectful
                
            except Exception as e:
                print(f"[ERROR] Error downloading {name}: {e}")
                continue
        
        if in_memory:
            return table
        else:
            return None
    
    def download_matchups_data(self, seasons: range = range(2017, 2025)):
        """Download matchups data (2017-2024)"""
        print(f"\n[GITHUB] Downloading matchups data for seasons {seasons[0]}-{seasons[-1]}...")
        return self.load_nba_data(
            seasons=seasons,
            data=("matchups",),
            seasontype='both',  # Regular + playoffs
            untar=True
        )
    
    def download_all_data(self, seasons: range = range(2017, 2025)):
        """Download all available data types"""
        print(f"\n[GITHUB] Downloading all data types for seasons {seasons[0]}-{seasons[-1]}...")
        return self.load_nba_data(
            seasons=seasons,
            data=("matchups", "datanba", "nbastats", "pbpstats", "shotdetail", "cdnnba", "nbastatsv3"),
            seasontype='both',
            untar=True
        )


class BasketballReferenceDownloader:
    """Download historical NBA data from Basketball Reference (2010-2024)"""
    
    def __init__(self, output_dir: str = "~/FYP_Final/nba_data/datasets"):
        self.base_url = "https://www.basketball-reference.com"
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        self.output_dir = Path(output_dir).expanduser()
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    def download_season_data(self, season: int) -> bool:
        """
        Download all player game logs for a season from Basketball Reference
        
        Args:
            season: Year (e.g., 2024 for 2024-25 season)
        """
        print(f"\n[BBREF] Downloading season {season}...")
        
        # Get all players for the season
        players_url = f"{self.base_url}/leagues/NBA_{season}_per_game.html"
        
        try:
            response = requests.get(players_url, headers=self.headers, timeout=30)
            response.raise_for_status()
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Find player table
            table = soup.find('table', {'id': 'per_game_stats'})
            if not table:
                print(f"[ERROR] Could not find player table for {season}")
                return False
            
            # Extract player IDs and names
            players = []
            rows = table.find_all('tr')[1:]  # Skip header
            
            for row in rows:
                if 'thead' in str(row.get('class', [])):
                    continue
                
                player_cell = row.find('td', {'data-stat': 'player'})
                if player_cell and player_cell.find('a'):
                    player_link = player_cell.find('a')
                    player_id = player_link['href'].split('/')[-1].replace('.html', '')
                    player_name = player_link.text.strip()
                    players.append({'id': player_id, 'name': player_name})
            
            print(f"[BBREF] Found {len(players)} players for {season}")
            
            # Download game logs for each player
            all_games = []
            for idx, player in enumerate(players):
                if (idx + 1) % 50 == 0:
                    print(f"[BBREF] Processing player {idx + 1}/{len(players)}...")
                
                games = self._download_player_games(player['id'], season)
                if games:
                    all_games.extend(games)
                
                # Rate limiting (be respectful)
                time.sleep(0.5)
            
            # Save to CSV (similar format to matchups files)
            if all_games:
                df = pd.DataFrame(all_games)
                output_file = self.output_dir / f"matchups_{season}.csv"
                df.to_csv(output_file, index=False)
                print(f"[OK] Saved {len(all_games)} games to {output_file}")
                return True
            
            return False
            
        except Exception as e:
            print(f"[ERROR] Error downloading season {season}: {e}")
            return False
    
    def _download_player_games(self, player_id: str, season: int) -> List[Dict]:
        """Download game log for a single player"""
        try:
            url = f"{self.base_url}/players/{player_id[0]}/{player_id}/gamelog/{season}"
            response = requests.get(url, headers=self.headers, timeout=30)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            table = soup.find('table', {'id': 'pgl_basic'})
            if not table:
                return []
            
            games = []
            rows = table.find_all('tr')[1:]
            
            for row in rows:
                if 'thead' in str(row.get('class', [])) or not row.find('td'):
                    continue
                
                cells = row.find_all(['th', 'td'])
                if len(cells) < 10:
                    continue
                
                try:
                    game = {
                        'season': season,
                        'player_id': player_id,
                        'game_date': self._parse_date(cells[0].text.strip()),
                        'team': cells[2].text.strip(),
                        'opponent': cells[4].text.strip().replace('@', '').replace('vs', '').strip(),
                        'points': self._parse_int(cells[25].text.strip()) if len(cells) > 25 else 0,
                        'rebounds': self._parse_int(cells[19].text.strip()) if len(cells) > 19 else 0,
                        'assists': self._parse_int(cells[20].text.strip()) if len(cells) > 20 else 0,
                        'steals': self._parse_int(cells[21].text.strip()) if len(cells) > 21 else 0,
                        'blocks': self._parse_int(cells[22].text.strip()) if len(cells) > 22 else 0,
                        'turnovers': self._parse_int(cells[23].text.strip()) if len(cells) > 23 else 0,
                        'fg_made': self._parse_int(cells[8].text.strip()) if len(cells) > 8 else 0,
                        'fg_attempted': self._parse_int(cells[9].text.strip()) if len(cells) > 9 else 0,
                        'fg3_made': self._parse_int(cells[11].text.strip()) if len(cells) > 11 else 0,
                        'fg3_attempted': self._parse_int(cells[12].text.strip()) if len(cells) > 12 else 0,
                        'ft_made': self._parse_int(cells[14].text.strip()) if len(cells) > 14 else 0,
                        'ft_attempted': self._parse_int(cells[15].text.strip()) if len(cells) > 15 else 0,
                        'minutes': self._parse_minutes(cells[7].text.strip()) if len(cells) > 7 else 0,
                    }
                    games.append(game)
                except:
                    continue
            
            return games
            
        except Exception as e:
            return []
    
    def _parse_int(self, value: str) -> int:
        """Parse integer from string"""
        try:
            return int(float(value)) if value else 0
        except:
            return 0
    
    def _parse_minutes(self, value: str) -> int:
        """Parse minutes from MM:SS format"""
        try:
            if ':' in value:
                parts = value.split(':')
                return int(parts[0]) * 60 + int(parts[1])
            return int(float(value)) * 60 if value else 0
        except:
            return 0
    
    def _parse_date(self, value: str) -> str:
        """Parse date from Basketball Reference format"""
        try:
            # Format: "Mon, Oct 18, 2024" or "Oct 18, 2024"
            dt = datetime.strptime(value, "%a, %b %d, %Y")
            return dt.strftime("%Y-%m-%d")
        except:
            try:
                dt = datetime.strptime(value, "%b %d, %Y")
                return dt.strftime("%Y-%m-%d")
            except:
                return value


class KaggleDatasetDownloader:
    """Download NBA datasets from Kaggle"""
    
    def __init__(self, output_dir: str = "~/FYP_Final/nba_data/datasets"):
        self.output_dir = Path(output_dir).expanduser()
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        if not KAGGLE_AVAILABLE:
            print("[WARNING] Kaggle API not available. Install with: pip install kaggle")
            print("[INFO] Setup: https://www.kaggle.com/docs/api")
    
    def download_nba_datasets(self):
        """Download popular NBA datasets from Kaggle"""
        if not KAGGLE_AVAILABLE:
            print("[ERROR] Kaggle API not installed")
            return False
        
        # Popular NBA datasets on Kaggle
        datasets = [
            "dansbecker/nba-shot-logs",  # Shot logs
            "justinas/nba-players-data",  # Player data
            "jayrav13/nba-players-stats",  # Player stats
            "drgilermo/nba-players-stats",  # Historical stats
        ]
        
        try:
            api = KaggleApi()
            api.authenticate()
            
            for dataset in datasets:
                print(f"\n[KAGGLE] Downloading {dataset}...")
                try:
                    kaggle.api.dataset_download_files(
                        dataset,
                        path=str(self.output_dir),
                        unzip=True
                    )
                    print(f"[OK] Downloaded {dataset}")
                except Exception as e:
                    print(f"[WARNING] Could not download {dataset}: {e}")
            
            return True
            
        except Exception as e:
            print(f"[ERROR] Kaggle download failed: {e}")
            return False


def main():
    """Download NBA data directly on cloud (2010-2025) - ONLY FROM GITHUB, ALL DATA TYPES"""
    print("=" * 70)
    print("DOWNLOAD NBA DATA DIRECTLY ON CLOUD (2010-2025)")
    print("=" * 70)
    print("\nThis script downloads ALL NBA data from GitHub automatically!")
    print("\nStrategy:")
    print("  - 2010-2025: GitHub nba_data (ALL available data types!)")
    print("  - ONLY from GitHub - no other sources")
    print("\nAll data goes directly to cloud - no upload needed!")
    
    output_dir = os.environ.get('NBA_DATA_DIR', '~/FYP_Final/nba_data/datasets')
    print(f"\n[INFO] Output directory: {output_dir}")
    
    # Download 2010-2025 automatically - ALL DATA TYPES from GitHub ONLY
    print("\n" + "=" * 70)
    print("AUTOMATIC DOWNLOAD: 2010-2025 (ALL DATA TYPES FROM GITHUB ONLY)")
    print("=" * 70)
    
    github_downloader = GitHubNBADataDownloader(output_dir)
    
    # Download ALL available data types for 2010-2025
    print("\n[DOWNLOAD] Downloading ALL data types from GitHub (2010-2025)...")
    print("[INFO] This includes: matchups, datanba, nbastats, pbpstats, shotdetail, cdnnba, nbastatsv3")
    print("[INFO] Note: Some data types may only be available for certain seasons (e.g., matchups: 2017-2024)")
    
    github_downloader.download_all_data(seasons=range(2010, 2026))
    print("[OK] GitHub download complete!")
    
    # Summary
    print("\n" + "=" * 70)
    print("DOWNLOAD COMPLETE!")
    print("=" * 70)
    print(f"\n[INFO] Data saved to: {output_dir}")
    print("[INFO] Seasons downloaded: 2010-2025 (16 seasons)")
    print("[INFO] Data types downloaded (ALL from GitHub):")
    print("  - Matchups: 2017-2024 (available seasons)")
    print("  - Play-by-play: 2010-2024 (datanba, nbastats, pbpstats, cdnnba, nbastatsv3)")
    print("  - Shot details: 2010-2024")
    print("  - All other available data types")
    print("[INFO] You can now run: python create_comprehensive_training_data_parallel.py")
    
    # All data types already downloaded above - no need for optional step
    
    print("\n" + "=" * 70)
    print("ALL DOWNLOADS COMPLETE!")
    print("=" * 70)
    print(f"\n[INFO] Data ready in: {output_dir}")
    print("[INFO] Ready to run data collection script!")


if __name__ == "__main__":
    # For automated cloud execution, skip user input
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == '--auto':
        # Auto mode - no user input
        main()
    else:
        # Interactive mode (original)
        print("=" * 70)
        print("DOWNLOAD NBA DATA DIRECTLY ON CLOUD (2010-2024)")
        print("=" * 70)
        print("\nThis script downloads NBA data without needing to upload files!")
        print("\nSources:")
        print("  1. GitHub nba_data (matchups 2017-2024)")
        print("  2. Basketball Reference (game logs 2010-2016)")
        print("  3. Kaggle datasets (optional)")
        
        # Ask user which method to use
        print("\n" + "=" * 70)
        print("Choose download method:")
        print("  1. Automatic (2010-2024) - Recommended!")
        print("  2. GitHub nba_data only (2017-2024)")
        print("  3. Basketball Reference only (2010-2016)")
        print("  4. Kaggle datasets (if you have Kaggle API setup)")
        
        choice = input("\nEnter choice (1/2/3/4, default=1): ").strip() or "1"
        
        output_dir = os.environ.get('NBA_DATA_DIR', '~/FYP_Final/nba_data/datasets')
        print(f"\n[INFO] Output directory: {output_dir}")
        
        if choice == '1':
            # Automatic - use main() function
            main()
        elif choice == '2':
            # GitHub only
            print("\n[INFO] Downloading 2017-2024 from GitHub...")
            github_downloader = GitHubNBADataDownloader(output_dir)
            github_downloader.download_matchups_data(seasons=range(2017, 2025))
        elif choice == '3':
            # Basketball Reference only
            print("\n[INFO] Downloading 2010-2016 from Basketball Reference...")
            bref_downloader = BasketballReferenceDownloader(output_dir)
            seasons = list(range(2010, 2017))
            for season in seasons:
                bref_downloader.download_season_data(season)
                time.sleep(2)
        elif choice == '4':
            # Kaggle
            if KAGGLE_AVAILABLE:
                kaggle_downloader = KaggleDatasetDownloader(output_dir)
                kaggle_downloader.download_nba_datasets()
            else:
                print("\n[INFO] To use Kaggle:")
                print("  1. Install: pip install kaggle")
                print("  2. Setup API: https://www.kaggle.com/docs/api")
                print("  3. Download kaggle.json from your account")
                print("  4. Place in: ~/.kaggle/kaggle.json")
        
        print("\n" + "=" * 70)
        print("DOWNLOAD COMPLETE!")
        print("=" * 70)
        print(f"\n[INFO] Data saved to: {output_dir}")
        print("[INFO] You can now run: python create_comprehensive_training_data_parallel.py")

