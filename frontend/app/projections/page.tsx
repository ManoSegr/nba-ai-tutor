'use client';

import React, { useState } from 'react';
import { motion } from 'framer-motion';
import { GamesList, PlayerSelection } from '../../components/games';
import ProjectionDetails from '../../components/projections/ProjectionDetails';
import { TrendingUp, Info } from 'lucide-react';

type ViewState = 'games' | 'players' | 'projection';

export default function ProjectionsPage() {
  const [viewState, setViewState] = useState<ViewState>('games');
  const [selectedGameId, setSelectedGameId] = useState<string | null>(null);
  const [selectedPlayer, setSelectedPlayer] = useState<{ name: string; id: string } | null>(null);
  const [statType, setStatType] = useState<string>('points');

  const handleGameSelect = (gameId: string) => {
    setSelectedGameId(gameId);
    setViewState('players');
  };

  const handlePlayerSelect = (playerName: string, playerId: string) => {
    setSelectedPlayer({ name: playerName, id: playerId });
    setViewState('projection');
  };

  const handleBackToGames = () => {
    setViewState('games');
    setSelectedGameId(null);
    setSelectedPlayer(null);
  };

  const handleBackToPlayers = () => {
    setViewState('players');
    setSelectedPlayer(null);
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-950 via-purple-950 to-slate-950 p-8">
      <div className="max-w-7xl mx-auto">
        {/* Header */}
        <motion.div
          initial={{ opacity: 0, y: -20 }}
          animate={{ opacity: 1, y: 0 }}
          className="text-center mb-12"
        >
          <h1 className="text-5xl font-bold text-white mb-4">
            NBA Projections
          </h1>
          <p className="text-xl text-white/70">
            AI-powered probability analysis
          </p>
        </motion.div>

        {/* Info Banner */}
        <motion.div
          initial={{ opacity: 0, y: -10 }}
          animate={{ opacity: 1, y: 0 }}
          className="bg-blue-500/10 border border-blue-500/30 rounded-xl p-4 mb-8 flex items-start gap-3"
        >
          <Info className="w-5 h-5 text-blue-400 flex-shrink-0 mt-0.5" />
          <div className="flex-1">
            <p className="text-white text-sm">
              <strong>Probability Analysis:</strong> These projections show the statistical probability of outcomes based on data analysis. 
              This is educational information, not betting advice. All probabilities are estimates based on historical data and game context.
            </p>
          </div>
        </motion.div>

        {/* Main Content */}
        <motion.div
          key={viewState}
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.3 }}
        >
          {viewState === 'games' && (
            <div>
              <div className="flex items-center gap-3 mb-6">
                <TrendingUp className="w-6 h-6 text-blue-400" />
                <h2 className="text-3xl font-bold text-white">Select a Game</h2>
              </div>
              <GamesList onGameSelect={handleGameSelect} />
            </div>
          )}

          {viewState === 'players' && selectedGameId && (
            <div>
              <div className="flex items-center gap-3 mb-6">
                <button
                  onClick={handleBackToGames}
                  className="text-white/60 hover:text-white transition-colors"
                >
                  ← Back to Games
                </button>
              </div>
              <PlayerSelection
                gameId={selectedGameId}
                onPlayerSelect={handlePlayerSelect}
              />
            </div>
          )}

          {viewState === 'projection' && selectedPlayer && (
            <div>
              <div className="flex items-center gap-3 mb-6">
                <button
                  onClick={handleBackToPlayers}
                  className="text-white/60 hover:text-white transition-colors"
                >
                  ← Back to Players
                </button>
              </div>
              <ProjectionDetails
                playerName={selectedPlayer.name}
                playerId={selectedPlayer.id}
                statType={statType}
                onBack={handleBackToPlayers}
              />
            </div>
          )}
        </motion.div>

        {/* Navigation */}
        <div className="mt-8 text-center">
          <a 
            href="/"
            className="text-white/60 hover:text-white transition-colors"
          >
            ← Back to Home
          </a>
        </div>
      </div>
    </div>
  );
}
