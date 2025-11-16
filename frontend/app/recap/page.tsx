'use client';

import React, { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import GameNarrative from '../../components/narrative/GameNarrative';
import PulseGraph from '../../components/emotional/PulseGraph';
import { BookOpen, Loader2, Search } from 'lucide-react';

export default function GameRecapPage() {
  const [gameId, setGameId] = useState('');
  const [loading, setLoading] = useState(false);
  const [narrative, setNarrative] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);
  const [todaysGames, setTodaysGames] = useState<any[]>([]);
  const [loadingGames, setLoadingGames] = useState(true);
  const [searchResults, setSearchResults] = useState<any[]>([]);
  const [searching, setSearching] = useState(false);

  useEffect(() => {
    loadTodaysGames();
  }, []);

  const loadTodaysGames = async () => {
    try {
      setLoadingGames(true);
      const response = await fetch('http://localhost:8000/api/projections/today');
      
      if (response.ok) {
        const data = await response.json();
        setTodaysGames(data.games || []);
      }
    } catch (err) {
      console.error('Error loading games:', err);
      setTodaysGames([]);
    } finally {
      setLoadingGames(false);
    }
  };

  const handleSearch = async (query: string) => {
    if (!query.trim()) {
      setSearchResults([]);
      return;
    }

    setSearching(true);
    try {
      const response = await fetch(`http://localhost:8000/api/games/search?query=${encodeURIComponent(query)}`);
      if (response.ok) {
        const data = await response.json();
        setSearchResults(data.games || []);
      }
    } catch (err) {
      console.error('Search error:', err);
      setSearchResults([]);
    } finally {
      setSearching(false);
    }
  };

  const handleGenerateNarrativeForGame = async (game: any) => {
    // Use game data if available
    setGameId(game.game_id || 'sample');
    setSearchResults([]); // Clear search when selecting a game
    await handleGenerateNarrative();
  };

  const handleGenerateNarrative = async () => {
    if (!gameId.trim() && !narrative) {
      setError('Please select a game or enter game details');
      return;
    }

    setLoading(true);
    setError(null);

    try {
      // Try to find game data from today's games first
      let gameData = todaysGames.find(g => g.game_id === gameId);
      
      // If not found, try to search for it
      if (!gameData) {
        try {
          const searchResponse = await fetch(`http://localhost:8000/api/games/search?query=${encodeURIComponent(gameId)}`);
          if (searchResponse.ok) {
            const searchData = await searchResponse.json();
            if (searchData.games && searchData.games.length > 0) {
              gameData = searchData.games[0];
            }
          }
        } catch (e) {
          console.log('Search failed, using sample data');
        }
      }
      
      // Use game data if found, otherwise use sample data based on search
      // If user searched for a specific team, use that
      let homeTeam = gameData?.home_team_name || 'Lakers';
      let awayTeam = gameData?.away_team_name || 'Warriors';
      
      // Try to extract team names from search query
      if (!gameData && gameId.trim()) {
        const queryLower = gameId.toLowerCase();
        const commonTeams: { [key: string]: string } = {
          'lakers': 'Lakers', 'warriors': 'Warriors', 'celtics': 'Celtics',
          'nuggets': 'Nuggets', 'suns': 'Suns', 'mavericks': 'Mavericks',
          'heat': 'Heat', 'bucks': 'Bucks', 'clippers': 'Clippers', 'nets': 'Nets'
        };
        
        for (const [key, name] of Object.entries(commonTeams)) {
          if (queryLower.includes(key)) {
            if (!awayTeam || awayTeam === 'Warriors') {
              awayTeam = name;
            } else {
              homeTeam = name;
            }
            break;
          }
        }
      }
      
      const homeScore = gameData?.home_score || (Math.floor(Math.random() * 20) + 110);
      const awayScore = gameData?.away_score || (Math.floor(Math.random() * 20) + 110);
      
      const response = await fetch('http://localhost:8000/api/narratives/game', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          game_id: gameId,
          home_team: homeTeam,
          away_team: awayTeam,
          final_score: { home: homeScore, away: awayScore },
          key_performers: [
            { name: 'LeBron James', stats: '32 points, 8 rebounds, 11 assists' },
            { name: 'Stephen Curry', stats: '28 points, 6 assists, 5 rebounds' },
          ],
          turning_points: [
            `${homeTeam} made a clutch three-pointer with 2 minutes remaining`,
            `${awayTeam} went on a 12-0 run in the third quarter`,
            `${homeTeam} sealed the game with defensive stops in final minute`,
          ],
        }),
      });

      if (!response.ok) {
        throw new Error('Failed to generate narrative');
      }

      const data = await response.json();
      setNarrative(data.narrative);

      // Generate sample pulse data for demo
      const samplePulseData = generateSamplePulseData();
      setNarrative((prev: any) => ({
        ...prev,
        pulseData: samplePulseData,
      }));
    } catch (err) {
      setError('Failed to generate narrative. Make sure the backend is running.');
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const generateSamplePulseData = () => {
    const data = [];
    for (let i = 0; i < 48; i++) {
      data.push({
        timestamp: new Date(Date.now() - (48 - i) * 60000),
        intensity: 40 + Math.sin(i / 8) * 30 + Math.random() * 10,
        momentum_shift: Math.sin(i / 6) * 40,
        pressure_level: Math.min(100, 30 + i * 1.5 + Math.random() * 15),
        excitement: 50 + Math.sin(i / 5) * 25 + Math.random() * 10,
      });
    }
    return data;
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
          <div className="flex items-center justify-center gap-3 mb-4">
            <BookOpen className="w-8 h-8 text-purple-400" />
            <h1 className="text-5xl font-bold text-white">Game Recap</h1>
          </div>
          <p className="text-xl text-white/70">
            AI-powered narrative stories from NBA games
          </p>
        </motion.div>

        {/* Today's Games List */}
        {!narrative && (
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            className="bg-white/5 backdrop-blur-xl rounded-2xl p-6 border border-white/10 mb-8"
          >
            <h2 className="text-xl font-bold text-white mb-4">Today's Games</h2>
            
            {loadingGames ? (
              <div className="flex items-center justify-center py-8">
                <Loader2 className="w-6 h-6 text-purple-400 animate-spin" />
              </div>
            ) : todaysGames.length > 0 ? (
              <div className="space-y-3">
                {todaysGames.map((game, index) => (
                  <button
                    key={game.game_id || index}
                    onClick={() => {
                      setGameId(game.game_id || String(index));
                      // Auto-generate narrative for this game
                      handleGenerateNarrativeForGame(game);
                    }}
                    className="w-full p-4 bg-white/5 hover:bg-white/10 border border-white/10 hover:border-purple-500/50 rounded-xl text-left transition-all group"
                  >
                    <div className="flex items-center justify-between">
                      <div>
                        <p className="font-semibold text-white">
                          Game {game.game_id || `#${index + 1}`}
                        </p>
                        <p className="text-sm text-white/60 mt-1">
                          {game.game_time || 'Time TBD'}
                        </p>
                      </div>
                      <Search className="w-5 h-5 text-white/40 group-hover:text-purple-400 transition-colors" />
                    </div>
                  </button>
                ))}
              </div>
            ) : (
              <div className="space-y-3">
                <p className="text-white/60 mb-4">No live games found. Try a sample game:</p>
                {[
                  { id: 'sample-1', away: 'Warriors', home: 'Lakers', time: '10:00 PM ET' },
                  { id: 'sample-2', away: 'Celtics', home: 'Nuggets', time: '8:30 PM ET' },
                  { id: 'sample-3', away: 'Suns', home: 'Mavericks', time: '9:00 PM ET' },
                ].map((sample) => (
                  <button
                    key={sample.id}
                    onClick={() => handleGenerateNarrativeForGame({
                      game_id: sample.id,
                      home_team_name: sample.home,
                      away_team_name: sample.away,
                      game_time: sample.time
                    })}
                    className="w-full p-4 bg-white/5 hover:bg-white/10 border border-white/10 hover:border-purple-500/50 rounded-xl text-left transition-all group"
                  >
                    <div className="flex items-center justify-between">
                      <div>
                        <p className="font-semibold text-white">{sample.away} @ {sample.home}</p>
                        <p className="text-sm text-white/60 mt-1">{sample.time} • Click to generate narrative</p>
                      </div>
                      <Search className="w-5 h-5 text-white/40 group-hover:text-purple-400 transition-colors" />
                    </div>
                  </button>
                ))}
                <p className="text-xs text-white/40 text-center mt-4">You can also search for games or generate a custom narrative below.</p>
              </div>
            )}
          </motion.div>
        )}

        {/* Manual Input / Search */}
        {!narrative && (
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            className="bg-white/5 backdrop-blur-xl rounded-2xl p-6 border border-white/10 mb-8"
          >
            <h2 className="text-xl font-bold text-white mb-4">Search Games</h2>
            <p className="text-sm text-white/60 mb-4">
              Search by team name (e.g., "Lakers", "Warriors") or game ID
            </p>
            <div className="flex gap-4">
              <div className="flex-1 relative">
                <input
                  type="text"
                  value={gameId}
                  onChange={(e) => {
                    setGameId(e.target.value);
                    handleSearch(e.target.value);
                  }}
                  placeholder="Enter team name or game ID (e.g., 'Lakers', 'Warriors')..."
                  className="w-full px-4 py-3 bg-white/5 border border-white/10 rounded-xl text-white placeholder-white/40 focus:outline-none focus:border-blue-500 transition-colors"
                  onKeyPress={(e) => {
                    if (e.key === 'Enter') {
                      if (searchResults.length > 0) {
                        handleGenerateNarrativeForGame(searchResults[0]);
                      } else {
                        handleGenerateNarrative();
                      }
                    }
                  }}
                />
                
                {/* Search Results Dropdown */}
                {searchResults.length > 0 && gameId.trim() && (
                  <div className="absolute z-10 w-full mt-2 bg-slate-900 border border-white/10 rounded-xl overflow-hidden shadow-2xl max-h-60 overflow-y-auto">
                    {searchResults.map((game, idx) => (
                      <button
                        key={game.game_id || idx}
                        onClick={() => handleGenerateNarrativeForGame(game)}
                        className="w-full p-4 hover:bg-white/5 border-b border-white/5 last:border-0 text-left transition-colors"
                      >
                        <p className="font-semibold text-white">
                          {game.away_team_name || 'Away'} @ {game.home_team_name || 'Home'}
                        </p>
                        <p className="text-sm text-white/60 mt-1">
                          {game.game_time || game.game_date || 'Game'}
                          {game.home_score !== undefined && (
                            <span> • {game.away_score} - {game.home_score}</span>
                          )}
                        </p>
                      </button>
                    ))}
                  </div>
                )}
              </div>
              <button
                onClick={handleGenerateNarrative}
                disabled={loading}
                className="px-8 py-3 bg-gradient-to-r from-purple-600 to-blue-600 text-white rounded-xl font-semibold hover:scale-105 transition-transform disabled:opacity-50 disabled:cursor-not-allowed flex items-center gap-2"
              >
                {loading ? (
                  <>
                    <Loader2 className="w-5 h-5 animate-spin" />
                    Generating...
                  </>
                ) : (
                  <>
                    <Search className="w-5 h-5" />
                    Generate Recap
                  </>
                )}
              </button>
            </div>

            {error && (
              <div className="mt-4 p-3 bg-red-500/10 border border-red-500/30 rounded-lg text-red-400 text-sm">
                {error}
              </div>
            )}
          </motion.div>
        )}

        {/* Narrative Display */}
        {narrative && (
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            className="space-y-6"
          >
            <GameNarrative
              title={narrative.title || 'Game Recap'}
              story={narrative.story || narrative}
              gameInfo={{
                homeTeam: 'Lakers',
                awayTeam: 'Warriors',
                finalScore: '124 - 120',
              }}
            />

            {/* Pulse Graph */}
            {narrative.pulseData && (
              <PulseGraph pulseData={narrative.pulseData} title="Emotional Pulse of the Game" />
            )}
          </motion.div>
        )}

        {/* Back Button */}
        {narrative && (
          <button
            onClick={() => {
              setNarrative(null);
              setGameId('');
              loadTodaysGames();
            }}
            className="mb-6 px-4 py-2 bg-white/5 hover:bg-white/10 text-white rounded-lg transition-colors flex items-center gap-2"
          >
            ← Back to Games
          </button>
        )}
      </div>
    </div>
  );
}

