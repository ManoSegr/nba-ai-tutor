"""
Basketball Concepts Library
Educational definitions and explanations of basketball analytics concepts
"""

from typing import Dict, List
from enum import Enum

class ConceptCategory(Enum):
    PACE = "Pace & Tempo"
    MATCHUP = "Matchups & Defense"
    FATIGUE = "Rest & Recovery"
    FORM = "Recent Performance"
    ADVANCED = "Advanced Analytics"

class BasketballConcept:
    """Represents a basketball analytics concept"""
    
    def __init__(
        self,
        name: str,
        category: ConceptCategory,
        description: str,
        explanation: str,
        examples: List[str],
        difficulty: int = 3  # 1-5
    ):
        self.name = name
        self.category = category
        self.description = description
        self.explanation = explanation
        self.examples = examples
        self.difficulty = difficulty

CONCEPTS_LIBRARY: Dict[str, BasketballConcept] = {
    "pace_advantage": BasketballConcept(
        name="Pace Advantage",
        category=ConceptCategory.PACE,
        description="How playing speed affects player statistics",
        explanation="""Pace measures possessions per game. Faster pace means more scoring opportunities 
        because there are more possessions. If a game is projected at 105 pace (fast) vs league average of 100, 
        that's 5 extra possessions per team - roughly 4-5 more shot attempts. This creates a 10-15% boost 
        in scoring opportunities for players.""",
        examples=[
            "A game with 108 pace vs 95 pace means 13 more possessions - that's ~10 more shots for star players",
            "Fast-paced teams like the Warriors create more assist opportunities due to transition play",
            "Rebounds increase in fast-paced games because more shots = more rebound chances"
        ],
        difficulty=2
    ),
    
    "defensive_matchup": BasketballConcept(
        name="Defensive Matchup",
        category=ConceptCategory.MATCHUP,
        description="How opponent defense impacts individual player performance",
        explanation="""Teams have different defensive strengths and weaknesses. Some teams struggle against 
        certain positions or play styles. For example, a team ranking #28 against forwards means they allow 
        the 3rd most points to forwards - this is highly favorable for a scoring forward. Matchup analysis 
        looks at opponent defensive ratings by position and playing style.""",
        examples=[
            "A center facing a team that's weak against post players (rank #25+) has a matchup advantage",
            "Point guards benefit when facing teams with poor perimeter defense",
            "Three-point shooters thrive against teams that don't defend the arc well"
        ],
        difficulty=2
    ),
    
    "rest_impact": BasketballConcept(
        name="Rest Impact",
        category=ConceptCategory.FATIGUE,
        description="How days of rest affect player performance",
        explanation="""NBA players perform better with adequate rest. Back-to-back games (0 days rest) 
        typically result in 5-10% reduction in performance. Players with 2+ days rest often perform above 
        their season averages. The optimal rest is 2-3 days - enough to recover but not too much to lose 
        rhythm. Research shows 3+ days rest can actually slightly decrease performance due to rust.""",
        examples=[
            "Players on back-to-back games average 8% fewer points than their season average",
            "Stars with 2+ days rest often exceed their season averages by 5-8%",
            "Playoff games show reduced rest impact as players push through fatigue"
        ],
        difficulty=1
    ),
    
    "hot_streak": BasketballConcept(
        name="Hot Streak / Recent Form",
        category=ConceptCategory.FORM,
        description="How recent performance predicts future performance",
        explanation="""Recent performance (last 5-10 games) is often a better predictor than season average 
        because it reflects current form, health, and role changes. A player averaging 28 PPG in last 5 games 
        vs 24 PPG season average suggests they're in peak form. However, extreme hot streaks often regress 
        toward the mean - very hot players sometimes cool off.""",
        examples=[
            "A player shooting 45% from 3 in last 5 games vs 35% season average is in hot shooting form",
            "Assist totals increasing over last 5 games may indicate increased playmaking role",
            "Rebound numbers can spike if a team's rebounder is injured, increasing opportunity"
        ],
        difficulty=2
    ),
    
    "home_court_advantage": BasketballConcept(
        name="Home Court Advantage",
        category=ConceptCategory.ADVANCED,
        description="How playing at home affects performance",
        explanation="""Home teams historically win 58-60% of NBA games. This advantage comes from crowd support, 
        familiar court, travel reduction, and referee bias (studies show home teams get slightly more favorable 
        calls). Players typically score 2-3 more points at home. The advantage is stronger for teams with 
        passionate fan bases and decreases in empty arenas.""",
        examples=[
            "Star players often perform better at home - crowd energy boosts confidence",
            "Three-point shooting is typically 1-2% better at home due to familiar sightlines",
            "Home advantage is strongest in close games where crowd support matters most"
        ],
        difficulty=1
    ),
    
    "usage_rate": BasketballConcept(
        name="Usage Rate",
        category=ConceptCategory.ADVANCED,
        description="The percentage of team plays a player uses when on court",
        explanation="""Usage rate measures how often a player ends a possession with a shot, turnover, or 
        free throw attempt. High usage (28%+) means the player is heavily involved in offense. Usage can 
        increase if teammates are injured or if a player's role expands. Higher usage typically means more 
        counting stats (points, assists) but sometimes lower efficiency.""",
        examples=[
            "LeBron James typically has 30%+ usage - he's involved in 30% of possessions when playing",
            "Usage increases when a star player's teammate is out - creating more opportunities",
            "High usage players (30%+) are more reliable for high-scoring games"
        ],
        difficulty=3
    ),
    
    "true_shooting": BasketballConcept(
        name="True Shooting Percentage",
        category=ConceptCategory.ADVANCED,
        description="Advanced efficiency metric accounting for 2s, 3s, and free throws",
        explanation="""True shooting percentage (TS%) measures scoring efficiency by accounting for the 
        different point values of shots. A player who shoots 50% on 3s is more efficient than one who 
        shoots 50% on 2s because 3s are worth more. TS% is calculated as: Points / (2 * (FGA + 0.44 * FTA)). 
        League average is around 57%. Stars often have 60%+ TS%.""",
        examples=[
            "A player with 55% FG% but only 2s has lower TS% than one with 45% FG% but many 3s",
            "Free throw shooting boosts TS% - getting to the line is highly efficient",
            "60%+ TS% indicates elite efficiency - these players are getting high value shots"
        ],
        difficulty=4
    ),
    
    "defensive_rating": BasketballConcept(
        name="Defensive Rating",
        category=ConceptCategory.MATCHUP,
        description="Points allowed per 100 possessions",
        explanation="""Defensive rating measures team defense efficiency. Lower is better. League average is 
        around 112-113. A team with 108 defensive rating is elite defensively. A team with 118 rating is 
        poor defensively. This metric accounts for pace, so it's more accurate than raw points allowed. 
        Teams with 110 or lower defensive rating are tough matchups for offensive players.""",
        examples=[
            "Facing a team with 108 defensive rating (elite) means scoring will be harder",
            "A team with 118 defensive rating (poor) creates favorable conditions for high-scoring games",
            "Defensive rating adjusts for pace - slow teams can have good defense even if they allow fewer total points"
        ],
        difficulty=3
    ),
    
    "efficiency_differential": BasketballConcept(
        name="Efficiency Differential",
        category=ConceptCategory.ADVANCED,
        description="The difference between offensive and defensive efficiency",
        explanation="""Net rating (offensive rating - defensive rating) shows team strength. Positive means 
        you score more than you allow per 100 possessions. Elite teams have +8 or better. Bad teams have 
        negative net ratings. Playing against a team with poor net rating creates more opportunities for 
        offensive stats because you're facing weaker defense and may get more possessions in blowouts.""",
        examples=[
            "Playing the worst defensive team (-5 net rating) creates optimal conditions for big games",
            "Elite defensive teams (+8 net rating) limit opponent opportunities significantly",
            "Net rating correlates with team record - better teams have better net ratings"
        ],
        difficulty=4
    ),
    
    "minutes_distribution": BasketballConcept(
        name="Minutes & Opportunity",
        category=ConceptCategory.ADVANCED,
        description="How playing time affects statistics",
        explanation="""More minutes = more opportunities for stats. A player averaging 35 minutes has more 
        chances than one averaging 25 minutes. However, per-minute production matters too. A player who 
        produces well in 28 minutes might outperform someone with 35 minutes but lower per-minute stats. 
        Minutes can increase if a player is in better shape, teammate injuries, or coach confidence.""",
        examples=[
            "A player's minutes increasing from 28 to 34 MPG suggests more opportunities ahead",
            "Per-minute stats (per 36 minutes) help compare players with different playing time",
            "Foul trouble can limit minutes - players who avoid fouls stay on court longer"
        ],
        difficulty=2
    ),
}

