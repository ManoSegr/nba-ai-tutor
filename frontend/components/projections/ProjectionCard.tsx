'use client';

import React, { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import ConfidenceDial from '../confidence/ConfidenceDial';
import EmotionIndicator from '../emotional/EmotionIndicator';
import InjuryBadge from '../injuries/InjuryBadge';
import FormulaBreakdown from '../educational/FormulaBreakdown';
import WhyExplanation from '../educational/WhyExplanation';
import MLInsights from '../educational/MLInsights';
import StatTooltip, { STAT_TOOLTIPS } from '../educational/StatTooltip';
import { TrendingUp, TrendingDown, Zap, Clock, Target, ChevronDown, ChevronUp, Brain, BookOpen } from 'lucide-react';

interface ProjectionCardProps {
  player: {
    name: string;
    team: string;
    position: string;
    image?: string;
  };
  projection: {
    statType: string;
    line: number;
    probability: number;
    direction: 'over' | 'under';
    formula_breakdown?: {
      median: number;
      floor: number;
      ceiling: number;
      components: {
        minutes: number;
        pace: number;
        usage_rate: number;
        efficiency: number;
      };
      variance: {
        std_dev: number;
        consistency_rating: string;
        coefficient_of_variation: number;
      };
      confidence_interval: {
        low: number;
        high: number;
      };
    };
  };
  factors: {
    type: string;
    impact: number;
    description: string;
    icon: string;
  }[];
  explanation: {
    summary: string;
    details?: string;
    keyPoints?: string[];
    concept?: string;
    concept_explanation?: string;
  };
  game: {
    opponent: string;
    time: string;
    location: string;
  };
  emotional_state?: {
    overall_state: string;
    confidence: number;
    focus: number;
    pressure: number;
    energy: number;
    icon: string;
    color: string;
    description?: string;
  };
  interpretation?: string;
  injury_status?: {
    label: string;
    color: string;
    bg_color: string;
    text_color: string;
    border_color: string;
    injury: string;
    description?: string;
  };
  ml_insight?: {
    prediction: number;
    traditional: number;
    difference: number;
    explanation: string;
    top_factors?: string[];
  };
}

export default function ProjectionCard({
  player,
  projection,
  factors,
  explanation,
  game,
  emotional_state,
  interpretation,
  injury_status,
  ml_insight,
}: ProjectionCardProps) {
  const [isExpanded, setIsExpanded] = useState(false);

  const getFactorIcon = (iconName: string) => {
    const icons: { [key: string]: React.ReactNode } = {
      pace: <Zap className="w-5 h-5" />,
      fatigue: <Clock className="w-5 h-5" />,
      matchup: <Target className="w-5 h-5" />,
    };
    return icons[iconName] || <TrendingUp className="w-5 h-5" />;
  };

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      className="relative overflow-hidden rounded-2xl bg-gradient-to-br from-slate-800/90 to-slate-900/90 backdrop-blur-xl border border-white/10 hover:border-white/20 transition-all duration-300"
    >
      {/* Glow effect */}
      <div className="absolute inset-0 bg-gradient-to-br from-blue-500/10 via-purple-500/10 to-pink-500/10" />
      
      <div className="relative p-6">
        {/* Header */}
        <div className="flex items-start justify-between mb-6">
          {/* Player Info */}
          <div className="flex items-center gap-4">
            <div className="relative">
              <div className="w-16 h-16 rounded-full bg-gradient-to-br from-blue-500 to-purple-600 flex items-center justify-center text-white text-xl font-bold">
                {player?.image ? (
                  <img src={player.image} alt={player?.name || player?.full_name || 'Player'} className="w-full h-full rounded-full object-cover" />
                ) : (
                  (player?.name || player?.full_name || '??').split(' ').map((n: string) => n[0]).join('')
                )}
              </div>
              <div className="absolute -bottom-1 -right-1 bg-green-500 w-5 h-5 rounded-full border-2 border-slate-900" />
            </div>
            
            <div>
              <h3 className="text-xl font-bold text-white">{player?.name || player?.full_name || 'Unknown Player'}</h3>
              <p className="text-sm text-white/60">{player?.team || 'Unknown'} · {player?.position || 'N/A'}</p>
            </div>
          </div>

          {/* Injury Status */}
          {injury_status && (
            <div className="mb-4">
              <InjuryBadge
                status={injury_status.label.toLowerCase()}
                injury={injury_status.injury}
                description={injury_status.description}
                label={injury_status.label}
                color={injury_status.color}
                bg_color={injury_status.bg_color}
                text_color={injury_status.text_color}
                border_color={injury_status.border_color}
              />
            </div>
          )}

          {/* Game Info */}
          <div className="text-right">
            <p className="text-sm font-semibold text-white/90">{game.opponent}</p>
            <p className="text-xs text-white/60 mt-1">{game.time}</p>
            <p className="text-xs text-white/50">{game.location}</p>
          </div>
        </div>

        {/* Main Projection */}
        <div className="grid grid-cols-2 gap-6 mb-6">
          {/* Left: Projection Details */}
          <div className="space-y-4">
            <div className="flex items-center gap-2">
              {projection.direction === 'over' ? (
                <TrendingUp className="w-5 h-5 text-green-400" />
              ) : (
                <TrendingDown className="w-5 h-5 text-red-400" />
              )}
              <span className="text-sm font-medium text-white/70 uppercase tracking-wide">
                {projection.direction} {projection.line}
              </span>
            </div>

            <div>
              <p className="text-4xl font-bold text-white mb-1">{projection.statType}</p>
              <p className="text-sm text-white/50">Projected Line</p>
            </div>

            {/* Probability Interpretation */}
            {interpretation && (
              <div className="bg-blue-500/10 border border-blue-500/20 rounded-lg p-3 mb-3">
                <p className="text-xs text-white/80 leading-relaxed">
                  {interpretation}
                </p>
              </div>
            )}

            {/* Quick Summary */}
            <p className="text-sm text-white/70 leading-relaxed">
              {explanation.summary}
            </p>
          </div>

          {/* Right: Confidence Dial */}
          <div className="flex items-center justify-center">
            <ConfidenceDial 
              probability={projection.probability} 
              size="md" 
              showLabel={true}
            />
          </div>
        </div>

        {/* Key Factors */}
        <div className="mb-6">
          <h4 className="text-sm font-semibold text-white/80 mb-3 flex items-center gap-2">
            <span className="w-1 h-4 bg-blue-500 rounded-full" />
            Key Factors
          </h4>
          <div className="grid grid-cols-3 gap-3">
            {factors.map((factor, index) => (
              <motion.div
                key={index}
                initial={{ opacity: 0, scale: 0.9 }}
                animate={{ opacity: 1, scale: 1 }}
                transition={{ delay: index * 0.1 }}
                className={`p-3 rounded-xl border ${
                  factor.impact > 0 
                    ? 'bg-green-500/10 border-green-500/30' 
                    : 'bg-red-500/10 border-red-500/30'
                }`}
              >
                <div className="flex items-center gap-2 mb-1">
                  <div className={factor.impact > 0 ? 'text-green-400' : 'text-red-400'}>
                    {getFactorIcon(factor.icon)}
                  </div>
                  <span className="text-xs font-medium text-white/80 uppercase">
                    {factor.type}
                  </span>
                </div>
                <p className="text-xs text-white/60">{factor.description}</p>
              </motion.div>
            ))}
          </div>
        </div>

        {/* Expandable Details */}
        <div className="border-t border-white/10 pt-4">
          <button
            onClick={() => setIsExpanded(!isExpanded)}
            className="w-full flex items-center justify-between text-sm font-medium text-white/80 hover:text-white transition-colors"
          >
            <span>Detailed Analysis</span>
            {isExpanded ? (
              <ChevronUp className="w-4 h-4" />
            ) : (
              <ChevronDown className="w-4 h-4" />
            )}
          </button>

          <AnimatePresence>
            {isExpanded && (
              <motion.div
                initial={{ height: 0, opacity: 0 }}
                animate={{ height: 'auto', opacity: 1 }}
                exit={{ height: 0, opacity: 0 }}
                transition={{ duration: 0.3 }}
                className="overflow-hidden"
              >
                <div className="pt-4 space-y-3">
                  <p className="text-sm text-white/70 leading-relaxed">
                    {explanation.details}
                  </p>

                  {explanation.keyPoints && (
                    <div className="space-y-2">
                      <p className="text-xs font-semibold text-white/60 uppercase">Key Points:</p>
                      {explanation.keyPoints.map((point, index) => (
                        <div key={index} className="flex items-start gap-2">
                          <div className="w-1.5 h-1.5 rounded-full bg-blue-400 mt-1.5" />
                          <p className="text-sm text-white/60 flex-1">{point}</p>
                        </div>
                      ))}
                    </div>
                  )}

                  {explanation.concept && (
                    <div className="mt-4 p-3 bg-purple-500/10 border border-purple-500/20 rounded-lg">
                      <p className="text-xs font-semibold text-purple-300 mb-1">🏀 Basketball Concept:</p>
                      <p className="text-xs font-medium text-white/90 mb-2">{explanation.concept}</p>
                      {explanation.concept_explanation && (
                        <p className="text-xs text-white/70">{explanation.concept_explanation}</p>
                      )}
                    </div>
                  )}

                  {/* Emotional State */}
                  {emotional_state && (
                    <div className="mt-4">
                      <EmotionIndicator {...emotional_state} />
                    </div>
                  )}

                  {/* Learning Opportunity - Quiz */}
                  {explanation.concept && (
                    <div className="mt-4 p-4 bg-gradient-to-br from-purple-500/10 to-blue-500/10 border border-purple-500/20 rounded-lg">
                      <div className="flex items-center gap-2 mb-2">
                        <Brain className="w-4 h-4 text-purple-400" />
                        <p className="text-xs font-semibold text-purple-300">Test Your Knowledge</p>
                      </div>
                      <p className="text-xs text-white/70 mb-3">
                        Want to learn more about <strong>{explanation.concept}</strong>?
                      </p>
                      <a
                        href={`/learn?concept=${encodeURIComponent(explanation.concept.toLowerCase().replace(/\s+/g, '_'))}`}
                        className="inline-flex items-center gap-2 px-3 py-2 bg-purple-600/20 hover:bg-purple-600/30 text-purple-300 rounded-lg text-xs font-medium transition-colors border border-purple-500/30"
                      >
                        <BookOpen className="w-3 h-3" />
                        Take a Quiz
                      </a>
                    </div>
                  )}

                  {/* Educational Components */}
                  <div className="mt-6 space-y-4">
                    {/* Formula Breakdown */}
                    {projection.formula_breakdown ? (
                      <FormulaBreakdown
                        playerName={player?.name || player?.full_name || 'Player'}
                        statType={projection.statType}
                        median={projection.formula_breakdown.median || projection.line}
                        floor={projection.formula_breakdown.floor || projection.line * 0.8}
                        ceiling={projection.formula_breakdown.ceiling || projection.line * 1.2}
                        components={{
                          minutes: projection.formula_breakdown.components?.minutes || 35.0,
                          pace: projection.formula_breakdown.components?.pace || 98.9,
                          usageRate: projection.formula_breakdown.components?.usage_rate || 31.2,
                          efficiency: projection.formula_breakdown.components?.efficiency || 1.16,
                        }}
                        explanation={`Based on recent playing time patterns${injury_status ? ' and injury status' : ''}.${projection.formula_breakdown.variance?.consistency_rating ? ` Consistency: ${projection.formula_breakdown.variance.consistency_rating}` : ''}`}
                      />
                    ) : (
                      <FormulaBreakdown
                        playerName={player?.name || player?.full_name || 'Player'}
                        statType={projection.statType}
                        median={projection.line}
                        components={{
                          minutes: 35.0,
                          pace: 98.9,
                          usageRate: 31.2,
                          efficiency: 1.16,
                        }}
                        explanation="Based on recent playing time patterns and injury status"
                      />
                    )}

                    {/* ML Insights */}
                    {ml_insight && (
                      <MLInsights
                        mlPrediction={ml_insight.prediction}
                        traditionalPrediction={ml_insight.traditional}
                        difference={ml_insight.difference}
                        explanation={ml_insight.explanation}
                        topFactors={ml_insight.top_factors}
                        statType={projection.statType}
                      />
                    )}

                    {/* Why Explanation */}
                    <WhyExplanation
                      probability={projection.probability}
                      factors={factors}
                      statisticalExplanation={`The probability is calculated using a normal distribution based on the median projection (${projection.line} ${projection.statType.toLowerCase()}) and historical variance. P(X > ${projection.line}) = ${projection.probability}%`}
                    />
                  </div>
                </div>
              </motion.div>
            )}
          </AnimatePresence>
        </div>
      </div>
    </motion.div>
  );
}

