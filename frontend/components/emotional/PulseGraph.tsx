'use client';

import React from 'react';
import { motion } from 'framer-motion';
import { LineChart, Line, XAxis, YAxis, ResponsiveContainer, Tooltip, Area, AreaChart } from 'recharts';
import { Activity } from 'lucide-react';

interface PulseData {
  timestamp: string | Date;
  intensity: number;
  momentum_shift: number;
  pressure_level: number;
  excitement: number;
}

interface PulseGraphProps {
  pulseData: PulseData[];
  title?: string;
}

export default function PulseGraph({ pulseData, title = "Game Pulse" }: PulseGraphProps) {
  // Format data for chart
  const chartData = pulseData.map((pulse, index) => ({
    time: `Q${Math.floor(index / 12) + 1}`,
    intensity: pulse.intensity,
    pressure: pulse.pressure_level,
    excitement: pulse.excitement,
    momentum: pulse.momentum_shift,
    index
  }));

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      className="bg-white/5 backdrop-blur-xl rounded-2xl p-6 border border-white/10"
    >
      <div className="flex items-center gap-3 mb-6">
        <Activity className="w-5 h-5 text-purple-400" />
        <h3 className="text-lg font-semibold text-white">{title}</h3>
      </div>

      <div className="h-64 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart data={chartData}>
            <defs>
              <linearGradient id="colorIntensity" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#8B5CF6" stopOpacity={0.8} />
                <stop offset="95%" stopColor="#8B5CF6" stopOpacity={0.1} />
              </linearGradient>
              <linearGradient id="colorPressure" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#EF4444" stopOpacity={0.8} />
                <stop offset="95%" stopColor="#EF4444" stopOpacity={0.1} />
              </linearGradient>
              <linearGradient id="colorExcitement" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#10B981" stopOpacity={0.8} />
                <stop offset="95%" stopColor="#10B981" stopOpacity={0.1} />
              </linearGradient>
            </defs>
            <XAxis 
              dataKey="time" 
              stroke="#6B7280"
              fontSize={12}
              tick={{ fill: '#9CA3AF' }}
            />
            <YAxis 
              stroke="#6B7280"
              fontSize={12}
              tick={{ fill: '#9CA3AF' }}
              domain={[0, 100]}
            />
            <Tooltip
              contentStyle={{
                backgroundColor: 'rgba(30, 30, 30, 0.95)',
                border: '1px solid rgba(255, 255, 255, 0.1)',
                borderRadius: '8px',
                color: '#fff'
              }}
            />
            <Area
              type="monotone"
              dataKey="intensity"
              stroke="#8B5CF6"
              fillOpacity={1}
              fill="url(#colorIntensity)"
              name="Intensity"
            />
            <Area
              type="monotone"
              dataKey="pressure"
              stroke="#EF4444"
              fillOpacity={1}
              fill="url(#colorPressure)"
              name="Pressure"
            />
            <Area
              type="monotone"
              dataKey="excitement"
              stroke="#10B981"
              fillOpacity={1}
              fill="url(#colorExcitement)"
              name="Excitement"
            />
          </AreaChart>
        </ResponsiveContainer>
      </div>

      {/* Legend */}
      <div className="flex items-center justify-center gap-6 mt-4 pt-4 border-t border-white/10">
        <div className="flex items-center gap-2">
          <div className="w-3 h-3 rounded-full bg-purple-500" />
          <span className="text-xs text-white/60">Intensity</span>
        </div>
        <div className="flex items-center gap-2">
          <div className="w-3 h-3 rounded-full bg-red-500" />
          <span className="text-xs text-white/60">Pressure</span>
        </div>
        <div className="flex items-center gap-2">
          <div className="w-3 h-3 rounded-full bg-green-500" />
          <span className="text-xs text-white/60">Excitement</span>
        </div>
      </div>
    </motion.div>
  );
}

