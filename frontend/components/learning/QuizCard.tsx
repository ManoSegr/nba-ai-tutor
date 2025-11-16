'use client';

import React, { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { CheckCircle2, XCircle, Brain, Loader2 } from 'lucide-react';

interface QuizQuestion {
  question: string;
  type: string;
  options?: string[];
  correct_answer: number | boolean | string;
  explanation: string;
  difficulty: number;
}

interface QuizCardProps {
  title: string;
  concept: string;
  questions: QuizQuestion[];
  onComplete?: (score: number) => void;
}

export default function QuizCard({ title, concept, questions, onComplete }: QuizCardProps) {
  const [currentQuestion, setCurrentQuestion] = useState(0);
  const [selectedAnswer, setSelectedAnswer] = useState<number | boolean | null>(null);
  const [showResult, setShowResult] = useState(false);
  const [isCorrect, setIsCorrect] = useState(false);
  const [score, setScore] = useState(0);
  const [answeredQuestions, setAnsweredQuestions] = useState<Set<number>>(new Set());

  const question = questions[currentQuestion];
  const isLastQuestion = currentQuestion === questions.length - 1;

  const handleAnswer = (answer: number | boolean) => {
    if (answeredQuestions.has(currentQuestion)) return; // Prevent re-answering
    
    setSelectedAnswer(answer);
    const correct = answer === question.correct_answer;
    setIsCorrect(correct);
    setShowResult(true);
    
    setAnsweredQuestions(new Set([...answeredQuestions, currentQuestion]));
    
    // Update score immediately
    if (correct) {
      setScore(prev => prev + 1);
    }
  };

  const handleNext = () => {
    if (isLastQuestion) {
      if (onComplete) {
        // Final score includes current question if answered correctly
        const finalScore = isCorrect ? score : score;
        onComplete(finalScore);
      }
    } else {
      setCurrentQuestion(currentQuestion + 1);
      setSelectedAnswer(null);
      setShowResult(false);
    }
  };

  const getScoreColor = () => {
    const currentScore = answeredQuestions.has(currentQuestion) ? score : (isCorrect && showResult ? score : score);
    const percentage = (currentScore / questions.length) * 100;
    if (percentage >= 80) return 'text-green-400';
    if (percentage >= 60) return 'text-yellow-400';
    return 'text-red-400';
  };

  if (!question) return null;

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      className="bg-gradient-to-br from-purple-950/50 to-blue-950/50 backdrop-blur-xl rounded-2xl p-6 border border-white/10"
    >
      {/* Header */}
      <div className="flex items-center gap-3 mb-6">
        <Brain className="w-6 h-6 text-purple-400" />
        <div className="flex-1">
          <h3 className="text-xl font-bold text-white">{title}</h3>
          <p className="text-sm text-white/60">Concept: {concept}</p>
        </div>
        <div className="text-right">
          <div className={`text-lg font-bold ${getScoreColor()}`}>
            {answeredQuestions.has(currentQuestion) ? score : score}/{questions.length}
          </div>
          <div className="text-xs text-white/50">
            Question {currentQuestion + 1} of {questions.length}
          </div>
        </div>
      </div>

      {/* Progress Bar */}
      <div className="h-2 bg-white/10 rounded-full mb-6 overflow-hidden">
        <motion.div
          initial={{ width: 0 }}
          animate={{ width: `${((currentQuestion + 1) / questions.length) * 100}%` }}
          className="h-full bg-gradient-to-r from-purple-500 to-blue-500"
        />
      </div>

      {/* Question */}
      <div className="mb-6">
        <h4 className="text-lg font-semibold text-white mb-4">
          {question.question}
        </h4>

        {/* Answer Options */}
        {question.type === 'multiple_choice' && question.options && (
          <div className="space-y-3">
            {question.options.map((option, index) => {
              const isSelected = selectedAnswer === index;
              const isAnswerCorrect = index === question.correct_answer;
              const showCorrect = showResult && isAnswerCorrect;
              const showIncorrect = showResult && isSelected && !isCorrect;

              return (
                <button
                  key={index}
                  onClick={() => !showResult && handleAnswer(index)}
                  disabled={showResult}
                  className={`w-full p-4 rounded-xl text-left transition-all ${
                    showCorrect
                      ? 'bg-green-500/20 border-2 border-green-500'
                      : showIncorrect
                      ? 'bg-red-500/20 border-2 border-red-500'
                      : isSelected
                      ? 'bg-blue-500/20 border-2 border-blue-500'
                      : 'bg-white/5 border border-white/10 hover:bg-white/10'
                  } ${showResult ? 'cursor-not-allowed' : 'cursor-pointer'}`}
                >
                  <div className="flex items-center gap-3">
                    {showResult && (
                      <>
                        {showCorrect && <CheckCircle2 className="w-5 h-5 text-green-400" />}
                        {showIncorrect && <XCircle className="w-5 h-5 text-red-400" />}
                      </>
                    )}
                    <span className="text-white">{option}</span>
                  </div>
                </button>
              );
            })}
          </div>
        )}

        {question.type === 'true_false' && (
          <div className="grid grid-cols-2 gap-4">
            {[true, false].map((value) => {
              const isSelected = selectedAnswer === value;
              const isAnswerCorrect = question.correct_answer === value;
              const showCorrect = showResult && isAnswerCorrect;
              const showIncorrect = showResult && isSelected && !isCorrect;

              return (
                <button
                  key={String(value)}
                  onClick={() => !showResult && handleAnswer(value)}
                  disabled={showResult}
                  className={`p-4 rounded-xl font-semibold transition-all ${
                    showCorrect
                      ? 'bg-green-500/20 border-2 border-green-500 text-green-400'
                      : showIncorrect
                      ? 'bg-red-500/20 border-2 border-red-500 text-red-400'
                      : isSelected
                      ? 'bg-blue-500/20 border-2 border-blue-500 text-blue-400'
                      : 'bg-white/5 border border-white/10 text-white hover:bg-white/10'
                  } ${showResult ? 'cursor-not-allowed' : 'cursor-pointer'}`}
                >
                  {value ? 'True' : 'False'}
                </button>
              );
            })}
          </div>
        )}
      </div>

      {/* Explanation */}
      <AnimatePresence>
        {showResult && (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: 'auto' }}
            exit={{ opacity: 0, height: 0 }}
            className={`p-4 rounded-xl mb-4 ${
              isCorrect ? 'bg-green-500/10 border border-green-500/30' : 'bg-red-500/10 border border-red-500/30'
            }`}
          >
            <div className="flex items-start gap-3">
              {isCorrect ? (
                <CheckCircle2 className="w-5 h-5 text-green-400 mt-0.5 flex-shrink-0" />
              ) : (
                <XCircle className="w-5 h-5 text-red-400 mt-0.5 flex-shrink-0" />
              )}
              <div className="flex-1">
                <p className={`font-semibold mb-2 ${isCorrect ? 'text-green-400' : 'text-red-400'}`}>
                  {isCorrect ? 'Correct!' : 'Not quite'}
                </p>
                <p className="text-sm text-white/80">{question.explanation}</p>
              </div>
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Next Button */}
      {showResult && (
        <button
          onClick={handleNext}
          className="w-full py-3 bg-gradient-to-r from-purple-600 to-blue-600 text-white rounded-xl font-semibold hover:scale-105 transition-transform"
        >
          {isLastQuestion ? 'View Results' : 'Next Question'}
        </button>
      )}
    </motion.div>
  );
}

