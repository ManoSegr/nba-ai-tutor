"""
AI Explanation Service
Generates human-readable explanations for projections using OpenAI
"""

import os
from typing import List, Dict, Any
from openai import OpenAI
from dataclasses import dataclass
try:
    from services.basketball_concepts import suggest_concept_for_factors, get_concept
except ImportError:
    # Fallback if module not available
    def suggest_concept_for_factors(factors):
        return None
    def get_concept(key):
        return None

@dataclass
class ProjectionData:
    """Data needed to generate an explanation"""
    player_name: str
    team: str
    stat_type: str
    line: float
    direction: str
    probability: float
    opponent: str
    factors: List[Dict]
    recent_performance: List[float]
    formula_breakdown: Dict = None  # New: Formula breakdown data
    ml_insight: Dict = None  # New: ML model insights (if available)

class AIExplanationService:
    """
    Generates intelligent, educational explanations for projections
    """
    
    def __init__(self, api_key: str | None = None):
        api_key = api_key or os.getenv("OPENAI_API_KEY")
        if api_key:
            self.client = OpenAI(api_key=api_key)
            self.enabled = True
            print("[OK] OpenAI API key loaded. AI explanations enabled.")
        else:
            self.client = None
            self.enabled = False
            print("[WARNING] OpenAI API key not found. AI explanations will be disabled.")
        
    async def generate_explanation(self, projection: ProjectionData) -> Dict[str, any]:
        """
        Generate a complete explanation package
        
        Returns:
            {
                "summary": str,  # 1-2 sentence quick summary
                "detailed": str,  # Full explanation
                "key_points": List[str],  # Bullet points
                "concept": str,  # Basketball concept being demonstrated
                "concept_explanation": str  # Educational explanation of the concept
            }
        """
        
        # If OpenAI is not enabled, use fallback
        if not self.enabled or not self.client:
            return self._get_fallback_explanation(projection)
        
        prompt = self._build_prompt(projection)
        
        try:
            response = self.client.chat.completions.create(
                model="gpt-4o-mini",  # Using a current, accessible model
                messages=[
                    {
                        "role": "system",
                        "content": self._get_system_prompt()
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.7,
                max_tokens=800
            )
            
            content = response.choices[0].message.content
            return self._parse_response(content)
            
        except Exception as e:
            error_msg = str(e)
            # Check if it's a quota/billing error
            if 'quota' in error_msg.lower() or 'billing' in error_msg.lower() or '429' in error_msg or 'insufficient_quota' in error_msg:
                print(f"⚠️ OpenAI API quota exceeded. Using fallback explanation.")
            else:
                print(f"Error generating explanation: {e}")
            return self._get_fallback_explanation(projection)
    
    def _get_system_prompt(self) -> str:
        """System prompt that defines the AI's role"""
        return """You are an expert NBA analyst and educator. Your job is to explain basketball projections in a way that teaches people about the game.

Key principles:
1. NEVER give direct betting advice or use betting terminology. Use phrases like "probability analysis" and "statistical likelihood"
2. Focus on probability analysis and basketball concepts - explain the WHY, not just the WHAT
3. Be conversational but informative - write like you're teaching a friend who wants to understand basketball better
4. Teach basketball IQ - help readers think like analysts, not just consumers of predictions
5. Use simple, clear language - assume the reader is learning but wants to understand deeper concepts
6. Always include an educational concept with a clear, practical explanation
7. Use specific numbers and examples when possible - make it concrete, not abstract
8. Connect multiple factors together - show how pace, matchup, and rest interact
9. Be honest about uncertainty - high probability doesn't mean certainty

Your explanations should make someone understand not just WHAT might happen, but WHY it might happen, and what basketball concepts are at play. Help them see the game through an analyst's eyes."""

    def _build_prompt(self, projection: ProjectionData) -> str:
        """Build the prompt for explanation generation"""
        
        factors_text = "\n".join([
            f"  • {f['type']}: {f['description']} (impact: {f['impact']:+.2f})"
            for f in projection.factors
        ])
        
        recent_text = ", ".join([f"{x:.1f}" for x in projection.recent_performance[-5:]])
        
        # Add formula breakdown if available
        formula_section = ""
        if projection.formula_breakdown:
            fb = projection.formula_breakdown
            formula_section = f"""
PROJECTION FORMULA BREAKDOWN:
  • Median Projection: {fb.get('median', projection.line):.1f} {projection.stat_type.lower()}
  • Floor (10th percentile): {fb.get('floor', 0):.1f}
  • Ceiling (90th percentile): {fb.get('ceiling', 0):.1f}
  • Components:
    - Minutes: {fb.get('components', {}).get('minutes', 0):.1f}
    - Pace: {fb.get('components', {}).get('pace', 0):.1f} possessions/48min
    - Usage Rate: {fb.get('components', {}).get('usage_rate', 0):.1f}%
    - Efficiency: {fb.get('components', {}).get('efficiency', 0):.2f} {projection.stat_type.lower()}/possession
  • Variance:
    - Std Deviation: {fb.get('variance', {}).get('std_dev', 0):.1f}
    - Consistency: {fb.get('variance', {}).get('consistency_rating', 'Unknown')}
  • Confidence Interval: {fb.get('confidence_interval', {}).get('low', 0):.1f} - {fb.get('confidence_interval', {}).get('high', 0):.1f}

This projection uses the formula: Minutes × (Pace/48) × Usage% × Efficiency = Median Projection
"""
        
        # Add ML insight if available
        ml_section = ""
        if projection.ml_insight:
            ml = projection.ml_insight
            ml_section = f"""
ML MODEL INSIGHT:
  • ML Prediction: {ml.get('prediction', 0):.1f} {projection.stat_type.lower()}
  • Traditional Projection: {ml.get('traditional', 0):.1f} {projection.stat_type.lower()}
  • Difference: {ml.get('difference', 0):+.1f} points
  • ML Explanation: {ml.get('explanation', 'ML model analysis available')}
  • Top ML Factors: {', '.join(ml.get('top_factors', []))}
"""
        
        # Suggest a relevant concept
        suggested_concept = suggest_concept_for_factors(projection.factors)
        concept_hint = ""
        if suggested_concept:
            concept_hint = f"\nRELEVANT CONCEPT TO COVER: {suggested_concept.name}\nConcept Description: {suggested_concept.description}\n\n"
        
        return f"""Analyze this NBA projection and create an educational explanation that teaches basketball analytics:

PLAYER: {projection.player_name} ({projection.team})
PROJECTION: {projection.direction.upper()} {projection.line} {projection.stat_type}
PROBABILITY: {projection.probability}% (This is a statistical probability, not a recommendation)
OPPONENT: vs {projection.opponent}

KEY FACTORS:
{factors_text}

RECENT GAMES ({projection.stat_type}): {recent_text}
{formula_section}
{ml_section}

{concept_hint}
Generate a response in this exact format:

SUMMARY:
[Write 2-3 sentences explaining the projection in simple, conversational terms. Use "probability" language, not betting language.]

DETAILED:
[Write 3-4 paragraphs with rich analysis:
- First paragraph: Connect the factors together - show how they interact (e.g., "The fast pace combines with the favorable matchup to create..."). If formula breakdown is available, explain how the formula works: "The projection of {projection.line:.1f} {projection.stat_type.lower()} comes from {projection.formula_breakdown.get('components', {}).get('minutes', 0):.1f} minutes × {projection.formula_breakdown.get('components', {}).get('pace', 0):.1f} pace × {projection.formula_breakdown.get('components', {}).get('usage_rate', 0):.1f}% usage × {projection.formula_breakdown.get('components', {}).get('efficiency', 0):.2f} efficiency..."
- Second paragraph: Use specific numbers from recent performance and formula components to support the analysis. Explain what the floor/ceiling range means and why the consistency rating matters.
- Third paragraph: Address context - what conditions make this likely/unlikely? Be honest about any concerns or uncertainties. If ML insight is available, discuss how the ML model's perspective compares to the traditional projection.
- Fourth paragraph: Explain what this projection teaches us about how basketball analytics works. Help readers understand the relationship between pace, usage, efficiency, and outcomes.]

KEY_POINTS:
- [First key point - be specific with numbers]
- [Second key point - connect factors together]
- [Third key point - highlight what's most important]
- [Fourth key point - add context or nuance]

CONCEPT:
[Name the main basketball concept illustrated. If multiple concepts apply, choose the most relevant one]

CONCEPT_EXPLANATION:
[Explain this concept in 3-4 sentences so someone learns something about basketball analytics. Use examples, make it practical and memorable. Help them understand not just what the concept is, but why it matters in real games.]"""

    def _parse_response(self, content: str) -> Dict[str, any]:
        """Parse the AI response into structured data"""
        
        sections = {}
        current_section = None
        current_content = []
        
        for line in content.split('\n'):
            line = line.strip()
            
            if line.startswith('SUMMARY:'):
                if current_section:
                    sections[current_section] = '\n'.join(current_content).strip()
                current_section = 'summary'
                current_content = []
            elif line.startswith('DETAILED:'):
                if current_section:
                    sections[current_section] = '\n'.join(current_content).strip()
                current_section = 'detailed'
                current_content = []
            elif line.startswith('KEY_POINTS:'):
                if current_section:
                    sections[current_section] = '\n'.join(current_content).strip()
                current_section = 'key_points'
                current_content = []
            elif line.startswith('CONCEPT:'):
                if current_section:
                    if current_section == 'key_points':
                        sections[current_section] = [
                            p.strip('- ').strip() 
                            for p in current_content 
                            if p.strip().startswith('-')
                        ]
                    else:
                        sections[current_section] = '\n'.join(current_content).strip()
                current_section = 'concept'
                current_content = []
            elif line.startswith('CONCEPT_EXPLANATION:'):
                if current_section:
                    sections[current_section] = '\n'.join(current_content).strip()
                current_section = 'concept_explanation'
                current_content = []
            elif line:
                current_content.append(line)
        
        # Add last section
        if current_section:
            if current_section == 'key_points':
                sections[current_section] = [
                    p.strip('- ').strip() 
                    for p in current_content 
                    if p.strip().startswith('-')
                ]
            else:
                sections[current_section] = '\n'.join(current_content).strip()
        
        return sections

    def _get_fallback_explanation(self, projection: ProjectionData) -> Dict[str, any]:
        """Fallback explanation if AI fails"""
        return {
            "summary": f"{projection.player_name} has a {projection.probability}% probability of going {projection.direction} {projection.line} {projection.stat_type} based on current conditions.",
            "detailed": f"This projection for {projection.player_name} considers multiple factors including recent performance, matchup quality, and game context. The analysis suggests a {projection.probability}% likelihood of exceeding the {projection.line} {projection.stat_type} line.",
            "key_points": [
                f"Recent performance averaging {sum(projection.recent_performance[-5:]) / 5:.1f}",
                f"Playing against {projection.opponent}",
                f"{len([f for f in projection.factors if f['impact'] > 0])} positive factors identified",
                f"Projection confidence: {projection.probability}%"
            ],
            "concept": "Statistical Analysis",
            "concept_explanation": "This projection uses statistical modeling to analyze historical performance and contextual factors to estimate probability."
        }

    async def generate_narrative(
        self,
        game_id: str,
        home_team: str,
        away_team: str,
        final_score: Dict[str, int],
        key_performers: List[Dict],
        turning_points: List[str]
    ) -> Dict[str, str]:
        """
        Generate a narrative story for a completed game
        """
        
        # Format key performers
        performers_text = []
        for p in key_performers:
            name = p.get('name', p.get('player', 'Player'))
            stats = p.get('stats', p.get('statistics', 'N/A'))
            performers_text.append(f"  • {name}: {stats}")
        
        prompt = f"""Write an engaging, story-driven narrative recap of this NBA game. Write like a skilled sports journalist who understands basketball deeply:

{away_team} @ {home_team}
FINAL: {away_team} {final_score.get('away', final_score.get('visitor', 0))} - {home_team} {final_score.get('home', 0)}

KEY PERFORMERS:
{chr(10).join(performers_text)}

TURNING POINTS:
{chr(10).join([f"  • {tp}" for tp in turning_points])}

Write a compelling narrative that:
1. Has a catchy, memorable title that captures the essence of the game
2. Opens with a hook - what made this game special or noteworthy?
3. Tells the story chronologically but focus on the narrative arc - how did momentum shift?
4. Uses vivid, descriptive language that helps readers visualize key moments
5. Includes specific details about performances - numbers, but woven naturally into the story
6. Explains the "why" behind key plays - not just what happened, but why it mattered
7. Creates emotional connection - help readers feel the tension, excitement, or drama
8. Is 4-5 paragraphs with smooth transitions

Write in a style that's:
- Conversational but authoritative
- Educational - help readers understand basketball better
- Engaging - make it a story worth reading, not just stats
- Respectful - celebrate great play, analyze strategy

Format:
TITLE: [Catchy, memorable title - 6-10 words]
STORY: [The narrative - 4-5 paragraphs]"""

        try:
            response = self.client.chat.completions.create(
                model="gpt-4o-mini",  # Using a current, accessible model
                messages=[
                    {
                        "role": "system",
                        "content": "You are a creative NBA sports writer who turns game stats into compelling narratives."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.8,
                max_tokens=600
            )
            
            content = response.choices[0].message.content
            parts = content.split('STORY:', 1)
            
            title = parts[0].replace('TITLE:', '').strip()
            story = parts[1].strip() if len(parts) > 1 else content
            
            return {
                "title": title,
                "story": story
            }
            
        except Exception as e:
            error_msg = str(e)
            # Check if it's a quota/billing error
            if 'quota' in error_msg.lower() or 'billing' in error_msg.lower() or '429' in error_msg or 'insufficient_quota' in error_msg:
                print(f"⚠️ OpenAI API quota exceeded. Using fallback narrative.")
            else:
                print(f"Error generating narrative: {e}")
            return {
                "title": f"{away_team} vs {home_team} Recap",
                "story": f"The {home_team} {'defeated' if final_score.get('home', 0) > final_score.get('away', 0) else 'lost to'} the {away_team} {final_score.get('home', 0)}-{final_score.get('away', 0)} in an exciting matchup."
            }


# Example usage
if __name__ == "__main__":
    import asyncio
    
    async def test_explanation():
        service = AIExplanationService()
        
        projection = ProjectionData(
            player_name="LeBron James",
            team="Lakers",
            stat_type="Points",
            line=27.5,
            direction="over",
            probability=78,
            opponent="Trail Blazers",
            factors=[
                {
                    "type": "Pace",
                    "description": "Very fast pace (104.5 possessions) creates extra opportunities",
                    "impact": 0.65
                },
                {
                    "type": "Matchup",
                    "description": "Opponent ranks #28 vs position - very favorable matchup",
                    "impact": 0.75
                },
                {
                    "type": "Rest",
                    "description": "3 days rest - well-rested and fresh",
                    "impact": 0.20
                }
            ],
            recent_performance=[28, 31, 24, 29, 27, 32, 26, 30, 25]
        )
        
        explanation = await service.generate_explanation(projection)
        
        print("SUMMARY:")
        print(explanation.get('summary', 'N/A'))
        print("\nDETAILED:")
        print(explanation.get('detailed', 'N/A'))
        print("\nKEY POINTS:")
        for point in explanation.get('key_points', []):
            print(f"  • {point}")
        print(f"\nCONCEPT: {explanation.get('concept', 'N/A')}")
        print(f"\n{explanation.get('concept_explanation', 'N/A')}")
    
    # Run test
    asyncio.run(test_explanation())
