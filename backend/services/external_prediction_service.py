"""
External Prediction Service Interface
Supports integration with external prediction APIs (Pecan, sports analytics APIs, etc.)
"""

from abc import ABC, abstractmethod
from typing import Dict, Optional, List
from dataclasses import dataclass
import requests
import os
from dotenv import load_dotenv

load_dotenv()


@dataclass
class ExternalPrediction:
    """Prediction from external source"""
    source: str  # e.g., "pecan", "betting_api", "sports_analytics"
    prediction: float
    confidence: Optional[float] = None  # 0-1
    metadata: Optional[Dict] = None  # Additional info (model type, features used, etc.)
    error: Optional[str] = None


class BaseExternalPredictionService(ABC):
    """Base class for external prediction services"""
    
    def __init__(self, api_key: Optional[str] = None, enabled: bool = True):
        self.api_key = api_key or os.getenv(self.get_api_key_name())
        self.enabled = enabled and bool(self.api_key)
        self.service_name = self.__class__.__name__.replace("Service", "").lower()
    
    @abstractmethod
    def get_api_key_name(self) -> str:
        """Return the environment variable name for API key"""
        pass
    
    @abstractmethod
    async def get_prediction(
        self,
        player_name: str,
        player_id: Optional[int],
        stat_type: str,
        game_context: Dict
    ) -> ExternalPrediction:
        """
        Get prediction from external service
        
        Args:
            player_name: Player name
            player_id: NBA player ID (if available)
            stat_type: "points", "rebounds", "assists"
            game_context: Game context dict (opponent, date, etc.)
            
        Returns:
            ExternalPrediction object
        """
        pass
    
    def is_available(self) -> bool:
        """Check if service is available (has API key)"""
        return self.enabled


class PecanPredictionService(BaseExternalPredictionService):
    """
    Pecan AI Platform Integration
    
    Note: This is a stub implementation. Actual API endpoints and authentication
    would need to be configured based on Pecan's API documentation.
    """
    
    def get_api_key_name(self) -> str:
        return "PECAN_API_KEY"
    
    async def get_prediction(
        self,
        player_name: str,
        player_id: Optional[int],
        stat_type: str,
        game_context: Dict
    ) -> ExternalPrediction:
        """
        Get prediction from Pecan platform
        
        Pecan API would typically require:
        - Player identifier
        - Stat type
        - Game context features
        """
        if not self.is_available():
            return ExternalPrediction(
                source="pecan",
                prediction=0.0,
                error="Pecan API key not configured"
            )
        
        try:
            # TODO: Implement actual Pecan API call
            # Example structure:
            # response = requests.post(
            #     "https://api.pecan.ai/v1/predictions",
            #     headers={"Authorization": f"Bearer {self.api_key}"},
            #     json={
            #         "player_id": player_id,
            #         "stat_type": stat_type,
            #         "features": self._extract_features(game_context)
            #     }
            # )
            # return ExternalPrediction(
            #     source="pecan",
            #     prediction=response.json()["prediction"],
            #     confidence=response.json().get("confidence", 0.5),
            #     metadata=response.json().get("metadata", {})
            # )
            
            # For now, return a placeholder
            return ExternalPrediction(
                source="pecan",
                prediction=0.0,
                error="Pecan API integration not yet implemented. Requires API documentation."
            )
            
        except Exception as e:
            return ExternalPrediction(
                source="pecan",
                prediction=0.0,
                error=f"Pecan API error: {str(e)}"
            )
    
    def _extract_features(self, game_context: Dict) -> Dict:
        """Extract features for Pecan API"""
        return {
            "opponent_team": game_context.get("opponent_team"),
            "is_home": game_context.get("is_home_game", False),
            "days_rest": game_context.get("days_rest", 2),
            "pace": game_context.get("pace", 100.0),
            "opponent_def_rating": game_context.get("opponent_defensive_rating", 110.0)
        }


class SportsAnalyticsPredictionService(BaseExternalPredictionService):
    """
    Generic Sports Analytics API Integration
    
    This can be adapted for various sports analytics APIs
    (e.g., ESPN Stats API, SportsReference, etc.)
    """
    
    def get_api_key_name(self) -> str:
        return "SPORTS_ANALYTICS_API_KEY"
    
    async def get_prediction(
        self,
        player_name: str,
        player_id: Optional[int],
        stat_type: str,
        game_context: Dict
    ) -> ExternalPrediction:
        """Get prediction from sports analytics API"""
        if not self.is_available():
            return ExternalPrediction(
                source="sports_analytics",
                prediction=0.0,
                error="Sports Analytics API key not configured"
            )
        
        try:
            # TODO: Implement actual API call
            # This would vary based on the specific API being used
            
            return ExternalPrediction(
                source="sports_analytics",
                prediction=0.0,
                error="Sports Analytics API integration not yet implemented"
            )
            
        except Exception as e:
            return ExternalPrediction(
                source="sports_analytics",
                prediction=0.0,
                error=f"Sports Analytics API error: {str(e)}"
            )


class BettingOddsPredictionService(BaseExternalPredictionService):
    """
    Betting Odds API Integration
    
    Uses betting odds as a proxy for predictions (market consensus)
    APIs like The Odds API, SportsDataIO, etc.
    """
    
    def get_api_key_name(self) -> str:
        return "BETTING_ODDS_API_KEY"
    
    async def get_prediction(
        self,
        player_name: str,
        player_id: Optional[int],
        stat_type: str,
        game_context: Dict
    ) -> ExternalPrediction:
        """Get prediction from betting odds (market consensus)"""
        if not self.is_available():
            return ExternalPrediction(
                source="betting_odds",
                prediction=0.0,
                error="Betting Odds API key not configured"
            )
        
        try:
            # TODO: Implement actual betting odds API call
            # Many betting APIs provide player prop lines which can be used
            # as market-implied predictions
            
            return ExternalPrediction(
                source="betting_odds",
                prediction=0.0,
                error="Betting Odds API integration not yet implemented"
            )
            
        except Exception as e:
            return ExternalPrediction(
                source="betting_odds",
                prediction=0.0,
                error=f"Betting Odds API error: {str(e)}"
            )


class ExternalPredictionManager:
    """
    Manages multiple external prediction services
    """
    
    def __init__(self):
        self.services: List[BaseExternalPredictionService] = [
            PecanPredictionService(),
            SportsAnalyticsPredictionService(),
            BettingOddsPredictionService()
        ]
    
    async def get_all_predictions(
        self,
        player_name: str,
        player_id: Optional[int],
        stat_type: str,
        game_context: Dict
    ) -> List[ExternalPrediction]:
        """
        Get predictions from all available external services
        
        Returns:
            List of ExternalPrediction objects (may include errors)
        """
        predictions = []
        
        for service in self.services:
            if service.is_available():
                try:
                    pred = await service.get_prediction(
                        player_name=player_name,
                        player_id=player_id,
                        stat_type=stat_type,
                        game_context=game_context
                    )
                    predictions.append(pred)
                except Exception as e:
                    predictions.append(ExternalPrediction(
                        source=service.service_name,
                        prediction=0.0,
                        error=f"Service error: {str(e)}"
                    ))
        
        return predictions
    
    def get_available_services(self) -> List[str]:
        """Get list of available service names"""
        return [s.service_name for s in self.services if s.is_available()]
    
    def add_service(self, service: BaseExternalPredictionService):
        """Add a custom external prediction service"""
        self.services.append(service)

