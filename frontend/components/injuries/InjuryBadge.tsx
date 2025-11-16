'use client';

import React from 'react';
import { AlertCircle, Info } from 'lucide-react';

interface InjuryBadgeProps {
  status: string;
  injury: string;
  description?: string;
  label?: string;
  color?: string;
  bg_color?: string;
  text_color?: string;
  border_color?: string;
}

export default function InjuryBadge({
  status,
  injury,
  description,
  label,
  color = 'yellow',
}: InjuryBadgeProps) {
  const displayLabel = label || status.toUpperCase();
  
  // Map status to actual Tailwind classes (static for proper compilation)
  const getStatusStyles = () => {
    const lowerStatus = status.toLowerCase();
    
    if (lowerStatus === 'out') {
      return {
        bg: 'bg-red-500/20',
        text: 'text-red-400',
        border: 'border-red-500/30',
        icon: 'text-red-400'
      };
    } else if (lowerStatus === 'doubtful') {
      return {
        bg: 'bg-orange-500/20',
        text: 'text-orange-400',
        border: 'border-orange-500/30',
        icon: 'text-orange-400'
      };
    } else if (lowerStatus === 'questionable') {
      return {
        bg: 'bg-yellow-500/20',
        text: 'text-yellow-400',
        border: 'border-yellow-500/30',
        icon: 'text-yellow-400'
      };
    } else if (lowerStatus === 'probable') {
      return {
        bg: 'bg-blue-500/20',
        text: 'text-blue-400',
        border: 'border-blue-500/30',
        icon: 'text-blue-400'
      };
    }
    
    // Default (questionable)
    return {
      bg: 'bg-yellow-500/20',
      text: 'text-yellow-400',
      border: 'border-yellow-500/30',
      icon: 'text-yellow-400'
    };
  };
  
  const styles = getStatusStyles();
  
  return (
    <div className={`${styles.bg} ${styles.border} border rounded-lg p-3 mb-3`}>
      <div className="flex items-start gap-2">
        <AlertCircle className={`w-5 h-5 ${styles.icon} flex-shrink-0 mt-0.5`} />
        <div className="flex-1">
          <div className="flex items-center gap-2 mb-1">
            <span className={`text-xs font-bold ${styles.text}`}>
              {displayLabel}
            </span>
            <span className={`text-xs ${styles.text} font-medium`}>
              {injury}
            </span>
          </div>
          {description && (
            <p className="text-xs text-white/70">
              {description}
            </p>
          )}
        </div>
      </div>
    </div>
  );
}

