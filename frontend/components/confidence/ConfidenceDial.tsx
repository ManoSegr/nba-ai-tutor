'use client';

import React from 'react';
import { motion } from 'framer-motion';

interface ConfidenceDialProps {
  probability: number; // 0-100
  size?: 'sm' | 'md' | 'lg';
  showLabel?: boolean;
  animated?: boolean;
}

const getConfidenceLevel = (probability: number) => {
  if (probability < 55) return { level: 'Very Low', color: '#EF4444', emoji: '😬' };
  if (probability < 65) return { level: 'Low', color: '#F59E0B', emoji: '🤔' };
  if (probability < 75) return { level: 'Moderate', color: '#EAB308', emoji: '😐' };
  if (probability < 85) return { level: 'High', color: '#10B981', emoji: '😊' };
  return { level: 'Very High', color: '#059669', emoji: '🔥' };
};

const sizeConfig = {
  sm: { diameter: 120, strokeWidth: 12, fontSize: 'text-2xl', labelSize: 'text-xs' },
  md: { diameter: 180, strokeWidth: 16, fontSize: 'text-4xl', labelSize: 'text-sm' },
  lg: { diameter: 240, strokeWidth: 20, fontSize: 'text-5xl', labelSize: 'text-base' },
};

export default function ConfidenceDial({
  probability,
  size = 'md',
  showLabel = true,
  animated = true,
}: ConfidenceDialProps) {
  const config = sizeConfig[size];
  const confidence = getConfidenceLevel(probability);
  
  const radius = (config.diameter - config.strokeWidth) / 2;
  const circumference = radius * 2 * Math.PI;
  const offset = circumference - (probability / 100) * circumference;

  return (
    <div className="flex flex-col items-center gap-4">
      {/* Dial Container */}
      <div className="relative" style={{ width: config.diameter, height: config.diameter }}>
        {/* Background Circle */}
        <svg
          className="transform -rotate-90"
          width={config.diameter}
          height={config.diameter}
        >
          {/* Background track */}
          <circle
            cx={config.diameter / 2}
            cy={config.diameter / 2}
            r={radius}
            stroke="rgba(255, 255, 255, 0.1)"
            strokeWidth={config.strokeWidth}
            fill="none"
          />
          
          {/* Animated progress */}
          <motion.circle
            cx={config.diameter / 2}
            cy={config.diameter / 2}
            r={radius}
            stroke={confidence.color}
            strokeWidth={config.strokeWidth}
            fill="none"
            strokeLinecap="round"
            strokeDasharray={circumference}
            initial={{ strokeDashoffset: circumference }}
            animate={{ strokeDashoffset: animated ? offset : offset }}
            transition={{ duration: 1.5, ease: "easeOut" }}
            style={{
              filter: `drop-shadow(0 0 12px ${confidence.color}40)`,
            }}
          />
        </svg>

        {/* Center Content */}
        <div className="absolute inset-0 flex flex-col items-center justify-center">
          {/* Emoji */}
          <motion.div
            initial={{ scale: 0, rotate: -180 }}
            animate={{ scale: 1, rotate: 0 }}
            transition={{ delay: 0.5, type: "spring", stiffness: 200 }}
            className="text-4xl mb-1"
          >
            {confidence.emoji}
          </motion.div>
          
          {/* Percentage */}
          <motion.div
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.8 }}
            className={`font-bold ${config.fontSize}`}
            style={{ color: confidence.color }}
          >
            {probability}%
          </motion.div>
        </div>

        {/* Glow effect */}
        {animated && (
          <motion.div
            className="absolute inset-0 rounded-full"
            animate={{
              boxShadow: [
                `0 0 20px ${confidence.color}20`,
                `0 0 40px ${confidence.color}40`,
                `0 0 20px ${confidence.color}20`,
              ],
            }}
            transition={{ duration: 2, repeat: Infinity }}
          />
        )}
      </div>

      {/* Label */}
      {showLabel && (
        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 1 }}
          className="text-center"
        >
          <div className={`font-semibold ${config.labelSize}`} style={{ color: confidence.color }}>
            {confidence.level} Confidence
          </div>
        </motion.div>
      )}
    </div>
  );
}

// Example usage component
export function ConfidenceDialShowcase() {
  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-900 via-purple-900 to-slate-900 p-8">
      <div className="max-w-6xl mx-auto">
        <h1 className="text-4xl font-bold text-white mb-12 text-center">
          Confidence Dial Component
        </h1>
        
        <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
          {/* High Confidence */}
          <div className="bg-white/5 backdrop-blur-lg rounded-3xl p-8 border border-white/10">
            <h3 className="text-white text-lg font-semibold mb-6 text-center">
              High Confidence
            </h3>
            <ConfidenceDial probability={83} size="md" />
            <p className="text-white/60 text-sm mt-4 text-center">
              Strong indicators align for this projection
            </p>
          </div>

          {/* Moderate Confidence */}
          <div className="bg-white/5 backdrop-blur-lg rounded-3xl p-8 border border-white/10">
            <h3 className="text-white text-lg font-semibold mb-6 text-center">
              Moderate Confidence
            </h3>
            <ConfidenceDial probability={68} size="md" />
            <p className="text-white/60 text-sm mt-4 text-center">
              Mixed signals, proceed with caution
            </p>
          </div>

          {/* Low Confidence */}
          <div className="bg-white/5 backdrop-blur-lg rounded-3xl p-8 border border-white/10">
            <h3 className="text-white text-lg font-semibold mb-6 text-center">
              Low Confidence
            </h3>
            <ConfidenceDial probability={52} size="md" />
            <p className="text-white/60 text-sm mt-4 text-center">
              High uncertainty in this scenario
            </p>
          </div>
        </div>

        {/* Size variations */}
        <div className="mt-16 bg-white/5 backdrop-blur-lg rounded-3xl p-8 border border-white/10">
          <h3 className="text-white text-2xl font-semibold mb-8 text-center">
            Size Variations
          </h3>
          <div className="flex justify-around items-center">
            <div>
              <p className="text-white/60 text-sm mb-4 text-center">Small</p>
              <ConfidenceDial probability={75} size="sm" showLabel={false} />
            </div>
            <div>
              <p className="text-white/60 text-sm mb-4 text-center">Medium</p>
              <ConfidenceDial probability={75} size="md" showLabel={false} />
            </div>
            <div>
              <p className="text-white/60 text-sm mb-4 text-center">Large</p>
              <ConfidenceDial probability={75} size="lg" showLabel={false} />
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