def get_concept(concept_key: str) -> BasketballConcept | None:
    """Get a concept by key"""
    return CONCEPTS_LIBRARY.get(concept_key)

def get_concepts_by_category(category: ConceptCategory) -> List[BasketballConcept]:
    """Get all concepts in a category"""
    return [c for c in CONCEPTS_LIBRARY.values() if c.category == category]

def suggest_concept_for_factors(factors: List[Dict]) -> BasketballConcept | None:
    """Suggest the most relevant concept based on projection factors"""
    factor_types = [f.get('type', '').lower() for f in factors]
    
    # Match factors to concepts
    if any('pace' in ft for ft in factor_types):
        return CONCEPTS_LIBRARY.get('pace_advantage')
    elif any('matchup' in ft for ft in factor_types):
        return CONCEPTS_LIBRARY.get('defensive_matchup')
    elif any('rest' in ft or 'fatigue' in ft for ft in factor_types):
        return CONCEPTS_LIBRARY.get('rest_impact')
    elif any('form' in ft for ft in factor_types):
        return CONCEPTS_LIBRARY.get('hot_streak')
    elif any('home' in ft for ft in factor_types):
        return CONCEPTS_LIBRARY.get('home_court_advantage')
    
    # Default
    return CONCEPTS_LIBRARY.get('pace_advantage')

