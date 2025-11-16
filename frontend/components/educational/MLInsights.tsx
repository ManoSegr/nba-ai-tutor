'use client';

import React from 'react';
import { motion } from 'framer-motion';
import { Brain, TrendingUp, TrendingDown, Minus, Sparkles, BarChart3 } from 'lucide-react';
import StatTooltip from './StatTooltip';

interface MLInsightsProps {
  mlPrediction: number;
  traditionalPrediction: number;
  difference: number;
  explanation?: string;
  topFactors?: string[];
  statType: string;
}

export default function MLInsights({
  mlPrediction,
  traditionalPrediction,
  difference,
  explanation,
  topFactors,
  statType,
}: MLInsightsProps) {
  const isMLHigher = difference > 0;
  const isSignificant = Math.abs(difference) >= 1.0;
  const percentageDiff = ((difference / traditionalPrediction) * 100).toFixed(1);

  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      className="bg-gradient-to-br from-purple-900/20 to-blue-900/20 border border-purple-500/30 rounded-lg p-4 space-y-4"
    >
      {/* Header */}
      <div className="flex items-center gap-2">
        <div className="p-2 bg-purple-500/20 rounded-lg">
          <Brain className="w-5 h-5 text-purple-400" />
        </div>
        <div>
          <h4 className="text-sm font-semibold text-white">ML Model Insights</h4>
          <p className="text-xs text-white/60">Machine Learning Analysis</p>
        </div>
      </div>

      {/* Comparison Cards */}
      <div className="grid grid-cols-2 gap-3">
        {/* Traditional Prediction */}
        <div className="bg-slate-800/50 rounded-lg p-3 border border-slate-700/50">
          <div className="flex items-center gap-2 mb-2">
            <BarChart3 className="w-4 h-4 text-blue-400" />
            <span className="text-xs text-white/70">Traditional</span>
          </div>
          <p className="text-xl font-bold text-white">
            {traditionalPrediction.toFixed(1)}
          </p>
          <p className="text-xs text-white/50 mt-1">{statType.toLowerCase()}</p>
        </div>

        {/* ML Prediction */}
        <div className="bg-purple-900/30 rounded-lg p-3 border border-purple-500/30">
          <div className="flex items-center gap-2 mb-2">
            <Sparkles className="w-4 h-4 text-purple-400" />
            <span className="text-xs text-white/70">ML Model</span>
          </div>
          <p className="text-xl font-bold text-purple-300">
            {mlPrediction.toFixed(1)}
          </p>
          <p className="text-xs text-white/50 mt-1">{statType.toLowerCase()}</p>
        </div>
      </div>

      {/* Difference Badge */}
      {isSignificant && (
        <div
          className={`flex items-center gap-2 p-3 rounded-lg ${
            isMLHigher
              ? 'bg-green-500/10 border border-green-500/30'
              : 'bg-orange-500/10 border border-orange-500/30'
          }`}
        >
          {isMLHigher ? (
            <TrendingUp className="w-4 h-4 text-green-400" />
          ) : (
            <TrendingDown className="w-4 h-4 text-orange-400" />
          )}
          <div className="flex-1">
            <p className="text-sm font-medium text-white">
              ML {isMLHigher ? 'higher' : 'lower'} by {Math.abs(difference).toFixed(1)} points
            </p>
            <p className="text-xs text-white/60">
              ({percentageDiff}% {isMLHigher ? 'more' : 'less'} optimistic)
            </p>
          </div>
        </div>
      )}

      {/* Agreement Badge (when difference is small) */}
      {!isSignificant && (
        <div className="flex items-center gap-2 p-3 rounded-lg bg-blue-500/10 border border-blue-500/30">
          <Minus className="w-4 h-4 text-blue-400" />
          <div className="flex-1">
            <p className="text-sm font-medium text-white">
              ML model agrees with traditional projection
            </p>
            <p className="text-xs text-white/60">
              Difference: {Math.abs(difference).toFixed(1)} points
            </p>
          </div>
        </div>
      )}

      {/* Explanation */}
      {explanation && (
        <div className="bg-slate-800/30 rounded-lg p-3 border border-slate-700/30">
          <p className="text-xs text-white/70 leading-relaxed">{explanation}</p>
        </div>
      )}

      {/* Top Factors */}
      {topFactors && topFactors.length > 0 && (
        <div className="space-y-2">
          <p className="text-xs font-medium text-white/70">Top ML Factors:</p>
          <div className="flex flex-wrap gap-2">
            {topFactors.slice(0, 5).map((factor, idx) => (
              <span
                key={idx}
                className="px-2 py-1 bg-purple-500/20 border border-purple-500/30 rounded text-xs text-purple-300"
              >
                {factor.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase())}
              </span>
            ))}
          </div>
        </div>
      )}

      {/* Info Tooltip */}
      <div className="flex items-start gap-2 text-xs text-white/50 pt-2 border-t border-white/10">
        <StatTooltip
          term="ML Model"
          definition="Machine learning models analyze 30+ features (player stats, game context, historical patterns) to make predictions. When ML differs significantly from traditional projections, it often indicates non-obvious patterns in the data."
        >
          <span className="text-purple-400 hover:text-purple-300 cursor-help underline">
            How does ML work?
          </span>
        </StatTooltip>
      </div>
    </motion.div>
  );
}

