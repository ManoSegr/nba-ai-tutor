'use client';

import React, { useEffect, useState } from 'react';
import { motion } from 'framer-motion';
import QuizCard from '../../components/learning/QuizCard';
import { Brain, Loader2, BookOpen } from 'lucide-react';
import { useSearchParams } from 'next/navigation';

export default function LearnPage() {
  const searchParams = useSearchParams();
  const conceptParam = searchParams?.get('concept');
  
  const [quiz, setQuiz] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [score, setScore] = useState<number | null>(null);

  useEffect(() => {
    if (conceptParam) {
      loadQuiz(conceptParam);
    }
  }, [conceptParam]);

  const loadQuiz = async (conceptKey: string) => {
    setLoading(true);
    setError(null);
    
    try {
      const response = await fetch(`http://localhost:8000/api/quiz/${conceptKey}`);
      
      if (!response.ok) {
        throw new Error('Failed to load quiz');
      }
      
      const data = await response.json();
      setQuiz(data);
    } catch (err) {
      setError('Failed to load quiz. Make sure the backend is running.');
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleQuizComplete = (finalScore: number) => {
    setScore(finalScore);
  };

  const availableConcepts = [
    { key: 'pace_advantage', name: 'Pace Advantage' },
    { key: 'defensive_matchup', name: 'Defensive Matchup' },
    { key: 'rest_impact', name: 'Rest Impact' },
    { key: 'hot_streak', name: 'Recent Form' },
    { key: 'home_court_advantage', name: 'Home Court Advantage' },
  ];

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-950 via-purple-950 to-slate-950 p-8">
      <div className="max-w-4xl mx-auto">
        {/* Header */}
        <motion.div
          initial={{ opacity: 0, y: -20 }}
          animate={{ opacity: 1, y: 0 }}
          className="text-center mb-12"
        >
          <div className="flex items-center justify-center gap-3 mb-4">
            <Brain className="w-8 h-8 text-purple-400" />
            <h1 className="text-5xl font-bold text-white">Learn Basketball</h1>
          </div>
          <p className="text-xl text-white/70">
            Test your knowledge and build your Basketball IQ
          </p>
        </motion.div>

        {/* Concept Selection */}
        {!quiz && !loading && (
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            className="bg-white/5 backdrop-blur-xl rounded-2xl p-6 border border-white/10 mb-8"
          >
            <h2 className="text-xl font-bold text-white mb-4">Choose a Concept</h2>
            <div className="grid md:grid-cols-2 gap-4">
              {availableConcepts.map((concept) => (
                <button
                  key={concept.key}
                  onClick={() => loadQuiz(concept.key)}
                  className="p-4 bg-white/5 hover:bg-white/10 border border-white/10 hover:border-purple-500/50 rounded-xl text-left transition-all group"
                >
                  <div className="flex items-center gap-3">
                    <BookOpen className="w-5 h-5 text-purple-400 group-hover:scale-110 transition-transform" />
                    <div>
                      <h3 className="font-semibold text-white">{concept.name}</h3>
                      <p className="text-xs text-white/60">Take a quiz to learn</p>
                    </div>
                  </div>
                </button>
              ))}
            </div>
          </motion.div>
        )}

        {/* Loading */}
        {loading && (
          <div className="flex items-center justify-center min-h-[400px]">
            <div className="text-center">
              <Loader2 className="w-8 h-8 text-purple-400 animate-spin mx-auto mb-4" />
              <p className="text-white/60">Loading quiz...</p>
            </div>
          </div>
        )}

        {/* Error */}
        {error && (
          <div className="bg-red-500/10 border border-red-500/30 rounded-xl p-6 text-center">
            <p className="text-red-400">{error}</p>
            <button
              onClick={() => setError(null)}
              className="mt-4 px-4 py-2 bg-white/5 hover:bg-white/10 rounded-lg text-white text-sm transition-colors"
            >
              Go Back
            </button>
          </div>
        )}

        {/* Quiz */}
        {quiz && !loading && (
          <div>
            {score === null ? (
              <QuizCard
                title={quiz.title}
                concept={quiz.concept}
                questions={quiz.questions}
                onComplete={handleQuizComplete}
              />
            ) : (
              <motion.div
                initial={{ opacity: 0, scale: 0.9 }}
                animate={{ opacity: 1, scale: 1 }}
                className="bg-gradient-to-br from-green-950/50 to-blue-950/50 backdrop-blur-xl rounded-2xl p-8 border border-green-500/30 text-center"
              >
                <div className="text-6xl mb-4">
                  {score === quiz.questions.length ? '🎉' : score >= quiz.questions.length * 0.7 ? '👍' : '📚'}
                </div>
                <h2 className="text-3xl font-bold text-white mb-2">
                  {score === quiz.questions.length
                    ? 'Perfect Score!'
                    : score >= quiz.questions.length * 0.7
                    ? 'Great Job!'
                    : 'Keep Learning!'}
                </h2>
                <p className="text-xl text-white/70 mb-6">
                  You got {score} out of {quiz.questions.length} correct
                </p>
                <div className="flex gap-4 justify-center">
                  <button
                    onClick={() => {
                      setScore(null);
                      setQuiz(null);
                    }}
                    className="px-6 py-3 bg-white/10 hover:bg-white/20 text-white rounded-xl font-semibold transition-colors"
                  >
                    Try Another Quiz
                  </button>
                  <button
                    onClick={() => {
                      setScore(null);
                      loadQuiz(quiz.concept);
                    }}
                    className="px-6 py-3 bg-gradient-to-r from-purple-600 to-blue-600 text-white rounded-xl font-semibold hover:scale-105 transition-transform"
                  >
                    Retry This Quiz
                  </button>
                </div>
              </motion.div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}

