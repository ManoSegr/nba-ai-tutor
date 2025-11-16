'use client';

import React, { useEffect, useState } from 'react';
import { motion } from 'framer-motion';
import { Clock, TrendingUp, User, ChevronRight } from 'lucide-react';

interface Game {
  game_id: string;
  home_team_name: string;
  away_team_name: string;
  game_time: string;
  game_date: string;
  home_key_players: string[];
  away_key_players: string[];
}

interface TopProjection {
  player_name: string;
  team: 'home' | 'away';
  stat_type: string;
  line: number;
  confidence_level: string;
  player_id: string;
}

interface GameCardProps {
  game: Game;
  isSelected?: boolean;
  onClick?: () => void;
}

export default function GameCard({ game, isSelected, onClick }: GameCardProps) {
  const [topProjections, setTopProjections] = useState<TopProjection[]>([]);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    const fetchTopProjections = async () => {
      try {
        setLoading(true);
        const gameId = game.game_id || game.home_team_name;
        const response = await fetch(`http://localhost:8000/api/games/${encodeURIComponent(gameId)}/top-projections`);
        
        if (response.ok) {
          const data = await response.json();
          setTopProjections(data.top_projections || []);
        }
      } catch (err) {
        console.error('Error fetching top projections:', err);
      } finally {
        setLoading(false);
      }
    };

    fetchTopProjections();
  }, [game]);

  const getConfidenceColor = (confidence: string) => {
    switch (confidence) {
      case 'Very High':
      case 'High':
        return 'text-green-400 bg-green-400/20 border-green-400/30';
      case 'Moderate':
        return 'text-yellow-400 bg-yellow-400/20 border-yellow-400/30';
      case 'Moderate-Low':
      case 'Low':
        return 'text-orange-400 bg-orange-400/20 border-orange-400/30';
      default:
        return 'text-white/60 bg-white/5 border-white/10';
    }
  };

  return (
    <motion.div
      className={`bg-gradient-to-br from-white/5 to-white/[0.02] rounded-xl border-2 p-6 cursor-pointer transition-all ${
        isSelected 
          ? 'border-blue-500 shadow-lg shadow-blue-500/20' 
          : 'border-white/10 hover:border-white/20'
      }`}
      onClick={onClick}
      whileHover={{ scale: 1.02 }}
      whileTap={{ scale: 0.98 }}
    >
      {/* Game Header */}
      <div className="mb-4">
        <div className="flex items-center justify-between mb-2">
          <div className="flex items-center gap-2 text-white/60">
            <Clock className="w-4 h-4" />
            <span className="text-sm">{game.game_time || 'TBD'}</span>
          </div>
          {onClick && (
            <ChevronRight className={`w-5 h-5 transition-colors ${
              isSelected ? 'text-blue-400' : 'text-white/40'
            }`} />
          )}
        </div>
        
        <div className="flex items-center justify-between">
          <div className="flex-1">
            <p className="text-white font-semibold text-lg">{game.away_team_name}</p>
            <p className="text-white/60 text-sm">@</p>
            <p className="text-white font-semibold text-lg">{game.home_team_name}</p>
          </div>
        </div>
      </div>

      {/* Top Projections Preview */}
      {loading ? (
        <div className="py-4">
          <div className="animate-pulse space-y-2">
            <div className="h-4 bg-white/10 rounded w-3/4"></div>
            <div className="h-4 bg-white/10 rounded w-1/2"></div>
          </div>
        </div>
      ) : topProjections.length > 0 ? (
        <div className="space-y-2 mt-4 pt-4 border-t border-white/10">
          <p className="text-white/60 text-xs font-medium mb-2">Top Projections ({topProjections.length})</p>
          {topProjections.slice(0, 5).map((proj, idx) => (
            <motion.div
              key={idx}
              initial={{ opacity: 0, x: -10 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ delay: idx * 0.1 }}
              className="flex items-center justify-between py-2 px-3 bg-white/5 rounded-lg"
            >
              <div className="flex items-center gap-2 flex-1">
                <User className="w-4 h-4 text-white/40" />
                <div className="flex-1 min-w-0">
                  <p className="text-white text-sm font-medium truncate">{proj.player_name}</p>
                  <p className="text-white/60 text-xs">{proj.stat_type}: {proj.line}</p>
                </div>
              </div>
              <span className={`px-2 py-1 rounded text-xs font-medium border ${getConfidenceColor(proj.confidence_level)}`}>
                {proj.confidence_level}
              </span>
            </motion.div>
          ))}
        </div>
      ) : (
        <div className="py-4 text-center">
          <p className="text-white/40 text-sm">No projections available</p>
        </div>
      )}
    </motion.div>
  );
}

