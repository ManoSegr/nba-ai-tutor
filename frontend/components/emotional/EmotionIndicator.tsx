'use client';

import React from 'react';
import { motion } from 'framer-motion';

interface EmotionIndicatorProps {
  state: string;
  confidence: number;
  focus: number;
  pressure: number;
  energy: number;
  icon: string;
  color: string;
  description?: string;
}

export default function EmotionIndicator({
  state,
  confidence,
  focus,
  pressure,
  energy,
  icon,
  color,
  description
}: EmotionIndicatorProps) {
  const getStateLabel = (state: string) => {
    const labels: { [key: string]: string } = {
      "confident": "Confident",
      "focused": "Focused",
      "nervous": "Nervous",
      "frustrated": "Frustrated",
      "relaxed": "Relaxed"
    };
    return labels[state] || state;
  };

  return (
    <motion.div
      initial={{ opacity: 0, scale: 0.9 }}
      animate={{ opacity: 1, scale: 1 }}
      className="bg-white/5 backdrop-blur-xl rounded-xl p-6 border border-white/10"
    >
      <div className="flex items-center gap-4 mb-6">
        <div
          className="w-16 h-16 rounded-full flex items-center justify-center text-3xl"
          style={{ backgroundColor: `${color}20`, border: `2px solid ${color}` }}
        >
          {icon}
        </div>
        <div>
          <h3 className="text-lg font-semibold text-white mb-1">
            Player Emotion
          </h3>
          <p
            className="text-sm font-medium"
            style={{ color }}
          >
            {getStateLabel(state)}
          </p>
        </div>
      </div>

      <div className="space-y-3">
        <EmotionBar label="Confidence" value={confidence} color={color} />
        <EmotionBar label="Focus" value={focus} color={color} />
        <EmotionBar label="Pressure" value={pressure} color={color} />
        <EmotionBar label="Energy" value={energy} color={color} />
        
        {description && (
          <div className="mt-4 pt-4 border-t border-white/10">
            <p className="text-xs text-white/70 leading-relaxed">{description}</p>
          </div>
        )}
      </div>
    </motion.div>
  );
}

function EmotionBar({ label, value, color }: { label: string; value: number; color: string }) {
  return (
    <div>
      <div className="flex justify-between items-center mb-1">
        <span className="text-xs text-white/60">{label}</span>
        <span className="text-xs font-semibold text-white">{Math.round(value)}%</span>
      </div>
      <div className="h-2 bg-white/10 rounded-full overflow-hidden">
        <motion.div
          initial={{ width: 0 }}
          animate={{ width: `${value}%` }}
          transition={{ duration: 1, ease: "easeOut" }}
          className="h-full rounded-full"
          style={{ backgroundColor: color }}
        />
      </div>
    </div>
  );
}

