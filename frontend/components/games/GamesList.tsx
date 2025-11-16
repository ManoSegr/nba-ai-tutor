'use client';

import React, { useEffect, useState } from 'react';
import { motion } from 'framer-motion';
import GameCard from './GameCard';
import { Loader2, AlertCircle, Calendar } from 'lucide-react';

interface Game {
  game_id: string;
  home_team_name: string;
  away_team_name: string;
  game_time: string;
  game_date: string;
  home_key_players: string[];
  away_key_players: string[];
}

interface GamesListProps {
  onGameSelect?: (gameId: string) => void;
}

export default function GamesList({ onGameSelect }: GamesListProps) {
  const [games, setGames] = useState<Game[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedGameId, setSelectedGameId] = useState<string | null>(null);

  useEffect(() => {
    const fetchGames = async () => {
      try {
        setLoading(true);
        const response = await fetch('http://localhost:8000/api/games/today');
        
        if (response.ok) {
          const data = await response.json();
          console.log('✅ Fetched games:', data);
          setGames(data.games || []);
          setError(null);
        } else {
          setError('Failed to fetch games');
        }
      } catch (err) {
        console.error('❌ Error fetching games:', err);
        setError('Error loading games. Please try again.');
      } finally {
        setLoading(false);
      }
    };

    fetchGames();
  }, []);

  const handleGameClick = (gameId: string) => {
    setSelectedGameId(gameId);
    if (onGameSelect) {
      onGameSelect(gameId);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <div className="text-center">
          <Loader2 className="w-8 h-8 text-blue-400 animate-spin mx-auto mb-4" />
          <p className="text-white/60">Loading today's games...</p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <div className="text-center bg-red-500/10 border border-red-500/30 rounded-xl p-6">
          <AlertCircle className="w-8 h-8 text-red-400 mx-auto mb-4" />
          <p className="text-white">{error}</p>
        </div>
      </div>
    );
  }

  if (games.length === 0) {
    return (
      <div className="text-center py-12 bg-white/5 rounded-xl border border-white/10">
        <Calendar className="w-12 h-12 text-white/40 mx-auto mb-4" />
        <p className="text-white/60 text-lg">No games scheduled for today</p>
        <p className="text-white/40 text-sm mt-2">Check back later for upcoming games</p>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between mb-6">
        <h2 className="text-2xl font-bold text-white">Today's Games</h2>
        <span className="text-white/60 text-sm">{games.length} game{games.length !== 1 ? 's' : ''}</span>
      </div>
      
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {games.map((game, index) => (
          <motion.div
            key={game.game_id || index}
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: index * 0.1 }}
          >
            <GameCard
              game={game}
              isSelected={selectedGameId === (game.game_id || index.toString())}
              onClick={() => handleGameClick(game.game_id || index.toString())}
            />
          </motion.div>
        ))}
      </div>
    </div>
  );
}

