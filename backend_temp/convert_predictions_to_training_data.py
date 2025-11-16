"""
Convert Existing Predictions to Training Data
---------------------------------------------
This script converts stored predictions into ML training data format.
Useful for quickly creating training data from existing predictions.

Usage:
    python backend/convert_predictions_to_training_data.py
"""

import json
import sys
from pathlib import Path
from datetime import datetime, date
from typing import Dict, List, Optional

def load_predictions(predictions_file: str = "backend/data/predictions.json") -> Dict:
    """Load existing predictions from JSON file"""
    predictions_path = Path(predictions_file)
    
    if not predictions_path.exists():
        print(f"❌ Predictions file not found: {predictions_file}")
        return {}
    
    with open(predictions_path, 'r') as f:
        predictions = json.load(f)
    
    return predictions

def convert_prediction_to_training_sample(prediction: Dict, nba_service) -> Optional[Dict]:
    """
    Convert a stored prediction to ML training data format.
    
    This attempts to reconstruct the features that were used for the prediction.
    """
    try:
        player_id = prediction.get('player_id')
        player_name = prediction.get('player_name')
        game_date_str = prediction.get('game_date')
        stat_type = prediction.get('stat_type', 'points').lower()
        
        if not player_id or not game_date_str:
            return None
        
        # Parse game date
        try:
            game_date = datetime.strptime(game_date_str.split('T')[0], '%Y-%m-%d').date()
        except:
            return None
        
        # Get player's game log
        try:
            # Get recent games (last 10)
            recent_games = nba_service.get_player_game_log(
                int(player_id),
                last_n_games=10
            )
            
            # Filter games before the prediction date
            recent_games = [g for g in recent_games if g.get('date') and g.get('date') < game_date_str.split('T')[0]]
            
            if len(recent_games) < 5:
                return None
            
            # Get player info
            player_info = nba_service.get_player_info(int(player_id))
            if not player_info:
                return None
            
            # Calculate player averages and advanced stats
            averages = nba_service.calculate_player_averages(recent_games)
            advanced_stats = nba_service.calculate_advanced_player_stats(recent_games, int(player_id))
            
            # Get actual game result (the game that was predicted)
            actual_game = None
            for game in recent_games:
                game_date_in_log = game.get('date', '')
                if game_date_in_log and game_date_in_log.startswith(game_date_str.split('T')[0]):
                    actual_game = game
                    break
            
            # If we can't find the actual game, we can't use this prediction
            if not actual_game:
                return None
            
            # Get actual stat value
            stat_key_map = {
                'points': 'points',
                'rebounds': 'rebounds',
                'assists': 'assists',
                'steals': 'steals',
                'blocks': 'blocks'
            }
            stat_key = stat_key_map.get(stat_type, 'points')
            actual_value = float(actual_game.get(stat_key, 0) or 0)
            
            # Reconstruct game context from prediction
            game_context = {
                'pace': prediction.get('game_pace', 100.0),
                'opponent_defensive_rating': prediction.get('opponent_defensive_rating', 110.0),
                'opponent_rank': 15,  # Default
                'is_home': 1 if prediction.get('is_home_game', True) else 0,
                'days_rest': 2,  # Default (could calculate if we had last game date)
                'team_pace': prediction.get('game_pace', 100.0),  # Approximate
                'team_off_rating': 110.0,  # Default
                'injury_status': 0  # Default
            }
            
            # Build feature vector (same format as ml_data_collector)
            features = {
                # Player historical stats
                'player_ppg_last_10': averages.get('ppg', 0),
                'player_apg_last_10': averages.get('apg', 0),
                'player_rpg_last_10': averages.get('rpg', 0),
                'player_avg_minutes_last_10': averages.get('mpg', averages.get('avg_minutes', 30.0)),
                
                # Advanced stats
                'player_usage_rate': advanced_stats.get('usage_rate', prediction.get('player_usage_rate', 25.0)),
                'player_true_shooting_pct': advanced_stats.get('true_shooting_pct', prediction.get('player_true_shooting_pct', 55.0)),
                'player_effective_fg_pct': advanced_stats.get('effective_fg_pct', 50.0),
                'player_consistency_rating': _encode_consistency(advanced_stats.get('consistency_rating', 'Unknown')),
                
                # Recent form (last 3 games)
                'player_ppg_last_3': _calculate_last_n_avg(recent_games[:3], 'points'),
                'player_trend': _calculate_trend(recent_games, stat_type),
                
                # Game context
                'game_pace': game_context.get('pace', 100.0),
                'opponent_defensive_rating': game_context.get('opponent_defensive_rating', 110.0),
                'opponent_rank_vs_position': game_context.get('opponent_rank', 15),
                'is_home_game': game_context.get('is_home', 1),
                'days_rest': game_context.get('days_rest', 2),
                
                # Team context
                'team_pace': game_context.get('team_pace', 100.0),
                'team_offensive_rating': game_context.get('team_off_rating', 110.0),
                
                # Injury status
                'injury_status': game_context.get('injury_status', 0),
                
                # Time features
                'day_of_week': game_date.weekday(),
                'month': game_date.month,
                'days_since_season_start': _days_since_season_start(game_date),
                
                # Target (actual outcome)
                f'actual_{stat_type}': actual_value,
                f'actual_{stat_type}_over_line': 1 if actual_value > prediction.get('predicted_line', 0) else 0,
            }
            
            return features
            
        except Exception as e:
            print(f"⚠️  Error processing prediction for {player_name}: {e}")
            return None
            
    except Exception as e:
        print(f"⚠️  Error converting prediction: {e}")
        return None

