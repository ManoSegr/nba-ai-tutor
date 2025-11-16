'use client';

import React, { useEffect, useState } from 'react';
import { motion } from 'framer-motion';
import { Loader2, User, AlertTriangle } from 'lucide-react';
import InjuryBadge from '../injuries/InjuryBadge';

interface Player {
  name: string;
  id: string;
  position: string;
  injury_status?: {
    label: string;
    color: string;
    bg_color: string;
    text_color: string;
    border_color: string;
    injury: string;
    description?: string;
  };
}

interface TeamRoster {
  team_name: string;
  players: Player[];
}

interface RosterData {
  home_team: TeamRoster;
  away_team: TeamRoster;
}

interface PlayerSelectionProps {
  gameId: string;
  onPlayerSelect: (playerName: string, playerId: string) => void;
}

export default function PlayerSelection({ gameId, onPlayerSelect }: PlayerSelectionProps) {
  const [roster, setRoster] = useState<RosterData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedPlayerId, setSelectedPlayerId] = useState<string | null>(null);

  useEffect(() => {
    const fetchRoster = async () => {
      try {
        setLoading(true);
        const response = await fetch(`http://localhost:8000/api/games/${encodeURIComponent(gameId)}/roster`);
        
        if (response.ok) {
          const data = await response.json();
          console.log('✅ Fetched roster:', data);
          setRoster(data);
          setError(null);
        } else {
          setError('Failed to fetch roster');
        }
      } catch (err) {
        console.error('❌ Error fetching roster:', err);
        setError('Error loading roster. Please try again.');
      } finally {
        setLoading(false);
      }
    };

    if (gameId) {
      fetchRoster();
    }
  }, [gameId]);

  const handlePlayerClick = (player: Player) => {
    setSelectedPlayerId(player.id);
    onPlayerSelect(player.name, player.id);
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[300px]">
        <div className="text-center">
          <Loader2 className="w-8 h-8 text-blue-400 animate-spin mx-auto mb-4" />
          <p className="text-white/60">Loading roster...</p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="flex items-center justify-center min-h-[300px]">
        <div className="text-center bg-red-500/10 border border-red-500/30 rounded-xl p-6">
          <AlertTriangle className="w-8 h-8 text-red-400 mx-auto mb-4" />
          <p className="text-white">{error}</p>
        </div>
      </div>
    );
  }

  if (!roster) {
    return (
      <div className="text-center py-8">
        <p className="text-white/60">No roster data available</p>
      </div>
    );
  }

  const renderTeam = (team: TeamRoster, isHome: boolean) => (
    <div className="flex-1">
      <h3 className="text-lg font-bold text-white mb-4 pb-2 border-b border-white/10">
        {team.team_name} {isHome ? '(Home)' : '(Away)'}
      </h3>
      <div className="space-y-2">
        {team.players.map((player, index) => (
          <motion.div
            key={player.id}
            initial={{ opacity: 0, x: isHome ? -20 : 20 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ delay: index * 0.05 }}
            className={`p-3 rounded-lg cursor-pointer transition-all ${
              selectedPlayerId === player.id
                ? 'bg-blue-500/20 border-2 border-blue-500'
                : 'bg-white/5 border border-white/10 hover:bg-white/10 hover:border-white/20'
            }`}
            onClick={() => handlePlayerClick(player)}
          >
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-3 flex-1">
                <div className="w-8 h-8 rounded-full bg-white/10 flex items-center justify-center">
                  <User className="w-4 h-4 text-white/60" />
                </div>
                <div className="flex-1 min-w-0">
                  <p className="text-white font-medium truncate">{player.name}</p>
                  <p className="text-white/60 text-sm">{player.position}</p>
                </div>
              </div>
              {player.injury_status && (
                <InjuryBadge
                  label={player.injury_status.label}
                  color={player.injury_status.color}
                  bgColor={player.injury_status.bg_color}
                  textColor={player.injury_status.text_color}
                  borderColor={player.injury_status.border_color}
                  injury={player.injury_status.injury}
                  description={player.injury_status.description}
                />
              )}
            </div>
          </motion.div>
        ))}
      </div>
    </div>
  );

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-2xl font-bold text-white">Select a Player</h2>
        <p className="text-white/60 text-sm">
          {roster.home_team.players.length + roster.away_team.players.length} players
        </p>
      </div>
      
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {renderTeam(roster.away_team, false)}
        {renderTeam(roster.home_team, true)}
      </div>
    </div>
  );
}

