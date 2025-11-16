'use client';

import React, { useEffect, useState } from 'react';
import { motion } from 'framer-motion';
import ProjectionCard from './ProjectionCard';
import { Loader2, AlertCircle, ArrowLeft } from 'lucide-react';

interface ProjectionDetailsProps {
  playerName: string;
  playerId: string;
  statType?: string;
  onBack?: () => void;
}

export default function ProjectionDetails({ playerName, playerId, statType = 'points', onBack }: ProjectionDetailsProps) {
  const [projection, setProjection] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const fetchProjection = async () => {
      try {
        setLoading(true);
        const response = await fetch(
          `http://localhost:8000/api/projections/player/${encodeURIComponent(playerName)}?stat_type=${statType}`
        );
        
        if (response.ok) {
          const data = await response.json();
          console.log('✅ Fetched projection:', data);
          setProjection(data);
          setError(null);
        } else {
          const errorData = await response.json().catch(() => ({ detail: 'Failed to fetch projection' }));
          setError(errorData.detail || 'Failed to fetch projection');
        }
      } catch (err) {
        console.error('❌ Error fetching projection:', err);
        setError('Error loading projection. Please try again.');
      } finally {
        setLoading(false);
      }
    };

    if (playerName) {
      fetchProjection();
    }
  }, [playerName, statType]);

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <div className="text-center">
          <Loader2 className="w-8 h-8 text-blue-400 animate-spin mx-auto mb-4" />
          <p className="text-white/60">Loading projection for {playerName}...</p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <div className="text-center bg-red-500/10 border border-red-500/30 rounded-xl p-6">
          <AlertCircle className="w-8 h-8 text-red-400 mx-auto mb-4" />
          <p className="text-white mb-4">{error}</p>
          {onBack && (
            <button
              onClick={onBack}
              className="px-4 py-2 bg-blue-500/20 hover:bg-blue-500/30 text-blue-400 rounded-lg transition-colors"
            >
              Go Back
            </button>
          )}
        </div>
      </div>
    );
  }

  if (!projection) {
    return (
      <div className="text-center py-12">
        <p className="text-white/60">No projection data available</p>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {onBack && (
        <motion.button
          initial={{ opacity: 0, x: -20 }}
          animate={{ opacity: 1, x: 0 }}
          onClick={onBack}
          className="flex items-center gap-2 text-white/60 hover:text-white transition-colors mb-4"
        >
          <ArrowLeft className="w-5 h-5" />
          <span>Back to Player Selection</span>
        </motion.button>
      )}
      
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
      >
        <ProjectionCard
          player={{
            name: projection.player?.full_name || projection.player?.name || playerName,
            team: projection.player?.team || 'Unknown',
            position: projection.player?.position || 'N/A',
            image: projection.player?.image
          }}
          projection={{
            statType: projection.projection?.stat_type || statType,
            line: projection.projection?.line || 0,
            probability: projection.projection?.probability || 50,
            direction: projection.projection?.direction || 'over',
            formula_breakdown: projection.formula_breakdown || projection.projection?.formula_breakdown
          }}
          factors={projection.factors || []}
          explanation={projection.explanation || {
            summary: `Projection for ${projection.player?.full_name || playerName}`,
            details: 'No detailed explanation available.'
          }}
          game={projection.game_context ? {
            opponent: projection.game_context.opponent || 'TBD',
            time: projection.game_context.time || 'TBD',
            location: projection.game_context.location || 'Arena'
          } : projection.game || {
            opponent: 'TBD',
            time: 'TBD',
            location: 'Arena'
          }}
          emotional_state={projection.emotional_state}
          interpretation={projection.projection?.interpretation || projection.interpretation}
          injury_status={projection.injury_status}
          ml_insight={projection.ml_insight}
        />
      </motion.div>
    </div>
  );
}

