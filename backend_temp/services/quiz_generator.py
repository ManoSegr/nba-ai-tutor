"""
Quiz Generator Service
Creates educational quizzes based on basketball concepts and projections
"""

from typing import List, Dict, Optional
from dataclasses import dataclass
from enum import Enum
from services.basketball_concepts import get_concept, CONCEPTS_LIBRARY
import random

class QuestionType(Enum):
    MULTIPLE_CHOICE = "multiple_choice"
    TRUE_FALSE = "true_false"
    SHORT_ANSWER = "short_answer"

@dataclass
class QuizQuestion:
    """Represents a quiz question"""
    question: str
    question_type: QuestionType
    options: List[str]  # For multiple choice
    correct_answer: int | bool | str  # Index for MC, bool for T/F, str for short
    explanation: str
    concept: str
    difficulty: int  # 1-5

@dataclass
class Quiz:
    """Represents a complete quiz"""
    id: str
    title: str
    concept: str
    questions: List[QuizQuestion]
    difficulty: int  # Average difficulty

class QuizGenerator:
    """Generates educational quizzes based on basketball concepts"""
    
    def generate_concept_quiz(self, concept_key: str, difficulty: int = 2) -> Optional[Quiz]:
        """Generate a quiz for a specific basketball concept"""
        concept = get_concept(concept_key)
        
        if not concept:
            return None
        
        questions = self._generate_questions_for_concept(concept, difficulty)
        
        if not questions:
            return None
        
        return Quiz(
            id=f"quiz_{concept_key}_{random.randint(1000, 9999)}",
            title=f"Test Your Knowledge: {concept.name}",
            concept=concept_key,
            questions=questions,
            difficulty=concept.difficulty
        )
    
    def generate_projection_quiz(
        self,
        concept_key: str,
        projection_factors: List[Dict],
        difficulty: int = 2
    ) -> Optional[Quiz]:
        """Generate a quiz based on a projection's factors"""
        concept = get_concept(concept_key)
        
        if not concept:
            return None
        
        questions = self._generate_projection_questions(concept, projection_factors, difficulty)
        
        if not questions:
            return None
        
        return Quiz(
            id=f"quiz_projection_{random.randint(1000, 9999)}",
            title=f"Quick Check: {concept.name}",
            concept=concept_key,
            questions=questions[:3],  # Keep it short - 3 questions
            difficulty=difficulty
        )
    
    def _generate_questions_for_concept(
        self,
        concept,
        difficulty: int
    ) -> List[QuizQuestion]:
        """Generate questions for a specific concept"""
        questions = []
        
        # Question 1: Basic understanding (Multiple Choice)
        if concept.name == "Pace Advantage":
            questions.append(QuizQuestion(
                question="What does 'pace' measure in basketball?",
                question_type=QuestionType.MULTIPLE_CHOICE,
                options=[
                    "Points scored per game",
                    "Possessions per game",
                    "Minutes played per game",
                    "Shot attempts per game"
                ],
                correct_answer=1,
                explanation="Pace measures possessions per game. A possession ends when a team scores, turns the ball over, or misses a shot that isn't rebounded by the offense.",
                concept=concept.name,
                difficulty=1
            ))
            
            questions.append(QuizQuestion(
                question="If a game has a pace of 108 vs league average of 100, approximately how many extra possessions does each team get?",
                question_type=QuestionType.MULTIPLE_CHOICE,
                options=[
                    "2-3 extra possessions",
                    "5-8 extra possessions",
                    "10-12 extra possessions",
                    "15+ extra possessions"
                ],
                correct_answer=1,
                explanation=f"8 extra possessions means roughly 6-8 more shot attempts per team. This creates more opportunities for points, assists, and rebounds.",
                concept=concept.name,
                difficulty=2
            ))
            
        elif concept.name == "Defensive Matchup":
            questions.append(QuizQuestion(
                question="What does it mean when a team ranks #28/30 vs forwards?",
                question_type=QuestionType.MULTIPLE_CHOICE,
                options=[
                    "They have the 28th best defense against forwards",
                    "They allow the 3rd most points to forwards",
                    "They have 28 forwards on the roster",
                    "They've faced 28 different forwards this season"
                ],
                correct_answer=1,
                explanation="Ranking #28 out of 30 means they're in the bottom 3 teams at defending forwards. This is highly favorable for opposing forwards.",
                concept=concept.name,
                difficulty=2
            ))
            
        elif concept.name == "Rest Impact":
            questions.append(QuizQuestion(
                question="How much does performance typically decrease on back-to-back games (0 days rest)?",
                question_type=QuestionType.MULTIPLE_CHOICE,
                options=[
                    "1-2%",
                    "5-10%",
                    "15-20%",
                    "25%+"
                ],
                correct_answer=1,
                explanation="Research shows players typically perform 5-10% worse on back-to-back games due to fatigue. This is especially pronounced for older players.",
                concept=concept.name,
                difficulty=2
            ))
            
            questions.append(QuizQuestion(
                question="What's the optimal rest period for peak NBA performance?",
                question_type=QuestionType.MULTIPLE_CHOICE,
                options=[
                    "0-1 days (minimum rest)",
                    "2-3 days (standard rest)",
                    "4-5 days (extended rest)",
                    "6+ days (maximum rest)"
                ],
                correct_answer=1,
                explanation="2-3 days of rest is optimal - enough to recover from fatigue but not so much that players lose rhythm. Too much rest can actually hurt performance.",
                concept=concept.name,
                difficulty=2
            ))
            
        elif concept.name == "Hot Streak / Recent Form":
            questions.append(QuizQuestion(
                question="Why is recent performance (last 5-10 games) sometimes more predictive than season average?",
                question_type=QuestionType.MULTIPLE_CHOICE,
                options=[
                    "Season averages include old games from months ago",
                    "Recent games reflect current form, health, and role",
                    "Players improve throughout the season",
                    "All of the above"
                ],
                correct_answer=3,
                explanation="Recent performance is more relevant because it reflects current conditions - form, health, role changes, and recent trends. Season averages can be skewed by early-season struggles.",
                concept=concept.name,
                difficulty=2
            ))
            
        elif concept.name == "Home Court Advantage":
            questions.append(QuizQuestion(
                question="What percentage of NBA games do home teams historically win?",
                question_type=QuestionType.MULTIPLE_CHOICE,
                options=[
                    "45-50%",
                    "52-55%",
                    "58-60%",
                    "65%+"
                ],
                correct_answer=2,
                explanation="Home teams win approximately 58-60% of NBA games. This advantage comes from crowd support, familiar court, less travel, and slight referee bias.",
                concept=concept.name,
                difficulty=1
            ))
        
        # Add a True/False question
        questions.append(QuizQuestion(
            question=f"True or False: {self._generate_tf_question(concept)}",
            question_type=QuestionType.TRUE_FALSE,
            options=[],
            correct_answer=self._generate_tf_answer(concept),
            explanation=concept.explanation[:200] + "...",
            concept=concept.name,
            difficulty=2
        ))
        
        return questions[:5]  # Max 5 questions
    
    def _generate_tf_question(self, concept) -> str:
        """Generate a true/false question statement"""
        if "pace" in concept.name.lower():
            return "Faster pace always means more points scored by individual players."
        elif "rest" in concept.name.lower():
            return "More rest always leads to better performance."
        elif "matchup" in concept.name.lower():
            return "A favorable defensive matchup guarantees a player will exceed their average."
        else:
            return f"Understanding {concept.name.lower()} helps predict player performance."
    
    def _generate_tf_answer(self, concept) -> bool:
        """Get the correct true/false answer"""
        if "pace" in concept.name.lower():
            return True  # Generally true
        elif "rest" in concept.name.lower():
            return False  # Too much rest can hurt
        elif "matchup" in concept.name.lower():
            return False  # Nothing is guaranteed
        else:
            return True
    
    def _generate_projection_questions(
        self,
        concept,
        projection_factors: List[Dict],
        difficulty: int
    ) -> List[QuizQuestion]:
        """Generate short quiz questions based on a projection"""
        questions = []
        
        # Find relevant factor
        relevant_factor = None
        for factor in projection_factors:
            factor_type = factor.get('type', '').lower()
            if 'pace' in factor_type and concept.name == "Pace Advantage":
                relevant_factor = factor
            elif 'matchup' in factor_type and concept.name == "Defensive Matchup":
                relevant_factor = factor
            elif 'rest' in factor_type or 'fatigue' in factor_type and concept.name == "Rest Impact":
                relevant_factor = factor
        
        if relevant_factor:
            desc = relevant_factor.get('description', '')
            
            if concept.name == "Pace Advantage":
                questions.append(QuizQuestion(
                    question=f"In this projection, {desc}. How does this affect scoring opportunities?",
                    question_type=QuestionType.MULTIPLE_CHOICE,
                    options=[
                        "Increases scoring opportunities significantly",
                        "Decreases scoring opportunities",
                        "No impact on opportunities",
                        "Only affects defense"
                    ],
                    correct_answer=0 if 'fast' in desc.lower() or '+' in desc else 1,
                    explanation="Pace directly affects possessions, which creates more or fewer opportunities for all statistics including points, assists, and rebounds.",
                    concept=concept.name,
                    difficulty=2
                ))
        
        # Add a concept question
        if concept.examples:
            questions.append(QuizQuestion(
                question=f"Which is a real example of {concept.name.lower()}?",
                question_type=QuestionType.MULTIPLE_CHOICE,
                options=[
                    concept.examples[0] if concept.examples else "Example 1",
                    "A random example",
                    "An unrelated stat",
                    "None of the above"
                ],
                correct_answer=0,
                explanation=concept.explanation,
                concept=concept.name,
                difficulty=2
            ))
        
        return questions[:3]  # Keep projection quizzes short

def generate_quick_quiz(concept_key: str) -> Optional[Dict]:
    """Quick function to generate a quiz"""
    generator = QuizGenerator()
    quiz = generator.generate_concept_quiz(concept_key)
    
    if not quiz:
        return None
    
    return {
        "id": quiz.id,
        "title": quiz.title,
        "concept": quiz.concept,
        "questions": [
            {
                "question": q.question,
                "type": q.question_type.value,
                "options": q.options,
                "correct_answer": q.correct_answer,
                "explanation": q.explanation,
                "difficulty": q.difficulty
            }
            for q in quiz.questions
        ],
        "difficulty": quiz.difficulty
    }

