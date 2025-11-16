"""
NBA AI Tutor - FastAPI Backend
Main application file with all endpoints and service initialization
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, date
from pathlib import Path
import numpy as np
import traceback
import os
from uuid import uuid4
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Import services
from services.nba_data import NBADataService
from services.projection_engine_v2 import ProjectionEngineV2
# Probability calculations are in projection_engine_v2
from services.matchup_analyzer import MatchupAnalyzer
from services.ai_explanation import AIExplanationService, ProjectionData
from services.injury_service import InjuryService
from services.prediction_tracker import PredictionTracker
from services.calibration_service import CalibrationService
from services.ml_model import MLProjectionModel, AdvancedEnsembleModel
from services.ml_data_collector import MLDataCollector
from services.emotional_analytics import EmotionalAnalytics
from services.result_fetcher import ResultFetcher
from services.team_rosters import get_key_players_for_team
from services.external_prediction_service import ExternalPredictionManager

# Import API routes
from api import accuracy_routes, ml_routes

# Global service instances
nba_service = None
prob_engine_v2 = None
projection_engine_v2 = None
matchup_analyzer = None
ai_explanation = None
injury_service = None
prediction_tracker = None
calibration_service = None
ml_data_collector = None
ml_model = None
advanced_ensemble = None
external_prediction_manager = None
emotional_analytics = None
result_fetcher = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager"""
    global nba_service, prob_engine_v2, projection_engine_v2, matchup_analyzer
    global ai_explanation, injury_service, prediction_tracker, calibration_service
    global ml_data_collector, ml_model, advanced_ensemble, external_prediction_manager
    global emotional_analytics, result_fetcher
    
    # Startup
    print("[STARTUP] NBA AI Tutor Backend Starting...")
    
    # Ensure data directories exist
    Path("data").mkdir(exist_ok=True)
    Path("data/ml_training").mkdir(exist_ok=True)
    Path("saved_models").mkdir(exist_ok=True)
    print("[OK] Data directories initialized")
    
    # Initialize services
    nba_service = NBADataService()
    # Probability calculations are in projection_engine_v2
    projection_engine_v2 = ProjectionEngineV2()
    matchup_analyzer = MatchupAnalyzer()
    ai_explanation = AIExplanationService()
    injury_service = InjuryService()
    prediction_tracker = PredictionTracker(db_path="data/predictions.json")
    calibration_service = CalibrationService(tracker=prediction_tracker)
    ml_data_collector = MLDataCollector(nba_service)
    ml_model = MLProjectionModel()
    
    # Try to load saved model if it exists
    saved_models_dir = Path("saved_models")
    if saved_models_dir.exists():
        model_files = list(saved_models_dir.glob("*.pkl"))
        if model_files:
            # Load the most recent model
            latest_model = sorted(model_files, key=lambda x: x.stat().st_mtime, reverse=True)[0]
            try:
                ml_model.load_model(str(latest_model))
                print(f"[OK] Loaded trained ML model: {latest_model.name}")
                print(f"     Model type: {ml_model.model_type}, Features: {len(ml_model.feature_names) if ml_model.feature_names else 0}")
                if ml_model.test_metrics:
                    print(f"     Test MAE: {ml_model.test_metrics.get('mae', 0):.2f}, R²: {ml_model.test_metrics.get('r2', 0):.3f}")
            except Exception as e:
                print(f"[WARNING] Could not load saved model: {e}")
                print(f"     Starting with untrained model")
    
    # Initialize advanced ensemble and external prediction manager
    advanced_ensemble = AdvancedEnsembleModel(
        traditional_weight=0.35,
        ml_weight=0.45,
        external_weight=0.20
    )
    advanced_ensemble.set_ml_model(ml_model)
    
    external_prediction_manager = ExternalPredictionManager()
    print(f"[OK] External prediction services: {', '.join(external_prediction_manager.get_available_services()) or 'None available (requires API keys)'}")
    
    emotional_analytics = EmotionalAnalytics()
    result_fetcher = ResultFetcher(nba_service=nba_service)
    
    # Set services in route modules
    accuracy_routes.tracker = prediction_tracker
    accuracy_routes.result_fetcher = result_fetcher
    accuracy_routes.calibration_service = calibration_service
    
    ml_routes.ml_data_collector = ml_data_collector
    ml_routes.ml_model = ml_model
    
    print("[INIT] Loading NBA data pipelines...")
    print("[OK] Backend ready!")
    
    yield
    
    # Shutdown (if needed)
    print("[SHUTDOWN] Backend shutting down...")