// Example showcase component
export function ProjectionCardShowcase() {
  const sampleProjection = {
    player: {
      name: "LeBron James",
      team: "Lakers",
      position: "SF",
    },
    projection: {
      statType: "Points",
      line: 27.5,
      probability: 78,
      direction: 'over' as const,
    },
    factors: [
      {
        type: "Pace",
        impact: 0.8,
        description: "Fast-paced matchup favors scoring",
        icon: "pace",
      },
      {
        type: "Rest",
        impact: 0.6,
        description: "3 days rest since last game",
        icon: "fatigue",
      },
      {
        type: "Matchup",
        impact: 0.7,
        description: "Opponent weak vs forwards",
        icon: "matchup",
      },
    ],
    explanation: {
      summary: "LeBron has excellent conditions for a high-scoring game tonight. The pace advantage and favorable matchup create strong upside.",
      details: "The Lakers are expected to play at one of their fastest paces of the season against a team that ranks 28th in defensive efficiency against forwards. LeBron has averaged 31.2 points in his last 5 games when playing on 3+ days rest, and this opponent has allowed 30+ points to opposing forwards in 7 of their last 10 games.",
      keyPoints: [
        "Lakers projected to play at 104.5 pace (season high)",
        "Opponent allows 118.3 points per 100 possessions vs forwards",
        "LeBron shooting 54% from the field over last 10 games",
        "Home court advantage with crowd energy expected",
      ],
    },
    game: {
      opponent: "Trail Blazers",
      time: "10:00 PM ET",
      location: "Crypto.com Arena",
    },
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-950 via-purple-950 to-slate-950 p-8">
      <div className="max-w-4xl mx-auto">
        <h1 className="text-4xl font-bold text-white mb-8 text-center">
          Projection Card Component
        </h1>
        
        <ProjectionCard {...sampleProjection} />
      </div>
    </div>
  );
}
