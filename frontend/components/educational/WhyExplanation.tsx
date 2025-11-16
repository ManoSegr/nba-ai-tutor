'use client';

import React, { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { HelpCircle, TrendingUp, TrendingDown, Minus, ChevronDown, ChevronUp, ExternalLink, BookOpen, Info } from 'lucide-react';
import Link from 'next/link';
import StatTooltip from './StatTooltip';

interface WhyExplanationProps {
  probability: number;
  factors: Array<{
    type: string;
    impact: number;
    description: string;
    icon: string;
  }>;
  statisticalExplanation?: string;
}

export default function WhyExplanation({
  probability,
  factors,
  statisticalExplanation,
}: WhyExplanationProps) {
  const [isExpanded, setIsExpanded] = useState(false);

  // Separate factors by impact
  const positiveFactors = factors.filter(f => f.impact > 0);
  const negativeFactors = factors.filter(f => f.impact < 0);
  const neutralFactors = factors.filter(f => f.impact === 0);

  const getImpactIcon = (impact: number) => {
    if (impact > 0.1) return <TrendingUp className="w-4 h-4 text-green-400" />;
    if (impact < -0.1) return <TrendingDown className="w-4 h-4 text-red-400" />;
    return <Minus className="w-4 h-4 text-white/40" />;
  };

  const getImpactColor = (impact: number) => {
    if (impact > 0.1) return 'text-green-400';
    if (impact < -0.1) return 'text-red-400';
    return 'text-white/60';
  };

  return (
    <div className="bg-slate-800/50 rounded-xl border border-white/10 p-4">
      {/* Header */}
      <button
        onClick={() => setIsExpanded(!isExpanded)}
        className="w-full flex items-center justify-between text-left"
      >
        <div className="flex items-center gap-2">
          <HelpCircle className="w-5 h-5 text-purple-400" />
          <h4 className="text-lg font-semibold text-white">
            Why {probability}% probability?
          </h4>
        </div>
        {isExpanded ? (
          <ChevronUp className="w-5 h-5 text-white/60" />
        ) : (
          <ChevronDown className="w-5 h-5 text-white/60" />
        )}
      </button>

      <AnimatePresence>
        {isExpanded && (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: 'auto' }}
            exit={{ opacity: 0, height: 0 }}
            className="mt-4 space-y-4"
          >
            {/* Statistical Explanation */}
            {statisticalExplanation && (
              <div className="bg-slate-900/50 rounded-lg p-4 border border-purple-500/20">
                <div className="flex items-center justify-between mb-2">
                  <h5 className="text-sm font-semibold text-white/90">Statistical Model</h5>
                  <StatTooltip
                    statName="Probability Calculation"
                    explanation="We use a normal distribution to calculate probability. The median projection is the center, and we calculate the probability of exceeding the line based on historical variance."
                    example="If median is 28.5 and std dev is 3.2, then P(X > 27.5) = probability that actual result exceeds 27.5."
                  >
                    <Info className="w-4 h-4 text-purple-400" />
                  </StatTooltip>
                </div>
                <p className="text-xs text-white/80">{statisticalExplanation}</p>
                <Link 
                  href="/learn" 
                  className="inline-flex items-center gap-1 text-purple-400 hover:text-purple-300 mt-3 text-xs"
                >
                  <BookOpen className="w-3 h-3" />
                  Learn more about probability <ExternalLink className="w-3 h-3" />
                </Link>
              </div>
            )}

            {/* Positive Factors */}
            {positiveFactors.length > 0 && (
              <div>
                <h5 className="text-sm font-semibold text-green-400 mb-2 flex items-center gap-2">
                  <TrendingUp className="w-4 h-4" />
                  Factors Increasing Probability ({positiveFactors.length})
                </h5>
                <div className="space-y-2">
                  {positiveFactors.map((factor, idx) => (
                    <div
                      key={idx}
                      className="bg-green-500/10 rounded-lg p-3 border border-green-500/20"
                    >
                      <div className="flex items-start justify-between mb-1">
                        <span className="text-sm font-semibold text-white">{factor.type}</span>
                        <div className="flex items-center gap-1">
                          {getImpactIcon(factor.impact)}
                          <span className={`text-xs font-semibold ${getImpactColor(factor.impact)}`}>
                            +{Math.abs(factor.impact * 100).toFixed(1)}%
                          </span>
                        </div>
                      </div>
                      <p className="text-xs text-white/70">{factor.description}</p>
                      {/* Add concept link based on factor type */}
                      {factor.type.toLowerCase().includes('pace') && (
                        <Link 
                          href="/learn?concept=pace_advantage" 
                          className="inline-flex items-center gap-1 text-green-400 hover:text-green-300 mt-2 text-xs"
                        >
                          Learn about pace advantage <ExternalLink className="w-3 h-3" />
                        </Link>
                      )}
                      {factor.type.toLowerCase().includes('matchup') && (
                        <Link 
                          href="/learn?concept=defensive_matchup" 
                          className="inline-flex items-center gap-1 text-green-400 hover:text-green-300 mt-2 text-xs"
                        >
                          Learn about matchups <ExternalLink className="w-3 h-3" />
                        </Link>
                      )}
                      {factor.type.toLowerCase().includes('rest') && (
                        <Link 
                          href="/learn?concept=rest_impact" 
                          className="inline-flex items-center gap-1 text-green-400 hover:text-green-300 mt-2 text-xs"
                        >
                          Learn about rest impact <ExternalLink className="w-3 h-3" />
                        </Link>
                      )}
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Negative Factors */}
            {negativeFactors.length > 0 && (
              <div>
                <h5 className="text-sm font-semibold text-red-400 mb-2 flex items-center gap-2">
                  <TrendingDown className="w-4 h-4" />
                  Factors Decreasing Probability ({negativeFactors.length})
                </h5>
                <div className="space-y-2">
                  {negativeFactors.map((factor, idx) => (
                    <div
                      key={idx}
                      className="bg-red-500/10 rounded-lg p-3 border border-red-500/20"
                    >
                      <div className="flex items-start justify-between mb-1">
                        <span className="text-sm font-semibold text-white">{factor.type}</span>
                        <div className="flex items-center gap-1">
                          {getImpactIcon(factor.impact)}
                          <span className={`text-xs font-semibold ${getImpactColor(factor.impact)}`}>
                            {Math.abs(factor.impact * 100).toFixed(1)}%
                          </span>
                        </div>
                      </div>
                      <p className="text-xs text-white/70">{factor.description}</p>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Neutral Factors */}
            {neutralFactors.length > 0 && (
              <div>
                <h5 className="text-sm font-semibold text-white/60 mb-2 flex items-center gap-2">
                  <Minus className="w-4 h-4" />
                  Neutral Factors ({neutralFactors.length})
                </h5>
                <div className="space-y-2">
                  {neutralFactors.map((factor, idx) => (
                    <div
                      key={idx}
                      className="bg-slate-900/30 rounded-lg p-3 border border-white/10"
                    >
                      <div className="flex items-start justify-between mb-1">
                        <span className="text-sm font-semibold text-white/80">{factor.type}</span>
                      </div>
                      <p className="text-xs text-white/60">{factor.description}</p>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Summary */}
            <div className="bg-gradient-to-r from-purple-500/20 to-blue-500/20 rounded-lg p-4 border border-purple-500/30">
              <h5 className="text-sm font-semibold text-white mb-2">Summary</h5>
              <p className="text-xs text-white/80">
                After considering all factors, the statistical model calculates a {probability}% probability.
                This means that if this game were played 100 times with similar conditions, we expect the over
                to hit approximately {probability} times.
              </p>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}

