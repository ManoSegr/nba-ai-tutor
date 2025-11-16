'use client';

import React, { useEffect, useState } from 'react';
import { motion } from 'framer-motion';
import { 
  TrendingUp, 
  TrendingDown, 
  Target, 
  BarChart3, 
  CheckCircle, 
  XCircle,
  Loader2,
  AlertCircle,
  Activity,
  Zap
} from 'lucide-react';

interface AccuracyMetrics {
  period?: {
    days: number;
    start_date: string;
    end_date: string;
  };
  accuracy?: {
    total_predictions: number;
    correct_predictions: number;
    accuracy_percentage: number;
    confidence_interval: {
      lower: number;
      upper: number;
    };
  };
  probability_metrics?: {
    avg_brier_score: number;
    avg_log_loss: number;
  };
  calibration?: {
    calibration_error: number;
    actual_success_rate: number;
    avg_predicted_probability: number;
  };
  by_stat_type?: {
    [key: string]: {
      accuracy: number;
      count: number;
    };
  };
  by_confidence?: {
    [key: string]: {
      accuracy: number;
      count: number;
    };
  };
}

export default function AccuracyDashboard() {
  const [metrics, setMetrics] = useState<AccuracyMetrics | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [timeRange, setTimeRange] = useState(30); // days

  useEffect(() => {
    fetchAccuracyMetrics();
  }, [timeRange]);

  const fetchAccuracyMetrics = async () => {
    setLoading(true);
    setError(null);
    
    try {
      // Try dashboard endpoint first (more comprehensive)
      const response = await fetch(`http://localhost:8000/api/accuracy/dashboard`);
      
      if (!response.ok) {
        // Fallback to metrics endpoint
        const metricsResponse = await fetch(`http://localhost:8000/api/accuracy/metrics?days=${timeRange}`);
        if (!metricsResponse.ok) {
          throw new Error('Failed to fetch accuracy metrics');
        }
        const metricsData = await metricsResponse.json();
        setMetrics(metricsData);
      } else {
        const data = await response.json();
        // Transform dashboard data to match our interface
        setMetrics({
          accuracy: {
            total_predictions: data.overall?.total_predictions || 0,
            correct_predictions: Math.round((data.overall?.total_predictions || 0) * (data.overall?.accuracy_pct || 0) / 100),
            accuracy_percentage: data.overall?.accuracy_pct || 0,
            confidence_interval: { lower: 0, upper: 100 }
          },
          probability_metrics: {
            avg_brier_score: data.overall?.brier_score || 0,
            avg_log_loss: 0
          },
          calibration: {
            calibration_error: data.calibration_summary?.avg_error || 0,
            actual_success_rate: data.overall?.accuracy_pct || 0,
            avg_predicted_probability: 0
          },
          by_stat_type: data.by_stat_type,
          by_confidence: {}
        });
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load accuracy metrics');
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const getBrierScoreColor = (score: number) => {
    // Lower is better for Brier Score (0 = perfect, 1 = worst)
    if (score < 0.15) return 'text-green-400';
    if (score < 0.25) return 'text-yellow-400';
    return 'text-red-400';
  };

  const getHitRateColor = (rate: number) => {
    // Handle both percentage (0-100) and decimal (0-1) formats
    const rateValue = rate > 1 ? rate / 100 : rate;
    if (rateValue >= 0.65) return 'text-green-400';
    if (rateValue >= 0.55) return 'text-yellow-400';
    return 'text-red-400';
  };

  const formatPercentage = (value: number) => {
    // Handle both percentage (0-100) and decimal (0-1) formats
    return (value > 1 ? value : value * 100).toFixed(1);
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <div className="text-center">
          <Loader2 className="w-8 h-8 text-blue-400 animate-spin mx-auto mb-4" />
          <p className="text-white/60">Loading accuracy metrics...</p>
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
          <p className="text-white/60 text-sm mt-2">Make sure the backend is running</p>
        </div>
      </div>
    );
  }

  if (!metrics) {
    return (
      <div className="text-center py-12">
        <p className="text-white/60">No accuracy data available</p>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-950 via-purple-950 to-slate-950 p-8">
      <div className="max-w-7xl mx-auto">
        {/* Header */}
        <motion.div
          initial={{ opacity: 0, y: -20 }}
          animate={{ opacity: 1, y: 0 }}
          className="mb-8"
        >
          <div className="flex items-center justify-between mb-4">
            <div>
              <h1 className="text-3xl font-bold text-white mb-2">Accuracy Dashboard</h1>
              <p className="text-white/60">Transparent prediction performance tracking</p>
            </div>
            
            {/* Time Range Selector */}
            <div className="flex items-center gap-2">
              <span className="text-white/60 text-sm">Time Range:</span>
              <select
                value={timeRange}
                onChange={(e) => setTimeRange(Number(e.target.value))}
                className="bg-slate-800 border border-slate-700 rounded-lg px-3 py-2 text-white text-sm"
              >
                <option value={7}>Last 7 days</option>
                <option value={30}>Last 30 days</option>
                <option value={90}>Last 90 days</option>
                <option value={365}>Last year</option>
              </select>
            </div>
          </div>
        </motion.div>

        {/* Overall Metrics */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
          {/* Hit Rate */}
          <motion.div
            initial={{ opacity: 0, scale: 0.9 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ delay: 0.1 }}
            className="bg-gradient-to-br from-slate-800 to-slate-900 rounded-xl p-6 border border-slate-700"
          >
            <div className="flex items-center justify-between mb-4">
              <div className="p-3 bg-green-500/20 rounded-lg">
                <Target className="w-6 h-6 text-green-400" />
              </div>
              {metrics.hit_rate > 0.65 ? (
                <TrendingUp className="w-5 h-5 text-green-400" />
              ) : (
                <TrendingDown className="w-5 h-5 text-red-400" />
              )}
            </div>
            <h3 className="text-sm text-white/60 mb-1">Hit Rate</h3>
            <p className={`text-3xl font-bold ${getHitRateColor(metrics.accuracy?.accuracy_percentage || 0)}`}>
              {formatPercentage(metrics.accuracy?.accuracy_percentage || 0)}%
            </p>
            <p className="text-xs text-white/50 mt-2">
              {metrics.accuracy?.correct_predictions || 0} of {metrics.accuracy?.total_predictions || 0} predictions
            </p>
          </motion.div>

          {/* Brier Score */}
          <motion.div
            initial={{ opacity: 0, scale: 0.9 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ delay: 0.2 }}
            className="bg-gradient-to-br from-slate-800 to-slate-900 rounded-xl p-6 border border-slate-700"
          >
            <div className="flex items-center justify-between mb-4">
              <div className="p-3 bg-blue-500/20 rounded-lg">
                <BarChart3 className="w-6 h-6 text-blue-400" />
              </div>
            </div>
            <h3 className="text-sm text-white/60 mb-1">Brier Score</h3>
            <p className={`text-3xl font-bold ${getBrierScoreColor(metrics.probability_metrics?.avg_brier_score || 0)}`}>
              {(metrics.probability_metrics?.avg_brier_score || 0).toFixed(3)}
            </p>
            <p className="text-xs text-white/50 mt-2">
              Lower is better (0 = perfect)
            </p>
          </motion.div>

          {/* Log Loss */}
          <motion.div
            initial={{ opacity: 0, scale: 0.9 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ delay: 0.3 }}
            className="bg-gradient-to-br from-slate-800 to-slate-900 rounded-xl p-6 border border-slate-700"
          >
            <div className="flex items-center justify-between mb-4">
              <div className="p-3 bg-purple-500/20 rounded-lg">
                <Activity className="w-6 h-6 text-purple-400" />
              </div>
            </div>
            <h3 className="text-sm text-white/60 mb-1">Log Loss</h3>
            <p className="text-3xl font-bold text-purple-400">
              {(metrics.probability_metrics?.avg_log_loss || 0).toFixed(3)}
            </p>
            <p className="text-xs text-white/50 mt-2">
              Lower is better
            </p>
          </motion.div>

          {/* Calibration Error */}
          <motion.div
            initial={{ opacity: 0, scale: 0.9 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ delay: 0.4 }}
            className="bg-gradient-to-br from-slate-800 to-slate-900 rounded-xl p-6 border border-slate-700"
          >
            <div className="flex items-center justify-between mb-4">
              <div className="p-3 bg-orange-500/20 rounded-lg">
                <Zap className="w-6 h-6 text-orange-400" />
              </div>
            </div>
            <h3 className="text-sm text-white/60 mb-1">Calibration Error</h3>
            <p className="text-3xl font-bold text-orange-400">
              {formatPercentage(metrics.calibration?.calibration_error || 0)}%
            </p>
            <p className="text-xs text-white/50 mt-2">
              Lower is better
            </p>
          </motion.div>
        </div>

        {/* Accuracy by Stat Type */}
        {metrics.by_stat_type && Object.keys(metrics.by_stat_type).length > 0 && (
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.5 }}
            className="bg-gradient-to-br from-slate-800 to-slate-900 rounded-xl p-6 border border-slate-700 mb-8"
          >
            <h2 className="text-xl font-bold text-white mb-6">Accuracy by Stat Type</h2>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              {Object.entries(metrics.by_stat_type).map(([statType, stats]) => (
                <div
                  key={statType}
                  className="bg-slate-700/50 rounded-lg p-4 border border-slate-600"
                >
                  <div className="flex items-center justify-between mb-2">
                    <h3 className="text-sm font-semibold text-white capitalize">
                      {statType}
                    </h3>
                    <span className="text-xs text-white/50">{stats.count || 0} predictions</span>
                  </div>
                  <div className="flex items-center gap-4">
                    <div>
                      <p className="text-xs text-white/60">Hit Rate</p>
                      <p className={`text-2xl font-bold ${getHitRateColor(stats.accuracy || 0)}`}>
                        {formatPercentage(stats.accuracy || 0)}%
                      </p>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </motion.div>
        )}

        {/* Accuracy by Confidence Level */}
        {metrics.by_confidence && Object.keys(metrics.by_confidence).length > 0 && (
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.6 }}
            className="bg-gradient-to-br from-slate-800 to-slate-900 rounded-xl p-6 border border-slate-700"
          >
            <h2 className="text-xl font-bold text-white mb-6">Accuracy by Confidence Level</h2>
            <div className="space-y-4">
              {Object.entries(metrics.by_confidence)
                .sort((a, b) => {
                  const order = { 'Very High': 0, 'High': 1, 'Moderate': 2, 'Low': 3 };
                  return (order[a[0] as keyof typeof order] || 99) - (order[b[0] as keyof typeof order] || 99);
                })
                .map(([confidence, stats]) => (
                  <div
                    key={confidence}
                    className="bg-slate-700/50 rounded-lg p-4 border border-slate-600"
                  >
                    <div className="flex items-center justify-between mb-3">
                      <div className="flex items-center gap-3">
                        <div className="p-2 bg-blue-500/20 rounded-lg">
                          {stats.hit_rate >= 0.65 ? (
                            <CheckCircle className="w-5 h-5 text-green-400" />
                          ) : (
                            <XCircle className="w-5 h-5 text-red-400" />
                          )}
                        </div>
                        <div>
                          <h3 className="text-sm font-semibold text-white">{confidence}</h3>
                          <p className="text-xs text-white/50">{stats.count || 0} predictions</p>
                        </div>
                      </div>
                      <div className="text-right">
                        <p className={`text-2xl font-bold ${getHitRateColor(stats.accuracy || 0)}`}>
                          {formatPercentage(stats.accuracy || 0)}%
                        </p>
                        <p className="text-xs text-white/50">Hit Rate</p>
                      </div>
                    </div>
                    
                    {/* Progress Bar */}
                    <div className="w-full bg-slate-600 rounded-full h-2">
                      <div
                        className={`h-2 rounded-full transition-all ${
                          (stats.accuracy || 0) >= 65
                            ? 'bg-green-500'
                            : (stats.accuracy || 0) >= 55
                            ? 'bg-yellow-500'
                            : 'bg-red-500'
                        }`}
                        style={{ width: `${formatPercentage(stats.accuracy || 0)}%` }}
                      />
                    </div>
                  </div>
                ))}
            </div>
          </motion.div>
        )}

        {/* Info Footer */}
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: 0.7 }}
          className="mt-8 p-4 bg-blue-500/10 border border-blue-500/30 rounded-lg"
        >
          <p className="text-sm text-white/70">
            <strong className="text-white">Transparency Note:</strong> This dashboard shows the actual performance of our predictions. 
            We track every prediction and compare it to actual game results. 
            Lower Brier Score and Log Loss indicate better calibration, while higher Hit Rate indicates better accuracy.
          </p>
        </motion.div>
      </div>
    </div>
  );
}

