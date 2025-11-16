"""
Projections API Routes
"""

from fastapi import APIRouter, HTTPException
from typing import List
from datetime import datetime
import sys
sys.path.append('..')

from services.nba_data import NBADataService
from services.probability_engine import (
    ProbabilityEngine, 
    StatType, 
    PlayerStats, 
    GameContext
)

router = APIRouter()

nba_service = NBADataService()
prob_engine = ProbabilityEngine()

@router.get("/sample")
async def get_sample_projection():
    """
    Get a sample projection for demonstration
    """
    return {
        "player": {
            "id": "2544",
            "name": "LeBron James",
            "team": "Lakers",
            "position": "SF",
            "image": None
        },
        "projection": {
            "stat_type": "Points",
            "line": 27.5,
            "probability": 78.0,
            "direction": "over",
            "confidence": "High"
        },
        "factors": [
            {
                "type": "Pace",
                "impact": 0.65,
                "description": "Very fast pace (104.5 possessions) creates extra opportunities",
                "icon": "pace"
            },
            {
                "type": "Matchup",
                "impact": 0.75,
                "description": "Opponent ranks #28 vs position - very favorable matchup",
                "icon": "matchup"
            },
            {
                "type": "Rest",
                "impact": 0.20,
                "description": "3 days rest - well-rested and fresh",
                "icon": "fatigue"
            }
        ],
        "explanation": {
            "summary": "LeBron has excellent conditions for a high-scoring game tonight.",
            "details": "The Lakers are expected to play at one of their fastest paces of the season against a team that ranks 28th in defensive efficiency against forwards. LeBron has averaged 31.2 points in his last 5 games when playing on 3+ days rest.",
            "key_points": [
                "Lakers projected to play at 104.5 pace (season high)",
                "Opponent allows 118.3 points per 100 possessions vs forwards",
                "LeBron shooting 54% from the field over last 10 games",
                "Home court advantage with crowd energy expected"
            ]
        },
        "game": {
            "opponent": "Trail Blazers",
            "time": "10:00 PM ET",
            "location": "Crypto.com Arena"
        }
    }

@router.get("/today")
async def get_todays_projections():
    """
    Get all projections for today's games
    """
    try:
        # Get today's games
        games = nba_service.get_todays_games()
        
        if not games:
            return {
                "message": "No games scheduled for today",
                "projections": []
            }
        
        return {
            "message": f"Found {len(games)} games today",
            "games": games,
            "projections": []  # Will add real projections later
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/player/{player_name}")
async def get_player_projection(player_name: str):
    """
    Get projection for a specific player
    """
    try:
        # Find player
        player = nba_service.find_player(player_name)
        
        if not player:
            raise HTTPException(status_code=404, detail=f"Player '{player_name}' not found")
        
        # Get recent stats
        recent_games = nba_service.get_player_game_log(player['id'], last_n_games=10)
        
        if not recent_games:
            raise HTTPException(status_code=404, detail="No recent game data available")
        
        # Calculate averages
        averages = nba_service.calculate_player_averages(recent_games)
        
        # Create sample projection (simplified)
        player_stats = PlayerStats(
            ppg=averages['ppg'],
            apg=averages['apg'],
            rpg=averages['rpg'],
            recent_games=[g['points'] for g in recent_games],
            season_avg=averages['ppg']
        )
        
        game_context = GameContext(
            pace_projected=102.0,  # Default pace
            days_rest=2,
            home_game=True,
            opponent_defensive_rating=112.0,
            opponent_rank_vs_position=15
        )
        
        # Calculate probability
        line = averages['ppg']
        probability, factors = prob_engine.calculate_probability(
            stat_type=StatType.POINTS,
            line=line,
            player_stats=player_stats,
            game_context=game_context
        )
        
        return {
            "player": {
                "id": str(player['id']),
                "name": player['full_name'],
                "team": "NBA",  # Would need to fetch from player info
                "position": "N/A"
            },
            "projection": {
                "stat_type": "Points",
                "line": round(line, 1),
                "probability": probability,
                "direction": "over",
                "confidence": "Moderate" if probability < 70 else "High"
            },
            "recent_performance": {
                "ppg": round(averages['ppg'], 1),
                "apg": round(averages['apg'], 1),
                "rpg": round(averages['rpg'], 1),
                "last_5_games": [g['points'] for g in recent_games[:5]]
            },
            "factors": [
                {
                    "type": factor.type.value,
                    "impact": factor.impact,
                    "description": factor.description,
                    "icon": factor.type.value
                }
                for factor in factors
            ]
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
