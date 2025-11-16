'use client';

import React from 'react';
import { motion } from 'framer-motion';
import { BookOpen, Sparkles } from 'lucide-react';

interface GameNarrativeProps {
  title: string;
  story: string;
  gameInfo?: {
    homeTeam: string;
    awayTeam: string;
    finalScore: string;
  };
}

export default function GameNarrative({
  title,
  story,
  gameInfo
}: GameNarrativeProps) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      className="bg-gradient-to-br from-purple-950/50 to-blue-950/50 backdrop-blur-xl rounded-2xl p-8 border border-white/10"
    >
      {/* Header */}
      <div className="flex items-start gap-4 mb-6">
        <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-purple-500 to-blue-600 flex items-center justify-center flex-shrink-0">
          <BookOpen className="w-6 h-6 text-white" />
        </div>
        <div className="flex-1">
          <h2 className="text-2xl font-bold text-white mb-2">{title}</h2>
          {gameInfo && (
            <p className="text-sm text-white/60">
              {gameInfo.awayTeam} @ {gameInfo.homeTeam} • {gameInfo.finalScore}
            </p>
          )}
        </div>
        <div className="text-2xl">
          <Sparkles className="w-6 h-6 text-purple-400" />
        </div>
      </div>

      {/* Story Content */}
      <div className="prose prose-invert max-w-none">
        <p className="text-white/80 leading-relaxed text-base whitespace-pre-line">
          {story}
        </p>
      </div>

      {/* Decorative elements */}
      <div className="mt-6 pt-6 border-t border-white/10">
        <div className="flex items-center gap-2 text-xs text-white/40">
          <Sparkles className="w-3 h-3" />
          <span>AI-generated narrative based on game data</span>
        </div>
      </div>
    </motion.div>
  );
}

