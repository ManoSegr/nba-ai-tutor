"""
Game Results Fetcher Service
-----------------------------
Fetches actual game results from NBA API and updates predictions.

Purpose:
- Fetch completed games for a given date
- Get player box scores
- Match predictions to actual results
- Update prediction tracker with actual values
"""

from datetime import datetime, date, timedelta
from typing import List, Dict, Optional, Tuple
import requests
from nba_api.stats.endpoints import boxscoresummaryv2, boxscoretraditionalv2, scoreboardv2
from nba_api.stats.static import teams
import time


class ResultFetcher:
    """
    Fetches game results and player stats from NBA API.
    """
    
    def __init__(self, nba_service=None):
        """
        Args:
            nba_service: NBADataService instance (for player lookup)
        """
        self.nba_service = nba_service
        self.team_id_map = {team['abbreviation']: team['id'] for team in teams.get_teams()}
    
    def fetch_game_results_for_date(self, game_date: date) -> List[Dict]:
        """
        Fetch all completed games for a given date.
        
        Args:
            game_date: Date to fetch games for
            
        Returns:
            List of game results with player box scores
            [
                {
                    'game_id': '12345678',
                    'game_date': '2025-11-03',
                    'home_team': 'Lakers',
                    'away_team': 'Warriors',
                    'player_stats': [
                        {
                            'player_id': '2544',
                            'player_name': 'LeBron James',
                            'team': 'Lakers',
                            'points': 28,
                            'rebounds': 8,
                            'assists': 9,
                            'minutes': 36.5,
                            ...
                        }
                    ]
                }
            ]
        """
        try:
            # Convert date to format NBA API expects
            date_str = game_date.strftime("%m/%d/%Y")
            print(f"📊 Fetching game results for {date_str}...")
            
            # Fetch scoreboard
            scoreboard = scoreboardv2.ScoreboardV2(
                game_date=date_str,
                league_id='00',
                day_offset=0
            )
            
            # Get game headers
            game_header = scoreboard.game_header.get_data_frame()
            
            if game_header.empty:
                print(f"⚠️ No games found for {date_str}")
                return []
            
            results = []
            
            # For each game, fetch box score
            for _, game in game_header.iterrows():
                game_id = game['GAME_ID']
                game_date_est = game['GAME_DATE_EST']
                
                # Check if game is finished (status = 3)
                game_status = game.get('GAME_STATUS_ID', 0)
                if game_status != 3:  # 3 = finished
                    print(f"⏸️ Game {game_id} not finished yet (status: {game_status})")
                    continue
                
                try:
                    # Fetch box score
                    box_score = boxscoretraditionalv2.BoxScoreTraditionalV2(game_id=game_id)
                    
                    # Get player stats
                    player_stats_df = box_score.player_stats.get_data_frame()
                    team_stats_df = box_score.team_stats.get_data_frame()
                    
                    # Get team names
                    home_team_id = game['HOME_TEAM_ID']
                    away_team_id = game['VISITOR_TEAM_ID']
                    
                    home_team = next(
                        (t['abbreviation'] for t in teams.get_teams() if t['id'] == home_team_id),
                        'Unknown'
                    )
                    away_team = next(
                        (t['abbreviation'] for t in teams.get_teams() if t['id'] == away_team_id),
                        'Unknown'
                    )
                    
                    # Process player stats
                    player_stats = []
                    for _, player_row in player_stats_df.iterrows():
                        # Skip if player didn't play
                        if player_row.get('MIN') is None or player_row.get('MIN') == '':
                            continue
                        
                        # Convert minutes (format: "MM:SS" or "MM.SS")
                        minutes_str = str(player_row.get('MIN', '0:00'))
                        if ':' in minutes_str:
                            parts = minutes_str.split(':')
                            minutes_decimal = float(parts[0]) + float(parts[1]) / 60.0
                        else:
                            minutes_decimal = float(minutes_str) if minutes_str else 0.0
                        
                        player_stats.append({
                            'player_id': str(player_row['PLAYER_ID']),
                            'player_name': player_row['PLAYER_NAME'],
                            'team': home_team if player_row['TEAM_ID'] == home_team_id else away_team,
                            'points': int(player_row.get('PTS', 0) or 0),
                            'rebounds': int(player_row.get('REB', 0) or 0),
                            'assists': int(player_row.get('AST', 0) or 0),
                            'steals': int(player_row.get('STL', 0) or 0),
                            'blocks': int(player_row.get('BLK', 0) or 0),
                            'three_pointers_made': int(player_row.get('FG3M', 0) or 0),
                            'minutes': round(minutes_decimal, 1),
                            'game_id': game_id
                        })
                    
                    results.append({
                        'game_id': game_id,
                        'game_date': game_date_est,
                        'home_team': home_team,
                        'away_team': away_team,
                        'player_stats': player_stats
                    })
                    
                    print(f"✅ Fetched game {game_id}: {away_team} @ {home_team} ({len(player_stats)} players)")
                    
                    # Rate limiting
                    time.sleep(0.6)
                    
                except Exception as e:
                    print(f"⚠️ Error fetching box score for game {game_id}: {e}")
                    continue
            
            print(f"✅ Fetched {len(results)} completed games")
            return results
            
        except Exception as e:
            print(f"❌ Error fetching game results: {e}")
            return []
    
    def match_prediction_to_result(self, 
                                   prediction: Dict, 
                                   game_results: List[Dict]) -> Optional[Dict]:
        """
        Match a prediction to actual game result.
        
        Args:
            prediction: Prediction record from tracker
            game_results: List of game results from fetch_game_results_for_date
            
        Returns:
            Matching player stats dict or None if not found
        """
        player_id = prediction.get('player_id')
        game_date = prediction.get('game_date')
        stat_type = prediction.get('stat_type', '').lower()
        
        # Convert game_date if it's a string
        if isinstance(game_date, str):
            try:
                game_date = datetime.fromisoformat(game_date).date()
            except:
                try:
                    game_date = datetime.strptime(game_date, '%Y-%m-%d').date()
                except:
                    return None
        
        # Find matching game
        for game_result in game_results:
            result_date = game_result.get('game_date')
            if isinstance(result_date, str):
                try:
                    result_date = datetime.strptime(result_date, '%Y-%m-%d').date()
                except:
                    continue
            
            # Check if dates match (allow 1 day difference for timezone issues)
            if abs((game_date - result_date).days) > 1:
                continue
            
            # Find player in game results
            for player_stat in game_result.get('player_stats', []):
                if player_stat.get('player_id') == player_id:
                    # Map stat type to field name
                    stat_field_map = {
                        'points': 'points',
                        'rebounds': 'rebounds',
                        'assists': 'assists',
                        'steals': 'steals',
                        'blocks': 'blocks',
                        'three_pointers': 'three_pointers_made',
                        'three pointers': 'three_pointers_made',
                        '3pt': 'three_pointers_made',
                        '3-pointers': 'three_pointers_made'
                    }
                    
                    stat_field = stat_field_map.get(stat_type, 'points')
                    actual_value = player_stat.get(stat_field, 0)
                    
                    return {
                        'actual_value': float(actual_value),
                        'player_minutes_played': player_stat.get('minutes', 0),
                        'game_id': game_result.get('game_id'),
                        'opponent': (
                            game_result['away_team'] 
                            if player_stat['team'] == game_result['home_team']
                            else game_result['home_team']
                        )
                    }
        
        return None
    
    def update_pending_predictions(self, 
                                  tracker, 
                                  game_date: Optional[date] = None) -> Dict[str, int]:
        """
        Fetch results for a date and update all pending predictions.
        
        Args:
            tracker: PredictionTracker instance
            game_date: Date to fetch (default: yesterday)
            
        Returns:
            {
                'games_fetched': 5,
                'predictions_updated': 12,
                'predictions_not_found': 3
            }
        """
        if game_date is None:
            game_date = date.today() - timedelta(days=1)  # Yesterday
        
        # Fetch game results
        game_results = self.fetch_game_results_for_date(game_date)
        
        if not game_results:
            return {
                'games_fetched': 0,
                'predictions_updated': 0,
                'predictions_not_found': 0,
                'error': 'No games found'
            }
        
        # Get pending predictions
        pending = tracker.get_pending_predictions()
        
        # Filter by date
        pending_for_date = [
            p for p in pending
            if p.get('game_date') == game_date.isoformat() or 
               (isinstance(p.get('game_date'), str) and 
                datetime.strptime(p.get('game_date'), '%Y-%m-%d').date() == game_date)
        ]
        
        updated = 0
        not_found = 0
        
        # Update each prediction
        for pending_pred in pending_for_date:
            uuid_str = pending_pred.get('uuid')
            
            # Get full prediction record
            full_pred = tracker.predictions.get(uuid_str)
            if not full_pred:
                continue
            
            # Match to result
            result = self.match_prediction_to_result(full_pred, game_results)
            
            if result:
                # Update prediction
                success = tracker.update_result(
                    prediction_uuid=uuid_str,
                    actual_value=result['actual_value'],
                    player_minutes_played=result.get('player_minutes_played')
                )
                if success:
                    updated += 1
                    print(f"✅ Updated {pending_pred.get('player_name')}: {result['actual_value']}")
                else:
                    not_found += 1
            else:
                not_found += 1
                print(f"⚠️ No result found for {pending_pred.get('player_name')} ({uuid_str[:8]}...)")
        
        return {
            'games_fetched': len(game_results),
            'predictions_updated': updated,
            'predictions_not_found': not_found,
            'date': game_date.isoformat()
        }


# ============================================
# Helper Functions
# ============================================

def fetch_and_update_results(tracker, result_fetcher, days_back: int = 1) -> Dict:
    """
    Convenience function to fetch results for past N days.
    
    Args:
        tracker: PredictionTracker instance
        result_fetcher: ResultFetcher instance
        days_back: Number of days to look back (default: 1)
    
    Returns:
        Summary of updates
    """
    total_updates = {
        'games_fetched': 0,
        'predictions_updated': 0,
        'predictions_not_found': 0,
        'dates_processed': []
    }
    
    for i in range(days_back):
        check_date = date.today() - timedelta(days=i + 1)
        result = result_fetcher.update_pending_predictions(tracker, check_date)
        
        total_updates['games_fetched'] += result.get('games_fetched', 0)
        total_updates['predictions_updated'] += result.get('predictions_updated', 0)
        total_updates['predictions_not_found'] += result.get('predictions_not_found', 0)
        total_updates['dates_processed'].append(check_date.isoformat())
    
    return total_updates

