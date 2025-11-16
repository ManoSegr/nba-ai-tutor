'use client';

import React, { useState } from 'react';
import { motion } from 'framer-motion';

export default function LiveProjectionsPage() {
  const [playerName, setPlayerName] = useState('');
  const [loading, setLoading] = useState(false);
  const [projection, setProjection] = useState(null);
  const [error, setError] = useState('');

  const searchPlayer = async () => {
    if (!playerName.trim()) {
      setError('Please enter a player name');
      return;
    }

    setLoading(true);
    setError('');
    setProjection(null);

    try {
      const response = await fetch(`http://localhost:8000/api/projections/player/${encodeURIComponent(playerName)}`);
      
      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.detail || 'Player not found');
      }

      const data = await response.json();
      setProjection(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const getConfidenceColor = (confidence) => {
    const colors = {
      'Very High': 'from-emerald-500 to-green-600',
      'High': 'from-green-500 to-emerald-600',
      'Moderate': 'from-yellow-500 to-orange-500',
      'Low': 'from-orange-500 to-red-500',
      'Very Low': 'from-red-500 to-rose-600'
    };
    return colors[confidence] || colors['Moderate'];
  };

  const popularPlayers = [
    'LeBron James',
    'Stephen Curry',
    'Kevin Durant',
    'Giannis Antetokounmpo',
    'Nikola Jokic',
    'Luka Doncic'
  ];

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-950 via-purple-950 to-slate-950 p-8">
      <div className="max-w-4xl mx-auto">
        {/* Header */}
        <motion.div
          initial={{ opacity: 0, y: -20 }}
          animate={{ opacity: 1, y: 0 }}
          className="text-center mb-12"
        >
          <h1 className="text-5xl font-bold text-white mb-4">
            🏀 Live NBA Player Projections
          </h1>
          <p className="text-xl text-white/70">
            Search any NBA player to see their real-time probability analysis
          </p>
        </motion.div>

        {/* Search Box */}
        <motion.div
          initial={{ opacity: 0, scale: 0.95 }}
          animate={{ opacity: 1, scale: 1 }}
          className="bg-white/10 backdrop-blur-xl rounded-2xl p-8 border border-white/20 mb-8"
        >
          <div className="flex gap-3">
            <input
              type="text"
              value={playerName}
              onChange={(e) => setPlayerName(e.target.value)}
              onKeyPress={(e) => e.key === 'Enter' && searchPlayer()}
              placeholder="Enter player name (e.g., LeBron James)"
              className="flex-1 px-6 py-4 bg-white/10 border border-white/20 rounded-xl text-white placeholder-white/50 focus:outline-none focus:border-blue-500 transition-colors"
            />
            <button
              onClick={searchPlayer}
              disabled={loading}
              className="px-8 py-4 bg-gradient-to-r from-blue-600 to-purple-600 text-white rounded-xl font-semibold hover:scale-105 transition-transform disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {loading ? '🔍 Searching...' : '🔍 Search'}
            </button>
          </div>

          {/* Quick Search Buttons */}
          <div className="mt-6">
            <p className="text-white/60 text-sm mb-3">Popular players:</p>
            <div className="flex flex-wrap gap-2">
              {popularPlayers.map((player) => (
                <button
                  key={player}
                  onClick={async () => {
                    setPlayerName(player);
                    setLoading(true);
                    setError('');
                    setProjection(null);

                    try {
                      const response = await fetch(`http://localhost:8000/api/projections/player/${encodeURIComponent(player)}`);
                      
                      if (!response.ok) {
                        const errorData = await response.json();
                        throw new Error(errorData.detail || 'Player not found');
                      }

                      const data = await response.json();
                      setProjection(data);
                    } catch (err) {
                      setError(err.message);
                    } finally {
                      setLoading(false);
                    }
                  }}
                  className="px-4 py-2 bg-white/5 hover:bg-white/10 border border-white/10 rounded-lg text-white/80 text-sm transition-colors"
                >
                  {player}
                </button>
              ))}
            </div>
          </div>
        </motion.div>

        {/* Error */}
        {error && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            className="bg-red-500/10 border border-red-500/30 rounded-xl p-4 mb-8"
          >
            <p className="text-red-400">❌ {error}</p>
          </motion.div>
        )}

        {/* Loading */}
        {loading && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            className="text-center py-12"
          >
            <div className="text-6xl mb-4 animate-bounce">🏀</div>
            <p className="text-white/70">Fetching live NBA data...</p>
          </motion.div>
        )}

        {/* Results */}
        {projection && !loading && (
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            className="bg-white/10 backdrop-blur-xl rounded-2xl border border-white/20 overflow-hidden"
          >
            {/* Player Header */}
            <div className="bg-gradient-to-r from-blue-600/20 to-purple-600/20 p-6 border-b border-white/10">
              <div className="flex items-center justify-between">
                <div>
                  <h2 className="text-3xl font-bold text-white mb-2">
                    {projection.player.name}
                  </h2>
                  <p className="text-white/70">
                    Recent Performance: {projection.recent_performance.ppg} PPG, {' '}
                    {projection.recent_performance.apg} APG, {' '}
                    {projection.recent_performance.rpg} RPG
                  </p>
                </div>
              </div>
            </div>

            {/* Main Projection */}
            <div className="p-8">
              <div className="grid md:grid-cols-2 gap-8 mb-8">
                {/* Left: Details */}
                <div className="space-y-6">
                  <div>
                    <div className="text-white/60 text-sm mb-2">Projection Line</div>
                    <div className="text-4xl font-bold text-white">
                      {projection.projection.direction.toUpperCase()} {projection.projection.line}
                    </div>
                    <div className="text-white/60 mt-1">{projection.projection.stat_type}</div>
                  </div>

                  <div>
                    <div className="text-white/60 text-sm mb-2">Last 5 Games</div>
                    <div className="flex gap-2">
                      {projection.recent_performance.last_5_games.map((points, idx) => (
                        <div
                          key={idx}
                          className="px-4 py-2 bg-white/5 rounded-lg text-white font-semibold"
                        >
                          {points}
                        </div>
                      ))}
                    </div>
                  </div>
                </div>

                {/* Right: Probability */}
                <div className="flex items-center justify-center">
                  <div className="text-center">
                    <div 
                      className={`text-7xl font-bold bg-gradient-to-r ${getConfidenceColor(projection.projection.confidence)} bg-clip-text text-transparent mb-3`}
                    >
                      {projection.projection.probability}%
                    </div>
                    <div className={`text-lg font-semibold bg-gradient-to-r ${getConfidenceColor(projection.projection.confidence)} bg-clip-text text-transparent mb-2`}>
                      {projection.projection.confidence} Confidence
                    </div>
                    <div className="text-4xl">
                      {projection.projection.confidence === 'Very High' && '🔥'}
                      {projection.projection.confidence === 'High' && '✨'}
                      {projection.projection.confidence === 'Moderate' && '💪'}
                      {projection.projection.confidence === 'Low' && '🤔'}
                      {projection.projection.confidence === 'Very Low' && '😬'}
                    </div>
                  </div>
                </div>
              </div>

              {/* Factors */}
              {projection.factors && projection.factors.length > 0 && (
                <div>
                  <h3 className="text-white font-semibold mb-4 flex items-center gap-2">
                    <span className="w-1 h-5 bg-blue-500 rounded-full"></span>
                    Key Factors
                  </h3>
                  <div className="grid grid-cols-2 gap-3">
                    {projection.factors.map((factor, idx) => (
                      <div
                        key={idx}
                        className={`p-4 rounded-xl border ${
                          factor.impact > 0
                            ? 'bg-green-500/10 border-green-500/30'
                            : 'bg-red-500/10 border-red-500/30'
                        }`}
                      >
                        <div className={`text-sm font-medium mb-1 ${
                          factor.impact > 0 ? 'text-green-400' : 'text-red-400'
                        }`}>
                          {factor.type.toUpperCase()} ({factor.impact > 0 ? '+' : ''}{(factor.impact * 100).toFixed(0)}%)
                        </div>
                        <div className="text-white/70 text-xs">
                          {factor.description}
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>

            {/* Footer Note */}
            <div className="bg-blue-500/10 border-t border-blue-500/20 p-4 text-center">
              <p className="text-blue-400 text-sm">
                ℹ️ Data fetched live from NBA API • Probability calculated using AI engine
              </p>
            </div>
          </motion.div>
        )}

        {/* Back Link */}
        <div className="mt-8 text-center">
          <a 
            href="/projections"
            className="text-white/60 hover:text-white transition-colors"
          >
            ← Back to Sample Projection
          </a>
        </div>
      </div>
    </div>
  );
}
