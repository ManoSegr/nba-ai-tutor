"""
Emotional Analytics Service
Analyzes emotional context and game pulse for basketball games
"""

from typing import Dict, List, Optional
from dataclasses import dataclass
from datetime import datetime
import numpy as np

@dataclass
class EmotionalState:
    """Represents a player's emotional state"""
    confidence: float  # 0-100
    focus: float  # 0-100
    pressure: float  # 0-100
    energy: float  # 0-100
    overall_state: str  # "focused", "nervous", "confident", "frustrated", "relaxed", "competitive"
    description: str = ""  # Description of the emotional state

@dataclass
class GamePulse:
    """Represents the emotional pulse of a game"""
    timestamp: datetime
    intensity: float  # 0-100
    momentum_shift: float  # -100 to 100 (negative = favoring away team)
    pressure_level: float  # 0-100
    excitement: float  # 0-100

class EmotionalAnalytics:
    """
    Analyzes emotional context for players and games
    Uses statistical indicators to infer emotional states
    """
    
    def analyze_player_emotion(
        self,
        recent_performance: List[float],
        game_context: Dict,
        current_game_stats: Optional[Dict] = None
    ) -> EmotionalState:
        """
        Analyze a player's emotional state based on context
        
        Args:
            recent_performance: Recent stat values (last 5-10 games)
            game_context: Context like rest, home/away, matchup difficulty
            current_game_stats: Real-time stats if game is in progress
        """
        
        # Calculate confidence based on recent performance
        if len(recent_performance) >= 3:
            recent_avg = np.mean(recent_performance[-3:])
            overall_avg = np.mean(recent_performance)
            confidence = min(100, 50 + ((recent_avg - overall_avg) / overall_avg * 50))
        else:
            confidence = 50
        
        # Calculate focus based on consistency
        if len(recent_performance) >= 5:
            std = np.std(recent_performance)
            avg = np.mean(recent_performance)
            cv = std / avg if avg > 0 else 1.0
            focus = max(0, 100 - (cv * 100))  # Lower variance = higher focus
        else:
            focus = 60
        
        # Calculate pressure
        pressure = 30  # Baseline
        if game_context.get('days_rest', 2) == 0:  # Back-to-back
            pressure += 20
        if not game_context.get('home_game', True):
            pressure += 15
        if game_context.get('opponent_rank', 15) < 10:  # Tough opponent
            pressure += 15
        if current_game_stats:
            # If player is struggling in current game, pressure increases
            recent_avg = np.mean(recent_performance[-5:])
            if current_game_stats.get('current', 0) < recent_avg * 0.7:
                pressure += 25
        
        pressure = min(100, pressure)
        
        # Calculate energy based on rest and recent workload
        energy = 70  # Baseline
        if game_context.get('days_rest', 2) >= 3:
            energy += 20
        elif game_context.get('days_rest', 2) == 0:
            energy -= 30
        energy = max(0, min(100, energy))
        
        # Determine overall state
        overall_state = self._determine_emotional_state(confidence, focus, pressure)
        description = self.get_emotion_description(overall_state)
        
        return EmotionalState(
            confidence=round(confidence, 1),
            focus=round(focus, 1),
            pressure=round(pressure, 1),
            energy=round(energy, 1),
            overall_state=overall_state,
            description=description
        )
    
    def _determine_emotional_state(
        self,
        confidence: float,
        focus: float,
        pressure: float
    ) -> str:
        """Determine the overall emotional state label with nuanced analysis"""
        
        # Confident: High confidence + high focus + manageable pressure
        if confidence > 70 and focus > 70 and pressure < 50:
            return "confident"
        # Focused: Good focus and confidence, manageable conditions
        elif confidence > 60 and focus > 65 and pressure < 60:
            return "focused"
        # Nervous: High pressure overwhelming confidence and focus
        elif pressure > 70 and (confidence < 50 or focus < 50):
            return "nervous"
        # Frustrated: Low confidence or focus indicates struggles
        elif confidence < 40 or focus < 40:
            return "frustrated"
        # Relaxed: Low pressure with decent confidence - comfortable situation
        elif pressure < 40 and confidence > 55:
            return "relaxed"
        # Competitive: High pressure but also high confidence - clutch situation
        elif pressure > 60 and confidence > 65:
            return "competitive"
        # Default: Balanced state
        else:
            return "focused"
    
    def generate_game_pulse(
        self,
        score_history: List[Dict],
        game_clock: str,
        momentum_indicators: Dict
    ) -> List[GamePulse]:
        """
        Generate a pulse graph showing emotional waves of a game
        
        Args:
            score_history: List of score snapshots with timestamps
            game_clock: Current game clock
            momentum_indicators: Indicators like runs, timeouts, etc.
        """
        
        pulses = []
        
        # Calculate intensity, momentum, pressure, excitement at each point
        for i, snapshot in enumerate(score_history):
            home_score = snapshot.get('home_score', 0)
            away_score = snapshot.get('away_score', 0)
            quarter = snapshot.get('quarter', 1)
            
            # Intensity: based on score differential and quarter
            score_diff = abs(home_score - away_score)
            intensity = min(100, score_diff * 2)
            if quarter >= 4:
                intensity += 20  # Higher intensity in late game
            
            # Momentum shift: positive favors home, negative favors away
            if i > 0:
                prev_diff = score_history[i-1].get('home_score', 0) - score_history[i-1].get('away_score', 0)
                curr_diff = home_score - away_score
                momentum_change = (curr_diff - prev_diff) * 10
                momentum_shift = max(-100, min(100, momentum_change))
            else:
                momentum_shift = 0
            
            # Pressure: increases as game gets closer and later
            pressure = 30
            if quarter >= 4:
                pressure += 40
            if score_diff < 5:
                pressure += 30
            
            # Excitement: combination of intensity and momentum changes
            excitement = (intensity + abs(momentum_shift)) / 2
            
            pulses.append(GamePulse(
                timestamp=snapshot.get('timestamp', datetime.now()),
                intensity=round(intensity, 1),
                momentum_shift=round(momentum_shift, 1),
                pressure_level=round(pressure, 1),
                excitement=round(excitement, 1)
            ))
        
        return pulses
    
    def get_emotion_icon(self, state: str) -> str:
        """Get emoji icon for emotional state"""
        icons = {
            "confident": "🔥",
            "focused": "🎯",
            "nervous": "😰",
            "frustrated": "😤",
            "relaxed": "😌",
            "competitive": "⚡"
        }
        return icons.get(state, "😐")
    
    def get_emotion_color(self, state: str) -> str:
        """Get color for emotional state"""
        colors = {
            "confident": "#10B981",  # green
            "focused": "#3B82F6",    # blue
            "nervous": "#F59E0B",    # amber
            "frustrated": "#EF4444", # red
            "relaxed": "#8B5CF6",    # purple
            "competitive": "#F59E0B" # amber/orange
        }
        return colors.get(state, "#6B7280")
    
    def get_emotion_description(self, state: str) -> str:
        """Get a description of what this emotional state means"""
        descriptions = {
            "confident": "Player is in peak form with high confidence and sharp focus. Optimal conditions for strong performance.",
            "focused": "Player is locked in and ready. Good mental state with clear focus on the game ahead.",
            "nervous": "High-pressure situation may impact performance. Player dealing with challenging circumstances.",
            "frustrated": "Player may be struggling recently or facing adversity. Lower confidence suggests difficult conditions.",
            "relaxed": "Comfortable situation with low pressure. Player can play freely without excessive stress.",
            "competitive": "High-stakes situation but player has the confidence to perform. Clutch-time mentality."
        }
        return descriptions.get(state, "Balanced emotional state.")


# Example usage
if __name__ == "__main__":
    analytics = EmotionalAnalytics()
    
    # Example: Analyze LeBron's emotional state
    recent_points = [28, 31, 24, 29, 27, 32, 26, 30]
    context = {
        'days_rest': 3,
        'home_game': True,
        'opponent_rank': 28
    }
    
    emotion = analytics.analyze_player_emotion(recent_points, context)
    
    print(f"Emotional State: {emotion.overall_state}")
    print(f"Confidence: {emotion.confidence}%")
    print(f"Focus: {emotion.focus}%")
    print(f"Pressure: {emotion.pressure}%")
    print(f"Energy: {emotion.energy}%")
    print(f"Icon: {analytics.get_emotion_icon(emotion.overall_state)}")