# Create FastAPI app
app = FastAPI(
    title="NBA AI Tutor API",
    description="AI-powered NBA analytics and educational platform",
    version="0.1.0",
    lifespan=lifespan
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:3001"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(accuracy_routes.router)
app.include_router(ml_routes.router)

# Root endpoint
@app.get("/")
async def root():
    return {"status": "online", "message": "NBA AI Tutor API is running"}

# Health check
@app.get("/health")
async def health_check():
    return {"status": "healthy", "version": "0.1.0"}

# Today's games endpoint
@app.get("/api/games/today")
async def get_todays_games():
    """Get today's NBA games with key players"""
    try:
        games_list = nba_service.get_todays_games()
        
        # get_todays_games() returns a list, not a dict
        # Enhance games with key players
        for game in games_list:
            home_team = game.get('home_team_name', '')
            away_team = game.get('away_team_name', '')
            
            if not game.get('home_key_players'):
                game['home_key_players'] = get_key_players_for_team(home_team)
            if not game.get('away_key_players'):
                game['away_key_players'] = get_key_players_for_team(away_team)
        
        # Return in expected format
        return {
            'games': games_list,
            'count': len(games_list),
            'date': date.today().isoformat()
        }
    except Exception as e:
        print(f"[ERROR] Error getting today's games: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

# Top projections for a game (with confidence fix)
@app.get("/api/games/{game_id}/top-projections")
async def get_top_projections_for_game(game_id: str):
    """
    Get top 2-3 projections for a game (combined from both teams)
    Returns projections with highest confidence ratings
    """
    try:
        # Get today's games
        todays_games_list = nba_service.get_todays_games()
        
        # Find the specific game
        game = None
        for g in todays_games_list:
            if str(g.get('game_id', '')) == game_id or g.get('home_team_name', '') == game_id:
                game = g
                break
        
        if not game:
            raise HTTPException(status_code=404, detail="Game not found")
        
        # Ensure key players are populated
        home_team = game.get('home_team_name', '')
        away_team = game.get('away_team_name', '')
        
        home_players = game.get('home_key_players', [])
        away_players = game.get('away_key_players', [])
        
        # If key players not in game object, fetch them
        if not home_players:
            home_players = get_key_players_for_team(home_team)
        if not away_players:
            away_players = get_key_players_for_team(away_team)
        
        # Take top 3 from each
        home_players = home_players[:3]
        away_players = away_players[:3]
        
        all_players = home_players + away_players
        
        # Fetch projections for all players (quick preview version)
        projections = []
        for player_name in all_players:
            try:
                # Get projection for points (most common)
                player = nba_service.find_player(player_name)
                if not player:
                    print(f"[WARNING] Player not found: {player_name}")
                    continue
                
                # Quick preview: just use recent games average (no full projection calculation)
                recent_games = nba_service.get_player_game_log(player['id'], last_n_games=5)  # Reduced to 5 for speed
                if not recent_games or len(recent_games) < 2:
                    print(f"[WARNING] Not enough recent games for {player_name}")
                    continue
                
                # Calculate projection line (use 85% of average for better moderate confidence)
                points_values = [float(g.get('points', 0) or 0) for g in recent_games if g.get('points')]
                if not points_values:
                    continue
                
                # Sort for percentile calculation
                sorted_points = sorted(points_values)
                avg_points = sum(points_values) / len(points_values)
                
                # Use 85% of average for line (more conservative, better for moderate confidence)
                if len(sorted_points) >= 3:
                    line = round(avg_points * 0.85, 1)  # 15% reduction for better moderate confidence
                else:
                    line = round(avg_points * 0.90, 1)  # 10% reduction if less data
                
                # Calculate confidence based on variance (improved thresholds)
                if len(points_values) >= 3:
                    variance = sum((x - avg_points) ** 2 for x in points_values) / len(points_values)
                    std_dev = variance ** 0.5
                    cv = std_dev / avg_points if avg_points > 0 else 1.0
                    
                    # Adjusted thresholds for better distribution
                    if cv < 0.12:
                        confidence = 'High'
                    elif cv < 0.20:
                        confidence = 'Moderate'  # Expanded range
                    elif cv < 0.30:
                        confidence = 'Moderate'  # Still moderate for moderate variance
                    else:
                        confidence = 'Moderate-Low'
                else:
                    confidence = 'Moderate'
                
                projections.append({
                    'player_name': player_name,
                    'team': 'home' if player_name in home_players else 'away',
                    'stat_type': 'Points',
                    'line': line,
                    'confidence_level': confidence,
                    'player_id': str(player['id'])
                })
                print(f"[OK] Added projection for {player_name}: {line} points ({confidence})")
            except Exception as e:
                print(f"[WARNING] Error getting projection for {player_name}: {e}")
                traceback.print_exc()
                continue
        
        # Sort by confidence (High > Moderate > Low)
        confidence_order = {'Very High': 4, 'High': 3, 'Moderate': 2, 'Moderate-Low': 1, 'Low': 0}
        projections.sort(key=lambda x: confidence_order.get(x['confidence_level'], 0), reverse=True)
        
        # Get top 2-3 from each team + top overall
        home_projections = [p for p in projections if p['team'] == 'home']
        away_projections = [p for p in projections if p['team'] == 'away']
        
        # Top 2-3 from each team
        top_home = home_projections[:3]
        top_away = away_projections[:3]
        
        # Combine and ensure we have best overall
        top_projections = []
        # First add top from each team
        if top_home:
            top_projections.extend(top_home[:2])  # Top 2 from home
        if top_away:
            top_projections.extend(top_away[:2])  # Top 2 from away
        
        # If we have less than 4, add more from overall sorted list
        if len(top_projections) < 4:
            remaining = [p for p in projections if p not in top_projections]
            top_projections.extend(remaining[:4 - len(top_projections)])
        
        # Remove duplicates and limit to top 4-5
        seen = set()
        unique_projections = []
        for p in top_projections:
            key = p['player_name']
            if key not in seen:
                seen.add(key)
                unique_projections.append(p)
        
        # Return top 4-5 projections
        return {
            'game': {
                'game_id': game.get('game_id'),
                'home_team': game.get('home_team_name'),
                'away_team': game.get('away_team_name'),
                'time': game.get('game_time'),
                'date': game.get('game_date')
            },
            'top_projections': unique_projections[:5]  # Top 5 total (2-3 from each team)
        }
    
    except HTTPException:
        raise
    except Exception as e:
        print(f"[ERROR] Error getting top projections: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

# Game roster endpoint (with injury fix)
@app.get("/api/games/{game_id}/roster")
async def get_game_roster(game_id: str):
    """
    Get roster for a game (both teams) with injury status
    """
    try:
        # Get today's games
        todays_games_list = nba_service.get_todays_games()
        
        # Find the specific game
        game = None
        for g in todays_games_list:
            if str(g.get('game_id', '')) == game_id or g.get('home_team_name', '') == game_id:
                game = g
                break
        
        if not game:
            raise HTTPException(status_code=404, detail="Game not found")
        
        home_team_name = game.get('home_team_name', '')
        away_team_name = game.get('away_team_name', '')
        
        # Get key players from both teams (ensure they're populated)
        home_players = game.get('home_key_players', [])
        away_players = game.get('away_key_players', [])
        
        # If key players not in game object, fetch them
        if not home_players:
            print(f"[INFO] Fetching key players for home team: {home_team_name}")
            home_players = get_key_players_for_team(home_team_name)
        if not away_players:
            print(f"[INFO] Fetching key players for away team: {away_team_name}")
            away_players = get_key_players_for_team(away_team_name)
        
        print(f"[INFO] Home players: {len(home_players)}, Away players: {len(away_players)}")
        
        # Get injury status for all players
        roster = {
            'home_team': {
                'team_name': home_team_name,
                'players': []
            },
            'away_team': {
                'team_name': away_team_name,
                'players': []
            }
        }
        
        # Process home players
        print(f"[INFO] Processing {len(home_players)} home players...")
        for player_name in home_players:
            try:
                player = nba_service.find_player(player_name)
                if not player:
                    # Still add player even if not found in NBA API (with minimal info)
                    print(f"[WARNING] Player not found in NBA API: {player_name}, adding with minimal info")
                    roster['home_team']['players'].append({
                        'name': player_name,
                        'id': 'unknown',
                        'position': 'N/A',
                        'injury_status': None
                    })
                    continue
                
                player_id = player.get('id') or player.get('player_id')
                if not player_id:
                    print(f"[WARNING] No ID found for player {player_name}")
                    roster['home_team']['players'].append({
                        'name': player_name,
                        'id': 'unknown',
                        'position': 'N/A',
                        'injury_status': None
                    })
                    continue
                
                # Try to get player info, but don't fail if it doesn't work
                player_info = None
                try:
                    player_info = nba_service.get_player_info(player_id)
                except Exception as e:
                    print(f"[WARNING] Could not get player info for {player_name}: {e}")
                
                # Try to get injury status, but don't fail if it doesn't work
                injury = None
                try:
                    # Use get_player_injury_status instead of check_player_injury
                    injury = injury_service.get_player_injury_status(player_id, player_name)
                except Exception as e:
                    print(f"[WARNING] Could not get injury for {player_name}: {e}")
                
                player_data = {
                    'name': player_name,
                    'id': str(player_id),
                    'position': player_info.get('position', 'N/A') if player_info else 'N/A',
                    'injury_status': injury_service.get_injury_badge(injury) if injury else None
                }
                roster['home_team']['players'].append(player_data)
                print(f"[OK] Added home player: {player_name} ({player_data['position']})")
            except Exception as e:
                print(f"[ERROR] Error processing home player {player_name}: {e}")
                traceback.print_exc()
                # Add player anyway with minimal info
                roster['home_team']['players'].append({
                    'name': player_name,
                    'id': 'error',
                    'position': 'N/A',
                    'injury_status': None
                })
                continue
        
        # Process away players
        print(f"[INFO] Processing {len(away_players)} away players...")
        for player_name in away_players:
            try:
                player = nba_service.find_player(player_name)
                if not player:
                    # Still add player even if not found in NBA API (with minimal info)
                    print(f"[WARNING] Player not found in NBA API: {player_name}, adding with minimal info")
                    roster['away_team']['players'].append({
                        'name': player_name,
                        'id': 'unknown',
                        'position': 'N/A',
                        'injury_status': None
                    })
                    continue
                
                player_id = player.get('id') or player.get('player_id')
                if not player_id:
                    print(f"[WARNING] No ID found for player {player_name}")
                    roster['away_team']['players'].append({
                        'name': player_name,
                        'id': 'unknown',
                        'position': 'N/A',
                        'injury_status': None
                    })
                    continue
                
                # Try to get player info, but don't fail if it doesn't work
                player_info = None
                try:
                    player_info = nba_service.get_player_info(player_id)
                except Exception as e:
                    print(f"[WARNING] Could not get player info for {player_name}: {e}")
                
                # Try to get injury status, but don't fail if it doesn't work
                injury = None
                try:
                    # Use get_player_injury_status instead of check_player_injury
                    injury = injury_service.get_player_injury_status(player_id, player_name)
                except Exception as e:
                    print(f"[WARNING] Could not get injury for {player_name}: {e}")
                
                player_data = {
                    'name': player_name,
                    'id': str(player_id),
                    'position': player_info.get('position', 'N/A') if player_info else 'N/A',
                    'injury_status': injury_service.get_injury_badge(injury) if injury else None
                }
                roster['away_team']['players'].append(player_data)
                print(f"[OK] Added away player: {player_name} ({player_data['position']})")
            except Exception as e:
                print(f"[ERROR] Error processing away player {player_name}: {e}")
                traceback.print_exc()
                # Add player anyway with minimal info
                roster['away_team']['players'].append({
                    'name': player_name,
                    'id': 'error',
                    'position': 'N/A',
                    'injury_status': None
                })
                continue
        
        print(f"[OK] Roster complete: {len(roster['home_team']['players'])} home, {len(roster['away_team']['players'])} away")
        return roster
    
    except HTTPException:
        raise
    except Exception as e:
        print(f"[ERROR] Error getting roster: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

# ML Status endpoint
@app.get("/api/ml/status")
async def get_ml_status():
    """
    Check ML model status and verify it's working
    """
    try:
        status = {
            "is_trained": ml_model.is_trained if ml_model else False,
            "model_type": ml_model.model_type if ml_model else None,
            "has_model": ml_model.model is not None if ml_model else False,
            "feature_count": len(ml_model.feature_names) if ml_model and ml_model.feature_names else 0,
            "train_metrics": ml_model.train_metrics if ml_model and ml_model.is_trained else {},
            "test_metrics": ml_model.test_metrics if ml_model and ml_model.is_trained else {},
            "feature_importance_count": len(ml_model.feature_importance) if ml_model and ml_model.feature_importance else 0
        }
        
        # Check if model file exists
        model_dir = Path("saved_models")
        model_files = list(model_dir.glob("*.pkl")) if model_dir.exists() else []
        status["saved_models"] = [f.name for f in model_files]
        status["has_saved_model"] = len(model_files) > 0
        
        # Test prediction if trained
        if ml_model and ml_model.is_trained:
            try:
                # Create dummy features for testing
                n_features = len(ml_model.feature_names) if ml_model.feature_names else 30
                test_features = np.zeros((1, n_features))
                test_prediction = ml_model.predict(test_features)
                status["test_prediction_works"] = True
                status["test_prediction_sample"] = float(test_prediction[0])
            except Exception as e:
                status["test_prediction_works"] = False
                status["test_prediction_error"] = str(e)
        else:
            status["test_prediction_works"] = False
            status["message"] = "Model not trained. Train model first using /api/ml/train-model"
        
        return status
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error checking ML status: {str(e)}")

# ML Validation endpoint
@app.get("/api/ml/validate")
async def validate_ml_model():
    """
    Comprehensive validation of ML model usage:
    - Checks if model is trained
    - Validates feature extraction
    - Tests prediction pipeline
    - Verifies feature matching
    """
    try:
        validation_results = {
            "model_available": ml_model is not None,
            "model_trained": False,
            "feature_extraction_works": False,
            "prediction_works": False,
            "feature_matching": False,
            "warnings": [],
            "errors": [],
            "recommendations": []
        }
        
        if not ml_model:
            validation_results["errors"].append("ML model not initialized")
            validation_results["recommendations"].append("Initialize ML model in startup")
            return validation_results
        
        # Check if model is trained
        validation_results["model_trained"] = ml_model.is_trained
        if not ml_model.is_trained:
            validation_results["warnings"].append("Model is not trained. ML predictions will not be used.")
            validation_results["recommendations"].append("Train model using /api/ml/train-model")
            validation_results["overall_status"] = "⚠️ Model not trained - cannot validate ML pipeline"
            return validation_results
        
        # Get model's expected features
        model_feature_names = ml_model.feature_names if ml_model.feature_names else []
        validation_results["model_feature_count"] = len(model_feature_names)
        validation_results["model_feature_names"] = model_feature_names[:10]  # First 10 for display
        
        # Test feature extraction with a sample player
        try:
            # Get a sample player for testing
            test_player_name = "Franz Wagner"  # Can be any player
            test_player = nba_service.find_player(test_player_name)
            
            if not test_player:
                validation_results["warnings"].append(f"Could not find test player '{test_player_name}' for feature extraction test")
            else:
                player_id = test_player.get('id')
                player_info = nba_service.get_player_info(player_id)
                recent_games = nba_service.get_player_game_log(player_id, last_n_games=10)
                
                if len(recent_games) < 5:
                    validation_results["warnings"].append("Not enough recent games for feature extraction test")
                else:
                    # Test feature extraction
                    test_features = ml_data_collector.extract_features_for_prediction(
                        game_log=recent_games,
                        player_info=player_info,
                        game_context={
                            'opponent_team_id': 1610612737,  # Sample opponent
                            'is_home_game': True,
                            'pace': 100.0,
                            'opponent_defensive_rating': 110.0,
                            'days_rest': 2,
                            'opponent_rank': 15
                        },
                        injury_status=None,
                        stat_type='points'
                    )
                    
                    if test_features:
                        validation_results["feature_extraction_works"] = True
                        extracted_feature_names = list(test_features.keys())
                        validation_results["extracted_feature_count"] = len(extracted_feature_names)
                        validation_results["extracted_feature_names"] = extracted_feature_names[:10]  # First 10 for display
                        
                        # Remove target columns
                        target_cols = ['actual_points', 'actual_points_over_line']
                        prediction_features = {k: v for k, v in test_features.items() if k not in target_cols}
                        prediction_feature_names = list(prediction_features.keys())
                        
                        # Check feature matching
                        if len(model_feature_names) > 0:
                            if set(prediction_feature_names) == set(model_feature_names):
                                validation_results["feature_matching"] = True
                                validation_results["feature_match_status"] = "✅ Perfect match - all features align"
                            else:
                                missing = set(model_feature_names) - set(prediction_feature_names)
                                extra = set(prediction_feature_names) - set(model_feature_names)
                                
                                if missing:
                                    validation_results["errors"].append(f"Missing features: {list(missing)[:5]}")
                                    validation_results["recommendations"].append("Update feature extraction to include missing features")
                                
                                if extra:
                                    validation_results["warnings"].append(f"Extra features: {list(extra)[:5]}")
                                    validation_results["recommendations"].append("Remove extra features or retrain model with new features")
                                
                                validation_results["feature_match_status"] = f"⚠️ Mismatch: {len(missing)} missing, {len(extra)} extra"
                        else:
                            validation_results["warnings"].append("Model has no feature names stored - cannot validate matching")
                            validation_results["feature_match_status"] = "⚠️ Cannot validate - model missing feature names"
                        
                        # Test prediction with extracted features
                        if validation_results["feature_matching"] or len(model_feature_names) == 0:
                            try:
                                # Reorder features if needed
                                if len(model_feature_names) > 0 and validation_results["feature_matching"]:
                                    ordered_values = np.array([prediction_features[f] for f in model_feature_names])
                                else:
                                    ordered_values = np.array([prediction_features[f] for f in prediction_feature_names])
                                
                                feature_array = ordered_values.reshape(1, -1)
                                test_prediction = ml_model.predict(feature_array)[0]
                                
                                validation_results["prediction_works"] = True
                                validation_results["test_prediction"] = float(test_prediction)
                                validation_results["prediction_status"] = "✅ Prediction successful"
                            except Exception as e:
                                validation_results["errors"].append(f"Prediction failed: {str(e)}")
                                validation_results["prediction_status"] = f"❌ Prediction failed: {str(e)}"
                    else:
                        validation_results["warnings"].append("Feature extraction returned None")
                        
        except Exception as e:
            validation_results["errors"].append(f"Feature extraction test failed: {str(e)}")
            import traceback
            validation_results["traceback"] = traceback.format_exc()
        
        # Overall validation status
        all_passed = (
            validation_results["model_trained"] and
            validation_results["feature_extraction_works"] and
            validation_results["prediction_works"] and
            validation_results["feature_matching"]
        )
        validation_results["overall_status"] = "✅ ML model is working correctly" if all_passed else "⚠️ ML model has issues"
        
        return validation_results
        
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

# Cache for projections (to ensure consistency)
projection_cache = {}  # Key: (player_id, stat_type, game_date), Value: projection data

# Player projection endpoint (main endpoint - full implementation)
@app.get("/api/projections/player/{player_name}")
async def get_player_projection(player_name: str, stat_type: str = "points"):
    """
    Get full projection analysis for a player
    This is the main endpoint that provides comprehensive projection data
    """
    try:
        # Find player
        player = nba_service.find_player(player_name)
        if not player:
            raise HTTPException(status_code=404, detail=f"Player '{player_name}' not found")
        
        player_id = player.get('id') or player.get('player_id')
        if not player_id:
            raise HTTPException(status_code=404, detail=f"Player ID not found for '{player_name}'")
        
        # Normalize stat type
        stat_name_map = {
            "points": "Points",
            "rebounds": "Rebounds",
            "assists": "Assists",
            "steals": "Steals",
            "blocks": "Blocks",
            "threes": "3-Pointers Made"
        }
        stat_name = stat_name_map.get(stat_type.lower(), stat_type.capitalize())
        
        # Get player info first (needed for finding game)
        player_info = nba_service.get_player_info(player_id)
        if not player_info:
            raise HTTPException(status_code=404, detail=f"Player info not found for {player_name}")
        
        # get_player_info returns 'team' as a string (TEAM_NAME), not a nested dict
        player_team = player_info.get('team', '') if isinstance(player_info, dict) else ''
        
        # Get today's games to find player's game
        todays_games_list = nba_service.get_todays_games()
        game = None
        game_date = None
        
        # Normalize team name for matching (handle short names like "Magic" vs "Orlando Magic")
        def normalize_team_name(team_name: str) -> str:
            """Normalize team name for matching"""
            if not team_name:
                return ""
            team_name_lower = team_name.lower()
            # Common team name mappings
            team_mappings = {
                "magic": "orlando magic",
                "lakers": "los angeles lakers",
                "clippers": "los angeles clippers",
                "warriors": "golden state warriors",
                "suns": "phoenix suns",
                "nuggets": "denver nuggets",
                "celtics": "boston celtics",
                "bucks": "milwaukee bucks",
                "76ers": "philadelphia 76ers",
                "sixers": "philadelphia 76ers",
                "knicks": "new york knicks",
                "nets": "brooklyn nets",
                "raptors": "toronto raptors",
                "bulls": "chicago bulls",
                "cavaliers": "cleveland cavaliers",
                "pistons": "detroit pistons",
                "pacers": "indiana pacers",
                "hawks": "atlanta hawks",
                "hornets": "charlotte hornets",
                "heat": "miami heat",
                "wizards": "washington wizards",
                "timberwolves": "minnesota timberwolves",
                "thunder": "oklahoma city thunder",
                "jazz": "utah jazz",
                "mavericks": "dallas mavericks",
                "rockets": "houston rockets",
                "grizzlies": "memphis grizzlies",
                "pelicans": "new orleans pelicans",
                "spurs": "san antonio spurs",
                "kings": "sacramento kings"
            }
            # Check if it's a short name
            if team_name_lower in team_mappings:
                return team_mappings[team_name_lower]
            # Check if it contains the short name
            for short, full in team_mappings.items():
                if short in team_name_lower or team_name_lower in full:
                    return full
            return team_name_lower
        
        player_team_normalized = normalize_team_name(player_team)
        print(f"[DEBUG] Player team: '{player_team}' -> normalized: '{player_team_normalized}'")
        
        for g in todays_games_list:
            # Check if player's team is in this game
            home_team = g.get('home_team_name', '')
            away_team = g.get('away_team_name', '')
            
            # Normalize both team names for comparison
            home_team_normalized = normalize_team_name(home_team)
            away_team_normalized = normalize_team_name(away_team)
            
            print(f"[DEBUG] Checking game: {away_team} @ {home_team}")
            print(f"  Normalized: {away_team_normalized} @ {home_team_normalized}")
            
            # Check for exact match or if player team is contained in game team names
            if player_team_normalized and (
                player_team_normalized == home_team_normalized or 
                player_team_normalized == away_team_normalized or
                player_team.lower() in home_team.lower() or 
                player_team.lower() in away_team.lower() or
                home_team.lower() in player_team_normalized or
                away_team.lower() in player_team_normalized
            ):
                print(f"[DEBUG] ✓ MATCH FOUND! Game: {away_team} @ {home_team}")
                game = g
                # Try to get game date
                game_date_str = g.get('game_date') or g.get('date')
                if game_date_str:
                    try:
                        game_date = datetime.strptime(game_date_str, '%Y-%m-%d').date()
                    except:
                        game_date = date.today()
                else:
                    game_date = date.today()
                break
        
        if not game:
            print(f"[WARNING] No game found for player team '{player_team}' (normalized: '{player_team_normalized}')")
            available_games = [f"{g.get('away_team_name')} @ {g.get('home_team_name')}" for g in todays_games_list]
            print(f"[DEBUG] Available games: {available_games}")
        
        if not game_date:
            game_date = date.today()
        
        # Check cache first (ensure consistency for same player, stat, and date)
        cache_key = (str(player_id), stat_type.lower(), game_date.isoformat())
        if cache_key in projection_cache:
            cached_projection = projection_cache[cache_key]
            print(f"[CACHE] Using cached projection for {player_name} ({stat_type}) on {game_date.isoformat()}: line={cached_projection['projection']['line']}")
            return cached_projection
        
        # Get recent games (use consistent number of games)
        recent_games = nba_service.get_player_game_log(player_id, last_n_games=10)
        if not recent_games or len(recent_games) < 2:
            raise HTTPException(
                status_code=400,
                detail=f"Not enough recent games found for {player_name}. Need at least 2 games."
            )
        
        # Get opponent info
        opponent_team_id = None
        is_home_game = False
        opponent_team_name = 'Unknown'
        if game:
            home_team = game.get('home_team_name', '')
            away_team = game.get('away_team_name', '')
            
            # Use normalized names for comparison
            home_team_normalized = normalize_team_name(home_team)
            away_team_normalized = normalize_team_name(away_team)
            
            if player_team_normalized == home_team_normalized:
                opponent_team_name = away_team
                is_home_game = True
            elif player_team_normalized == away_team_normalized:
                opponent_team_name = home_team
                is_home_game = False
            else:
                # Fallback: check if player_team string is in team names
                if player_team.lower() in home_team.lower():
                    opponent_team_name = away_team
                    is_home_game = True
                elif player_team.lower() in away_team.lower():
                    opponent_team_name = home_team
                    is_home_game = False
            
            # Get opponent team ID from the game object
            # The game already has team IDs
            if opponent_team_name == home_team:
                opponent_team_id = game.get('home_team_id')
            elif opponent_team_name == away_team:
                opponent_team_id = game.get('away_team_id')
            
            # Convert to int if needed
            if opponent_team_id:
                try:
                    opponent_team_id = int(opponent_team_id)
                except (ValueError, TypeError):
                    opponent_team_id = None
        
        # Get injury status
        injury = None
        try:
            injury = injury_service.get_player_injury_status(player_id, player_name)
        except Exception as e:
            print(f"[WARNING] Could not get injury status: {e}")
        
        injury_impact = injury_service.check_injury_impact(player_id, injury) if injury else 0.0
        
        # Calculate days rest
        days_rest = 1  # Default
        if recent_games and len(recent_games) > 0:
            last_game = recent_games[0]
            last_game_date_str = last_game.get('game_date') or last_game.get('date')
            if last_game_date_str:
                try:
                    last_game_date = datetime.strptime(last_game_date_str, '%Y-%m-%d').date()
                    days_rest = (game_date - last_game_date).days
                    if days_rest < 0:
                        days_rest = 1
                    if days_rest > 7:
                        days_rest = 7  # Cap at 7 days
                except:
                    days_rest = 1
        
        # Get team stats (player_team already set above)
        team_stats = nba_service.get_team_stats(player_team)
        projected_pace = team_stats.get('pace', 100.0) if team_stats else 100.0
        
        # Get opponent defensive rating (enhanced with position-specific)
        opponent_def_rating = 110.0  # Default
        position_specific_def = None
        
        if opponent_team_id:
            try:
                # Get position-specific defense (more accurate than overall)
                player_position = player_info.get('position', 'Forward') if player_info else 'Forward'
                position_specific_def = matchup_analyzer.get_position_specific_defense(
                    opponent_team_id=opponent_team_id,
                    position=player_position
                )
                
                if position_specific_def:
                    # Use position-specific rating if available (more accurate)
                    opponent_def_rating = position_specific_def.get('defensive_rating', 110.0)
                    opponent_team_name = game.get('away_team_name') if is_home_game else game.get('home_team_name')
                    print(f"[MATCHUP] Position-specific defense: {player_position} vs {opponent_team_name} = {opponent_def_rating:.1f} (Rank: {position_specific_def.get('rank_vs_position', 15)})")
                else:
                    # Fallback to overall team defensive rating
                    opp_stats = nba_service.get_team_defensive_rating(opponent_team_id)
                    if opp_stats:
                        opponent_def_rating = opp_stats
            except Exception as e:
                print(f"[WARNING] Could not get opponent defensive rating: {e}")
                # Try fallback to overall rating
                try:
                    opp_stats = nba_service.get_team_defensive_rating(opponent_team_id)
                    if opp_stats:
                        opponent_def_rating = opp_stats
                except:
                    pass
        
        # Get matchup history (player performance vs this specific opponent)
        matchup_history = None
        if opponent_team_name and opponent_team_name != 'Unknown':
            try:
                # Get extended game log for matchup history (more games)
                extended_game_log = nba_service.get_player_game_log(player_id, last_n_games=50)
                matchup_history = matchup_analyzer.analyze_vs_opponent(
                    player_id=player_id,
                    opponent_team_name=opponent_team_name,
                    game_log=extended_game_log
                )
                if matchup_history:
                    print(f"[MATCHUP HISTORY] {player_name} vs {opponent_team_name}: {matchup_history.games_played} games, {matchup_history.avg_points:.1f} PPG")
            except Exception as e:
                print(f"[WARNING] Could not get matchup history: {e}")
        
        # Check for key teammate injuries (affects usage rate)
        key_teammate_out = False
        teammates_injured_count = 0
        try:
            from services.team_rosters import get_key_players_for_team
            key_teammates = get_key_players_for_team(player_team)
            
            # Check each teammate for injuries (excluding the current player)
            for teammate_name in key_teammates:
                if teammate_name.lower() == player_name.lower():
                    continue  # Skip self
                
                # Find teammate's player ID
                teammate_info = nba_service.find_player(teammate_name)
                if teammate_info:
                    teammate_id = teammate_info.get('id')
                    if teammate_id:
                        teammate_injury = injury_service.get_player_injury_status(teammate_id, teammate_name)
                        if teammate_injury:
                            injury_status = teammate_injury.get('status', '').lower()
                            # If teammate is out, doubtful, or questionable, they may not play
                            if injury_status in ['out', 'doubtful']:
                                key_teammate_out = True
                                teammates_injured_count += 1
                                print(f"[TEAMMATE INJURY] {teammate_name} is {injury_status.upper()} - may increase usage for {player_name}")
                            elif injury_status == 'questionable':
                                # Questionable teammates have less impact but still count
                                teammates_injured_count += 0.5
            
            if key_teammate_out or teammates_injured_count > 0:
                print(f"[TEAMMATE IMPACT] {teammates_injured_count} key teammate(s) out/questionable - usage boost expected")
        except Exception as e:
            print(f"[WARNING] Could not check teammate injuries: {e}")
        
        # Prepare data for projection engine
        v2_player_stats = {
            'recent_games': recent_games,
            'season_averages': nba_service.calculate_player_averages(recent_games),
            'advanced_stats': nba_service.calculate_advanced_player_stats(recent_games, player_id),
            'matchup_history': matchup_history  # Include matchup history
        }
        
        # Get player age for age curve adjustments
        player_age = None
        if player_info and 'age' in player_info:
            player_age = player_info.get('age')
        
        v2_game_context = {
            'opponent_team_id': opponent_team_id,
            'opponent_team_name': opponent_team_name,
            'opponent_defensive_rating': opponent_def_rating,
            'opponent_def_rating': opponent_def_rating,  # Alias for compatibility
            'position_specific_defense': position_specific_def,  # Include full matchup data
            'projected_pace': projected_pace,
            'home_game': is_home_game,
            'days_rest': days_rest,
            'matchup_history': matchup_history,  # Include in game context too
            'key_teammate_out': key_teammate_out,  # Teammate quality impact
            'teammates_injured_count': teammates_injured_count,  # Number of injured teammates
            'player_age': player_age  # Age for curve adjustments
        }
        
        # Calculate usage-based projection
        usage_projection = projection_engine_v2.calculate_usage_based_projection(
            player_stats=v2_player_stats,
            game_context=v2_game_context,
            stat_type=stat_name.lower()
        )
        
        # Use median as line
        line = round(usage_projection.median, 1)
        print(f"[PROJECTION] Projection: {line} {stat_name.lower()} (Median)")
        print(f"   Floor: {usage_projection.floor:.1f}, Ceiling: {usage_projection.ceiling:.1f}")
        
        # Calculate probability using projection engine V2 with calibration
        probability, confidence_text = projection_engine_v2.calculate_probability_from_projection(
            projection=usage_projection,
            line=line,
            calibration_service=calibration_service
        )
        
        # Adjust probability based on injury (affects variance, already handled in minutes)
        if injury_impact > 0:
            # Small adjustment for injury (already accounted in minutes)
            probability = probability * (1 - injury_impact * 0.3)  # 30% of impact on probability
            print(f"[WARNING] Injury impact: {injury_impact*30:.0f}% reduction in probability")
        
        # Round to 1 decimal place for clean display
        probability = round(probability, 1)
        print(f"[PROB] Probability: {probability}%")
        
        # Convert variance factors to factors list for display
        factors = []
        try:
            for vf in usage_projection.variance_factors:
                # Handle both dict and object types
                if isinstance(vf, dict):
                    factors.append({
                        "type": vf.get('type', vf.get('name', 'Unknown')),
                        "impact": vf.get('variance_impact', 1.0) - 1.0,  # Convert to impact (-0.2 to +0.2)
                        "description": vf.get('description', ''),
                        "icon": str(vf.get('type', 'unknown')).lower()
                    })
                else:
                    # Handle object type
                    factor_type = getattr(vf, 'type', getattr(vf, 'name', 'Unknown'))
                    if hasattr(factor_type, 'value'):
                        factor_type = factor_type.value
                    factors.append({
                        "type": factor_type,
                        "impact": getattr(vf, 'variance_impact', 1.0) - 1.0,
                        "description": getattr(vf, 'description', ''),
                        "icon": str(factor_type).lower()
                    })
        except Exception as e:
            print(f"[WARNING] Error converting variance factors: {e}")
            factors = []
        
        # Calculate confidence level (enhanced)
        avg_value = v2_player_stats['season_averages'].get(stat_type.lower(), 0)
        consistency_rating = usage_projection.consistency_rating if hasattr(usage_projection, 'consistency_rating') else 'Medium'
        cv = usage_projection.coefficient_of_variation if hasattr(usage_projection, 'coefficient_of_variation') else 0.25
        
        # Enhanced confidence calculation
        if probability >= 75 and cv < 0.15 and len(recent_games) >= 5:
            confidence_level = 'Very High'
        elif probability >= 65 and cv < 0.20 and len(recent_games) >= 4:
            confidence_level = 'High'
        elif probability >= 50 and cv < 0.30:
            confidence_level = 'Moderate'
        elif probability >= 35:
            confidence_level = 'Moderate-Low'
        else:
            confidence_level = 'Low'
        
        # Get emotional state
        # Extract points from recent games for emotion analysis
        recent_points = [float(g.get('points', 0) or 0) for g in recent_games[:5] if g.get('points')]
        emotional_state = emotional_analytics.analyze_player_emotion(
            recent_performance=recent_points,
            game_context={
                'opponent': opponent_team_name if game else 'Unknown',
                'home': is_home_game,
                'rest_days': days_rest
            }
        )
        
        # Get matchup analysis
        matchup_analysis = None
        if opponent_team_id:
            try:
                position = player_info.get('position', '')
                matchup_analysis = matchup_analyzer.get_position_specific_defense(
                    opponent_team_id=opponent_team_id,
                    position=position
                )
            except Exception as e:
                print(f"[WARNING] Error getting matchup analysis: {e}")
        
        # Prepare formula breakdown
        formula_breakdown_data = {
            "median": round(usage_projection.median, 1),
            "floor": round(usage_projection.floor, 1),
            "ceiling": round(usage_projection.ceiling, 1),
            "components": {
                "minutes": round(usage_projection.minutes_projected, 1),
                "pace": round(usage_projection.pace_projected, 1),
                "usage_rate": round(usage_projection.usage_rate, 1),
                "efficiency": round(usage_projection.efficiency, 2)
            },
            "variance": {
                "std_dev": round(usage_projection.std_dev, 1) if hasattr(usage_projection, 'std_dev') else 0,
                "consistency_rating": usage_projection.consistency_rating if hasattr(usage_projection, 'consistency_rating') else 'Medium',
                "coefficient_of_variation": round(usage_projection.coefficient_of_variation, 3) if hasattr(usage_projection, 'coefficient_of_variation') else 0
            },
            "confidence_interval": {
                "low": round(usage_projection.confidence_interval[0], 1) if hasattr(usage_projection, 'confidence_interval') and usage_projection.confidence_interval else round(usage_projection.floor, 1),
                "high": round(usage_projection.confidence_interval[1], 1) if hasattr(usage_projection, 'confidence_interval') and usage_projection.confidence_interval else round(usage_projection.ceiling, 1)
            },
            "factors": [
                {
                    "name": "Recent Form",
                    "value": round(avg_value, 1),
                    "impact": "positive" if avg_value >= line * 0.9 else "neutral"
                },
                {
                    "name": "Pace",
                    "value": round(projected_pace, 1),
                    "impact": "positive" if projected_pace > 100 else "neutral"
                },
                {
                    "name": "Matchup",
                    "value": round(opponent_def_rating, 1),
                    "impact": "positive" if opponent_def_rating > 110 else "neutral"
                },
                {
                    "name": "Days Rest",
                    "value": days_rest,
                    "impact": "positive" if days_rest >= 2 else "neutral"
                }
            ]
        }
        
        # Check if ML model is available and trained
        ml_insight = None
        if ml_model and ml_model.is_trained:
            try:
                print(f"[ML] Starting ML prediction for {player_name}...")
                
                # Extract ML features from current projection (use correct method)
                ml_features = ml_data_collector.extract_features_for_prediction(
                    game_log=recent_games,
                    player_info=player_info,
                    game_context={
                        'opponent_team_id': opponent_team_id,
                        'is_home_game': is_home_game,
                        'pace': projected_pace,
                        'opponent_defensive_rating': opponent_def_rating,
                        'days_rest': days_rest,
                        'opponent_rank': matchup_analysis.get('rank', 15) if matchup_analysis else 15
                    },
                    injury_status=injury,
                    stat_type=stat_name.lower()
                )
                
                if ml_features:
                    # Convert to numpy array
                    extracted_feature_names = list(ml_features.keys())
                    extracted_feature_values = np.array([ml_features[f] for f in extracted_feature_names])
                    
                    # VALIDATION: Check if feature names match model's expected features
                    model_feature_names = ml_model.feature_names if ml_model.feature_names else []
                    
                    if len(model_feature_names) > 0:
                        # Check if we have the same number of features
                        if len(extracted_feature_names) != len(model_feature_names):
                            print(f"[ML WARNING] Feature count mismatch: extracted {len(extracted_feature_names)}, model expects {len(model_feature_names)}")
                        
                        # Remove target columns if present (they shouldn't be in prediction features)
                        target_cols = [f'actual_{stat_name.lower()}', f'actual_{stat_name.lower()}_over_line']
                        prediction_features = {k: v for k, v in ml_features.items() if k not in target_cols}
                        prediction_feature_names = list(prediction_features.keys())
                        prediction_feature_values = np.array([prediction_features[f] for f in prediction_feature_names])
                        
                        # Try to match feature order with model's expected order
                        if set(prediction_feature_names) == set(model_feature_names):
                            # Reorder features to match model's expected order
                            ordered_values = np.array([prediction_features[f] for f in model_feature_names])
                            feature_values = ordered_values
                            print(f"[ML] Features matched! Using {len(feature_values)} features in correct order.")
                        else:
                            # Feature mismatch - use what we have (may cause issues)
                            missing = set(model_feature_names) - set(prediction_feature_names)
                            extra = set(prediction_feature_names) - set(model_feature_names)
                            if missing:
                                print(f"[ML WARNING] Missing features: {missing}")
                            if extra:
                                print(f"[ML WARNING] Extra features: {extra}")
                            feature_values = prediction_feature_values
                    else:
                        # Model doesn't have feature names - use extracted features as-is
                        target_cols = [f'actual_{stat_name.lower()}', f'actual_{stat_name.lower()}_over_line']
                        prediction_features = {k: v for k, v in ml_features.items() if k not in target_cols}
                        prediction_feature_names = list(prediction_features.keys())
                        feature_values = np.array([prediction_features[f] for f in prediction_feature_names])
                        print(f"[ML] Model has no feature names. Using {len(feature_values)} extracted features.")
                    
                    # Validate feature shape
                    if feature_values.shape[0] == 0:
                        print(f"[ML ERROR] No features extracted!")
                        ml_insight = None
                    else:
                        # Reshape for prediction (1 sample, n features)
                        feature_array = feature_values.reshape(1, -1)
                        
                        print(f"[ML] Feature array shape: {feature_array.shape}")
                        print(f"[ML] Making prediction with {len(feature_values)} features...")
                        
                        # Get ML prediction
                        ml_prediction = ml_model.predict(feature_array)[0]
                        traditional_prediction = usage_projection.median
                        
                        print(f"[ML] ML prediction: {ml_prediction:.2f}, Traditional: {traditional_prediction:.2f}, Diff: {ml_prediction - traditional_prediction:.2f}")
                        
                        ml_insight = {
                            "prediction": float(ml_prediction),
                            "traditional": float(traditional_prediction),
                            "difference": float(ml_prediction - traditional_prediction),
                            "explanation": f"ML model predicts {ml_prediction:.1f} vs traditional {traditional_prediction:.1f}",
                            "top_factors": ml_model.get_top_features(feature_array) if hasattr(ml_model, 'get_top_features') else [],
                            "feature_count": len(feature_values),
                            "feature_match": len(model_feature_names) > 0 and set(prediction_feature_names) == set(model_feature_names) if 'prediction_feature_names' in locals() else False
                        }
                else:
                    print(f"[ML WARNING] Could not extract features for {player_name}")
                    ml_insight = None
            except Exception as e:
                print(f"[ML ERROR] ML prediction failed: {e}")
                import traceback
                traceback.print_exc()
                ml_insight = None
        elif ml_model and not ml_model.is_trained:
            print(f"[ML] Model exists but not trained. Skipping ML prediction.")
        else:
            print(f"[ML] No ML model available. Skipping ML prediction.")
        
        # Get external predictions (Pecan, etc.)
        external_predictions = []
        ensemble_insight = None
        ensemble_features = None  # Store ML features for ensemble
        
        # Store ML features if available (for ensemble)
        if ml_insight and 'feature_array' in locals():
            ensemble_features = feature_array
        
        if external_prediction_manager:
            try:
                print(f"[EXTERNAL] Fetching external predictions for {player_name}...")
                game_context_for_external = {
                    "opponent_team": opponent_team_name,
                    "opponent_team_id": opponent_team_id,
                    "is_home_game": is_home_game,
                    "days_rest": days_rest,
                    "pace": projected_pace,
                    "opponent_defensive_rating": opponent_def_rating,
                    "game_date": game_date.isoformat() if game_date else None
                }
                
                external_preds = await external_prediction_manager.get_all_predictions(
                    player_name=player_name,
                    player_id=player_id,
                    stat_type=stat_type.lower(),
                    game_context=game_context_for_external
                )
                
                # Convert ExternalPrediction objects to dicts for ensemble
                for ext_pred in external_preds:
                    if ext_pred.error:
                        print(f"[EXTERNAL] {ext_pred.source}: {ext_pred.error}")
                    else:
                        external_predictions.append({
                            "source": ext_pred.source,
                            "prediction": ext_pred.prediction,
                            "confidence": ext_pred.confidence,
                            "metadata": ext_pred.metadata
                        })
                        print(f"[EXTERNAL] {ext_pred.source}: {ext_pred.prediction:.1f} points (confidence: {ext_pred.confidence or 'N/A'})")
                
                # Use advanced ensemble if we have multiple sources
                if advanced_ensemble and (ml_insight or external_predictions):
                    print(f"[ENSEMBLE] Calculating advanced ensemble prediction...")
                    
                    # Convert external predictions to list format
                    external_list = external_predictions if external_predictions else None
                    
                    # Get ensemble prediction
                    ensemble_result = advanced_ensemble.predict_ensemble(
                        traditional_projection=usage_projection.median,
                        ml_features=ensemble_features,
                        external_predictions=external_list
                    )
                    
                    ensemble_insight = {
                        "ensemble_prediction": ensemble_result["ensemble_prediction"],
                        "breakdown": ensemble_result["breakdown"],
                        "explanation": ensemble_result["explanation"],
                        "traditional": usage_projection.median,
                        "ml": ml_insight.get("prediction") if ml_insight else None,
                        "external_sources": [ext["source"] for ext in external_predictions] if external_predictions else [],
                        "external_avg": ensemble_result["breakdown"].get("external_avg")
                    }
                    
                    print(f"[ENSEMBLE] Final: {ensemble_result['ensemble_prediction']:.1f} points")
                    print(f"         Traditional: {ensemble_result['breakdown']['traditional']:.1f}")
                    if ensemble_result['breakdown'].get('ml'):
                        print(f"         ML: {ensemble_result['breakdown']['ml']:.1f}")
                    if ensemble_result['breakdown'].get('external_avg'):
                        print(f"         External: {ensemble_result['breakdown']['external_avg']:.1f}")
                    
            except Exception as e:
                print(f"[EXTERNAL ERROR] External prediction failed: {e}")
                import traceback
                traceback.print_exc()
        
        # Generate AI explanation
        projection_data = ProjectionData(
            player_name=player['full_name'],
            team=player_team,
            stat_type=stat_name,
            line=line,
            direction="over" if probability >= 50 else "under",
            probability=probability,
            opponent=opponent_team_name if game else 'Unknown',
            factors=factors,
            recent_performance=[float(g.get('points', 0) or 0) for g in recent_games[:5] if g.get('points')],
            formula_breakdown=formula_breakdown_data,
            ml_insight=ml_insight
        )
        
        try:
            explanation = await ai_explanation.generate_explanation(projection_data)
        except Exception as e:
            print(f"[WARNING] AI explanation failed: {e}")
            explanation = None
        
        # Store prediction for accuracy tracking
        from services.prediction_tracker import PredictionRecord
        
        prediction_record = PredictionRecord(
            prediction_uuid=str(uuid4()),
            player_id=str(player_id),
            player_name=player['full_name'],
            game_date=game_date if game_date else date.today(),
            team=player_team,
            opponent_team=opponent_team_name if game else 'Unknown',
            is_home_game=is_home_game,
            stat_type=stat_name.lower(),
            predicted_line=line,
            probability=probability,
            direction="over" if probability >= 50 else "under",
            confidence_level=confidence_level,
            floor_value=usage_projection.floor,
            ceiling_value=usage_projection.ceiling,
            std_deviation=usage_projection.std_dev if hasattr(usage_projection, 'std_dev') else None,
            player_usage_rate=v2_player_stats['advanced_stats'].get('usage_rate', 0),
            player_true_shooting_pct=v2_player_stats['advanced_stats'].get('true_shooting_percentage', 0),
            player_avg_minutes=v2_player_stats['season_averages'].get('mpg', 0),
            game_pace=projected_pace,
            opponent_defensive_rating=opponent_def_rating,
            model_version='v2.0',
            factors_used={'factors': factors},
            prediction_date=date.today(),
            created_at=datetime.now()
        )
        
        prediction_uuid = prediction_tracker.store_prediction(prediction_record)
        
        # Build response
        # player_team already set earlier in the function
        opponent_team_name = game.get('away_team_name') if is_home_game else game.get('home_team_name') if game else 'Unknown'
        
        return {
            "player": {
                "id": str(player_id),
                "full_name": player['full_name'],
                "team": player_team,
                "position": player_info.get('position', 'N/A') if player_info else 'N/A',
                "image": player_info.get('image_url') if player_info else None
            },
            "projection": {
                "stat_type": stat_name,
                "line": line,
                "probability": probability,
                "direction": "over" if probability >= 50 else "under",
                "confidence_level": confidence_level,
                "floor": round(usage_projection.floor, 1),
                "ceiling": round(usage_projection.ceiling, 1),
                "formula_breakdown": formula_breakdown_data
            },
            "game": {
                "opponent": f"{'vs' if is_home_game else '@'} {opponent_team_name}" if opponent_team_name != 'Unknown' else 'Unknown',
                "time": (game.get('game_time') if game and game.get('game_time') else 'TBD') if game else 'TBD',
                "location": "Home" if is_home_game else "Away"
            },
            "game_context": {
                "opponent": f"{'vs' if is_home_game else '@'} {opponent_team_name}" if opponent_team_name != 'Unknown' else 'Unknown',
                "home_game": is_home_game,
                "time": (game.get('game_time') if game and game.get('game_time') else 'TBD') if game else 'TBD',
                "date": game_date.isoformat() if game_date else None,
                "location": "Home" if is_home_game else "Away"
            },
            "prediction_uuid": prediction_uuid,
            "factors": [
                {
                    "type": factor.get("type", "Unknown"),
                    "impact": factor.get("impact", 0),
                    "description": factor.get("description", ""),
                    "icon": factor.get("icon", "unknown")
                }
                for factor in factors
            ],
            "emotional_state": {
                "overall_state": emotional_state.overall_state,
                "confidence": emotional_state.confidence,
                "focus": emotional_state.focus,
                "pressure": emotional_state.pressure,
                "energy": emotional_state.energy,
                "description": emotional_state.description,
                "icon": emotional_analytics.get_emotion_icon(emotional_state.overall_state),
                "color": emotional_analytics.get_emotion_color(emotional_state.overall_state)
            },
            "injury_status": injury_service.get_injury_badge(injury) if injury else None,
            "ml_insight": ml_insight,  # Include ML insight if available
            "external_predictions": external_predictions if external_predictions else None,  # External predictions
            "ensemble_insight": ensemble_insight,  # Advanced ensemble result
            "explanation": explanation if explanation else {
                "summary": f"{player['full_name']} has a {probability}% probability of exceeding {line} {stat_name.lower()} based on recent performance and game context.",
                "detailed": f"This analysis considers multiple factors including recent form, matchup quality, and rest conditions.",
                "key_points": [
                    f"Recent average: {round(avg_value, 1)} {stat_name.lower()}",
                    f"Confidence level: {probability}% probability",
                    f"Emotional state: {emotional_state.overall_state}"
                ]
            },
            "formula_breakdown": formula_breakdown_data
        }
        
        # Cache the projection (for consistency on same day)
        cache_key = (str(player_id), stat_type.lower(), game_date.isoformat())
        projection_cache[cache_key] = response_data
        print(f"[CACHE] Cached projection for {player_name} ({stat_type}) on {game_date.isoformat()}: line={line}")
        
        return response_data
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"[ERROR] Error in player projection: {str(e)}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

# Run server
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