def _encode_consistency(consistency: str) -> int:
    """Encode consistency rating to numeric"""
    consistency_map = {
        'High': 2,
        'Medium': 1,
        'Low': 0,
        'Unknown': 1
    }
    return consistency_map.get(consistency, 1)

def _calculate_last_n_avg(games: List[Dict], stat_type: str) -> float:
    """Calculate average of last N games for a stat"""
    if not games:
        return 0.0
    
    stat_key = stat_type.lower()[:3] + 'g'  # 'points' -> 'ppg'
    stat_map = {
        'ppg': 'points',
        'apg': 'assists',
        'rpg': 'rebounds'
    }
    actual_key = stat_map.get(stat_key, 'points')
    
    values = [float(g.get(actual_key, 0) or 0) for g in games if g.get(actual_key)]
    return sum(values) / len(values) if values else 0.0

def _calculate_trend(games: List[Dict], stat_type: str) -> float:
    """Calculate trend (last 3 vs previous 3 games)"""
    if len(games) < 6:
        return 0.0
    
    last_3_avg = _calculate_last_n_avg(games[:3], stat_type)
    prev_3_avg = _calculate_last_n_avg(games[3:6], stat_type)
    
    if prev_3_avg == 0:
        return 0.0
    
    return (last_3_avg - prev_3_avg) / prev_3_avg  # Percentage change

def _days_since_season_start(game_date: date) -> int:
    """Calculate days since season start (October 1st)"""
    season_start = date(game_date.year, 10, 1)
    if game_date.month < 10:
        # If after new year, season started in previous year
        season_start = date(game_date.year - 1, 10, 1)
    
    return (game_date - season_start).days

def main():
    """Main conversion function"""
    print("=" * 60)
    print("Converting Predictions to Training Data")
    print("=" * 60)
    
    # Load predictions
    print("\n📊 Loading predictions...")
    predictions = load_predictions()
    
    if not predictions:
        print("❌ No predictions found. Make some predictions first!")
        return
    
    print(f"✅ Loaded {len(predictions)} predictions")
    
    # Initialize NBA service
    print("\n🔧 Initializing NBA service...")
    try:
        from services.nba_data import NBADataService
        nba_service = NBADataService()
        print("✅ NBA service initialized")
    except Exception as e:
        print(f"❌ Error initializing NBA service: {e}")
        return
    
    # Convert predictions to training data
    print("\n🔄 Converting predictions to training data...")
    training_data = []
    converted = 0
    failed = 0
    
    for pred_id, prediction in predictions.items():
        sample = convert_prediction_to_training_sample(prediction, nba_service)
        if sample:
            training_data.append(sample)
            converted += 1
        else:
            failed += 1
        
        if (converted + failed) % 10 == 0:
            print(f"   Processed {converted + failed}/{len(predictions)}...")
    
    print(f"\n✅ Converted {converted} predictions to training samples")
    if failed > 0:
        print(f"⚠️  {failed} predictions could not be converted (missing data)")
    
    if not training_data:
        print("\n❌ No training data could be created. Need predictions with actual game results.")
        return
    
    # Save training data
    output_dir = Path("backend/data/ml_training")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Determine stat type from first sample
    stat_type = "points"
    if 'actual_rebounds' in training_data[0]:
        stat_type = "rebounds"
    elif 'actual_assists' in training_data[0]:
        stat_type = "assists"
    
    output_file = output_dir / f"training_data_{stat_type}_from_predictions.json"
    
    print(f"\n💾 Saving training data to {output_file}...")
    with open(output_file, 'w') as f:
        json.dump(training_data, f, indent=2, default=str)
    
    print(f"✅ Saved {len(training_data)} training samples")
    print(f"\n📊 Training Data Summary:")
    print(f"   Samples: {len(training_data)}")
    print(f"   Features: {len(training_data[0]) if training_data else 0}")
    print(f"   Stat type: {stat_type}")
    print(f"\n💡 Next step: Train the model with:")
    print(f"   python backend/train_ml_model_auto.py")
    print(f"   or")
    print(f"   POST /api/ml/train-model with stat_type='{stat_type}'")

if __name__ == "__main__":
    main()

