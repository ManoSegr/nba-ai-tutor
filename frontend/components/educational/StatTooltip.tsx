'use client';

import React, { useState } from 'react';
import { Info } from 'lucide-react';

interface StatTooltipProps {
  statName: string;
  explanation: string;
  example?: string;
  children: React.ReactNode;
}

export default function StatTooltip({ statName, explanation, example, children }: StatTooltipProps) {
  const [isHovered, setIsHovered] = useState(false);

  return (
    <div className="relative inline-block">
      <div
        className="inline-flex items-center gap-1 cursor-help"
        onMouseEnter={() => setIsHovered(true)}
        onMouseLeave={() => setIsHovered(false)}
      >
        {children}
        <Info className="w-4 h-4 text-blue-400 hover:text-blue-300 transition-colors" />
      </div>

      {isHovered && (
        <div className="absolute z-50 bottom-full left-1/2 transform -translate-x-1/2 mb-2 w-64 bg-slate-900 border border-blue-500/30 rounded-lg p-3 shadow-xl">
          <div className="absolute bottom-0 left-1/2 transform -translate-x-1/2 translate-y-1/2 rotate-45 w-2 h-2 bg-slate-900 border-r border-b border-blue-500/30"></div>
          
          <h5 className="text-sm font-semibold text-white mb-1">{statName}</h5>
          <p className="text-xs text-white/80 mb-2">{explanation}</p>
          
          {example && (
            <div className="text-xs text-blue-400 bg-blue-500/10 rounded p-2 mt-2">
              <strong>Example:</strong> {example}
            </div>
          )}
        </div>
      )}
    </div>
  );
}

// Predefined tooltips for common stats
export const STAT_TOOLTIPS = {
  'True Shooting %': {
    explanation: 'A shooting efficiency metric that accounts for 2-pointers, 3-pointers, and free throws. More accurate than field goal % because it weights 3-pointers correctly.',
    example: 'A player who shoots 50% from 3PT and 50% from 2PT has a higher TS% than someone who shoots 50% from 2PT only.'
  },
  'Usage Rate': {
    explanation: 'The percentage of team possessions a player uses when on the court. Includes field goal attempts, free throw attempts, and turnovers.',
    example: 'A player with 30% usage rate uses about 1 out of every 3 possessions when playing.'
  },
  'Game Pace': {
    explanation: 'The number of possessions per 48 minutes a team averages. Faster pace = more scoring opportunities for all players.',
    example: 'A game with 105 pace means ~105 possessions per team, while 95 pace means fewer opportunities.'
  },
  'Effective FG%': {
    explanation: 'Field goal percentage adjusted for 3-pointers. Formula: (FG + 0.5 × 3P) / FGA. Accounts for the extra value of 3-pointers.',
    example: 'A player who makes 4/10 2PT and 3/10 3PT has eFG% of 55% (better than 35% FG%).'
  },
  'Defensive Rating': {
    explanation: 'Points allowed per 100 possessions. Lower is better. Shows how well a team defends.',
    example: 'A team with 105 defensive rating allows 105 points per 100 possessions (elite defense).'
  },
  'Minutes Volatility': {
    explanation: 'How much a player\'s minutes might vary from their average. Factors include injuries, blowouts, and rest.',
    example: 'A player averaging 30 min might play 25-35 min depending on game situation.'
  },
};

