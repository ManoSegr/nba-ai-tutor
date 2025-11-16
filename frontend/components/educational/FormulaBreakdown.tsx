'use client';

import React, { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Calculator, ChevronDown, ChevronUp, Info, ExternalLink } from 'lucide-react';
import StatTooltip, { STAT_TOOLTIPS } from './StatTooltip';
import Link from 'next/link';

interface FormulaBreakdownProps {
  playerName: string;
  statType: string;
  median: number;
  floor?: number;
  ceiling?: number;
  components?: {
    minutes?: number;
    pace?: number;
    usageRate?: number;
    efficiency?: number;
  };
  explanation?: string;
}

export default function FormulaBreakdown({
  playerName,
  statType,
  median,
  floor,
  ceiling,
  components,
  explanation,
}: FormulaBreakdownProps) {
  const [isExpanded, setIsExpanded] = useState(false);

  // Default values if not provided
  const minutes = components?.minutes || 35.0;
  const pace = components?.pace || 98.9;
  const usageRate = components?.usageRate || 31.2;
  const efficiency = components?.efficiency || 1.16;

  // Calculate pace multiplier (pace/48)
  const paceMultiplier = pace / 48;
  const usageRateDecimal = usageRate / 100;

  // Calculate result
  const calculatedResult = minutes * paceMultiplier * usageRateDecimal * efficiency;

  return (
    <div className="bg-slate-800/50 rounded-xl border border-white/10 p-4">
      {/* Header */}
      <button
        onClick={() => setIsExpanded(!isExpanded)}
        className="w-full flex items-center justify-between text-left"
      >
        <div className="flex items-center gap-2">
          <Calculator className="w-5 h-5 text-blue-400" />
          <h4 className="text-lg font-semibold text-white">How We Calculated This</h4>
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
            {/* Formula Explanation */}
            <div className="bg-slate-900/50 rounded-lg p-4 border border-blue-500/20">
              <p className="text-sm text-white/80 mb-3">
                We use a <strong className="text-blue-400">usage-based projection formula</strong> that considers:
              </p>
              <div className="font-mono text-sm text-white/90 space-y-1">
                <div>Projection = Minutes × (Pace/48) × Usage% × Efficiency</div>
              </div>
            </div>

            {/* Step-by-Step Calculation */}
            <div className="space-y-3">
              <h5 className="text-sm font-semibold text-white/90 flex items-center gap-2">
                <span className="w-6 h-6 rounded-full bg-blue-500/20 flex items-center justify-center text-xs text-blue-400">
                  1
                </span>
                <StatTooltip
                  statName="Minutes Projection"
                  explanation="Expected playing time based on recent averages, injury status, matchup, and rest days. Minutes directly affect projection because more time = more opportunities."
                  example={`${playerName} is projected for ${minutes.toFixed(1)} minutes based on recent playing patterns.`}
                >
                  <span>Minutes Projection</span>
                </StatTooltip>
              </h5>
              <div className="ml-8 bg-slate-900/30 rounded-lg p-3">
                <div className="flex items-center justify-between mb-2">
                  <span className="text-sm text-white/70">Expected Playing Time</span>
                  <span className="text-lg font-bold text-white">{minutes.toFixed(1)} min</span>
                </div>
                {explanation && (
                  <p className="text-xs text-white/60 mt-2 flex items-start gap-2">
                    <Info className="w-4 h-4 mt-0.5 flex-shrink-0" />
                    {explanation}
                  </p>
                )}
              </div>

              <h5 className="text-sm font-semibold text-white/90 flex items-center gap-2 mt-4">
                <span className="w-6 h-6 rounded-full bg-blue-500/20 flex items-center justify-center text-xs text-blue-400">
                  2
                </span>
                Game Pace
              </h5>
              <div className="ml-8 bg-slate-900/30 rounded-lg p-3">
                <div className="flex items-center justify-between mb-2">
                  <span className="text-sm text-white/70">Possessions per 48 minutes</span>
                  <span className="text-lg font-bold text-white">{pace.toFixed(1)}</span>
                </div>
                <div className="text-xs text-white/60 mt-2">
                  Pace Multiplier: {pace.toFixed(1)} ÷ 48 = <strong className="text-blue-400">{paceMultiplier.toFixed(3)}</strong>
                </div>
                <p className="text-xs text-white/60 mt-2 flex items-start gap-2">
                  <Info className="w-4 h-4 mt-0.5 flex-shrink-0" />
                  Faster pace = more scoring opportunities. This is calculated from both teams' average pace.
                </p>
              </div>

              <h5 className="text-sm font-semibold text-white/90 flex items-center gap-2 mt-4">
                <span className="w-6 h-6 rounded-full bg-blue-500/20 flex items-center justify-center text-xs text-blue-400">
                  3
                </span>
                <StatTooltip
                  statName="Usage Rate"
                  explanation={STAT_TOOLTIPS['Usage Rate']?.explanation || "The percentage of team possessions a player uses when on the court. Includes field goal attempts, free throw attempts, and turnovers."}
                  example={STAT_TOOLTIPS['Usage Rate']?.example || "A player with 30% usage rate uses about 1 out of every 3 possessions when playing."}
                >
                  <span>Usage Rate</span>
                </StatTooltip>
              </h5>
              <div className="ml-8 bg-slate-900/30 rounded-lg p-3">
                <div className="flex items-center justify-between mb-2">
                  <span className="text-sm text-white/70">Share of team possessions</span>
                  <span className="text-lg font-bold text-white">{usageRate.toFixed(1)}%</span>
                </div>
                <div className="text-xs text-white/60 mt-2">
                  Usage Rate: {usageRate.toFixed(1)}% = <strong className="text-blue-400">{usageRateDecimal.toFixed(3)}</strong>
                </div>
                <p className="text-xs text-white/60 mt-2 flex items-start gap-2">
                  <Info className="w-4 h-4 mt-0.5 flex-shrink-0" />
                  How often {playerName} uses a possession when on the court. Higher usage = more opportunities.
                </p>
              </div>

              <h5 className="text-sm font-semibold text-white/90 flex items-center gap-2 mt-4">
                <span className="w-6 h-6 rounded-full bg-blue-500/20 flex items-center justify-center text-xs text-blue-400">
                  4
                </span>
                Efficiency
              </h5>
              <div className="ml-8 bg-slate-900/30 rounded-lg p-3">
                <div className="flex items-center justify-between mb-2">
                  <span className="text-sm text-white/70">{statType} per possession</span>
                  <span className="text-lg font-bold text-white">{efficiency.toFixed(2)}</span>
                </div>
                <p className="text-xs text-white/60 mt-2 flex items-start gap-2">
                  <Info className="w-4 h-4 mt-0.5 flex-shrink-0" />
                  How many {statType.toLowerCase()} {playerName} produces per possession used. Based on True Shooting % and recent form.
                </p>
              </div>
            </div>

            {/* Final Calculation */}
            <div className="bg-gradient-to-r from-blue-500/20 to-purple-500/20 rounded-lg p-4 border border-blue-500/30">
              <div className="flex items-center justify-between mb-3">
                <span className="text-sm font-semibold text-white/90">Final Calculation</span>
                <span className="text-2xl font-bold text-white">
                  {calculatedResult.toFixed(1)} {statType.toLowerCase()}
                </span>
              </div>
              <div className="font-mono text-sm text-white/80 space-y-1 bg-slate-900/50 rounded p-2">
                <div className="flex items-center justify-between">
                  <span>{minutes.toFixed(1)}</span>
                  <span className="text-white/40">×</span>
                </div>
                <div className="flex items-center justify-between">
                  <span>{paceMultiplier.toFixed(3)}</span>
                  <span className="text-white/40">×</span>
                </div>
                <div className="flex items-center justify-between">
                  <span>{usageRateDecimal.toFixed(3)}</span>
                  <span className="text-white/40">×</span>
                </div>
                <div className="flex items-center justify-between">
                  <span>{efficiency.toFixed(2)}</span>
                  <span className="text-white/40">=</span>
                </div>
                <div className="border-t border-white/20 pt-1 mt-1">
                  <div className="flex items-center justify-between">
                    <span className="font-bold text-blue-400">{calculatedResult.toFixed(1)}</span>
                  </div>
                </div>
              </div>
            </div>

            {/* Outcome Range */}
            {(floor || ceiling) && (
              <div className="bg-slate-900/50 rounded-lg p-4 border border-purple-500/20">
                <h5 className="text-sm font-semibold text-white/90 mb-3">Outcome Range</h5>
                <div className="space-y-2">
                  <div className="flex items-center justify-between">
                    <span className="text-xs text-white/60">Floor (10th percentile)</span>
                    <span className="text-sm font-semibold text-red-400">
                      {floor?.toFixed(1) || 'N/A'} {statType.toLowerCase()}
                    </span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-xs text-white/60">Median (50th percentile)</span>
                    <span className="text-sm font-semibold text-white">
                      {median.toFixed(1)} {statType.toLowerCase()}
                    </span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-xs text-white/60">Ceiling (90th percentile)</span>
                    <span className="text-sm font-semibold text-green-400">
                      {ceiling?.toFixed(1) || 'N/A'} {statType.toLowerCase()}
                    </span>
                  </div>
                  <p className="text-xs text-white/60 mt-3 flex items-start gap-2">
                    <Info className="w-4 h-4 mt-0.5 flex-shrink-0" />
                    The actual result will likely fall within this range. The median is the most likely outcome.
                  </p>
                </div>
              </div>
            )}
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}

