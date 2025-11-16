-- ============================================
-- NBA AI Tutor - Prediction Tracking Schema
-- ============================================
-- Purpose: Track all predictions for accuracy analysis
-- Created: November 3, 2025
-- ============================================

-- ============================================
-- 1. PREDICTIONS TABLE
-- ============================================
-- Stores every prediction made by the system
CREATE TABLE IF NOT EXISTS predictions (
    -- Primary Key
    id SERIAL PRIMARY KEY,
    
    -- Prediction Metadata
    prediction_uuid UUID UNIQUE NOT NULL DEFAULT gen_random_uuid(),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    prediction_date DATE NOT NULL,  -- Date prediction was made
    game_date DATE NOT NULL,        -- Date of actual game
    
    -- Player Information
    player_id VARCHAR(20) NOT NULL,  -- NBA API player ID
    player_name VARCHAR(100) NOT NULL,
    team VARCHAR(50) NOT NULL,
    position VARCHAR(20),
    
    -- Game Information
    opponent_team VARCHAR(50) NOT NULL,
    is_home_game BOOLEAN NOT NULL,
    game_time VARCHAR(20),
    
    -- Prediction Details
    stat_type VARCHAR(20) NOT NULL,  -- 'points', 'rebounds', 'assists', etc.
    predicted_line DECIMAL(5,1) NOT NULL,  -- Our predicted median
    probability DECIMAL(5,2) NOT NULL,     -- Our probability (0-100)
    direction VARCHAR(10) NOT NULL,        -- 'over' or 'under'
    confidence_level VARCHAR(20),          -- 'High', 'Medium', 'Low'
    
    -- Outcome Range (for variance tracking)
    floor_value DECIMAL(5,1),      -- 10th percentile
    ceiling_value DECIMAL(5,1),    -- 90th percentile
    std_deviation DECIMAL(5,2),    -- Standard deviation used
    
    -- Advanced Stats at Time of Prediction
    player_usage_rate DECIMAL(5,2),
    player_true_shooting_pct DECIMAL(5,2),
    player_avg_minutes DECIMAL(4,1),
    game_pace DECIMAL(5,2),
    opponent_defensive_rating DECIMAL(5,2),
    
    -- Actual Result (filled after game)
    actual_value DECIMAL(5,1),     -- Actual stat value
    player_minutes_played DECIMAL(4,1),  -- Actual minutes
    result_fetched_at TIMESTAMP WITH TIME ZONE,
    
    -- Accuracy Metrics (calculated after result)
    was_correct BOOLEAN,           -- Did we predict correctly?
    margin_of_error DECIMAL(5,2),  -- |predicted - actual|
    brier_score DECIMAL(5,4),      -- Probability accuracy
    log_loss DECIMAL(6,4),         -- Probability calibration
    
    -- Metadata
    model_version VARCHAR(50) DEFAULT 'v2.0',  -- Which engine made prediction
    factors_used JSONB,            -- Store all factors for analysis
    
    -- Indexes for fast queries
    INDEX idx_player_id (player_id),
    INDEX idx_game_date (game_date),
    INDEX idx_stat_type (stat_type),
    INDEX idx_prediction_date (prediction_date),
    INDEX idx_player_stat (player_id, stat_type, game_date)
);

-- ============================================
-- 2. ACCURACY METRICS TABLE
-- ============================================
-- Aggregated accuracy metrics by time period
CREATE TABLE IF NOT EXISTS accuracy_metrics (
    id SERIAL PRIMARY KEY,
    
    -- Time Period
    period_type VARCHAR(20) NOT NULL,  -- 'daily', 'weekly', 'monthly', 'season'
    period_start DATE NOT NULL,
    period_end DATE NOT NULL,
    
    -- Filters
    stat_type VARCHAR(20),      -- NULL = all stats
    player_id VARCHAR(20),      -- NULL = all players
    confidence_level VARCHAR(20),  -- NULL = all confidence levels
    
    -- Accuracy Metrics
    total_predictions INTEGER NOT NULL,
    correct_predictions INTEGER NOT NULL,
    accuracy_pct DECIMAL(5,2) NOT NULL,  -- % correct
    
    -- Probability Metrics
    avg_brier_score DECIMAL(5,4),
    avg_log_loss DECIMAL(6,4),
    
    -- Calibration Metrics
    avg_predicted_probability DECIMAL(5,2),
    actual_success_rate DECIMAL(5,2),
    calibration_error DECIMAL(5,2),  -- |predicted - actual|
    
    -- Statistical Significance
    confidence_interval_lower DECIMAL(5,2),
    confidence_interval_upper DECIMAL(5,2),
    sample_size_adequate BOOLEAN,  -- TRUE if n > 30
    
    -- Outcome Range Accuracy
    within_floor_ceiling_pct DECIMAL(5,2),  -- % actual within our range
    avg_margin_of_error DECIMAL(5,2),
    
    -- Metadata
    calculated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    
    -- Indexes
    INDEX idx_period (period_type, period_start, period_end),
    INDEX idx_stat_type_period (stat_type, period_type),
    UNIQUE INDEX idx_unique_metric (period_type, period_start, period_end, stat_type, player_id, confidence_level)
);

-- ============================================
-- 3. MODEL CALIBRATION TABLE
-- ============================================
-- Track calibration adjustments over time
CREATE TABLE IF NOT EXISTS model_calibration (
    id SERIAL PRIMARY KEY,
    
    -- Version
    calibration_version VARCHAR(50) NOT NULL,
    applied_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    
    -- Calibration Parameters
    stat_type VARCHAR(20) NOT NULL,
    adjustment_factor DECIMAL(5,4) NOT NULL,  -- Multiplier for probabilities
    
    -- Reason for Adjustment
    reason TEXT,
    accuracy_before DECIMAL(5,2),
    accuracy_after DECIMAL(5,2),  -- Estimated/actual after calibration
    
    -- Data Used
    training_period_start DATE,
    training_period_end DATE,
    training_sample_size INTEGER,
    
    -- Active Status
    is_active BOOLEAN DEFAULT TRUE,
    
    -- Indexes
    INDEX idx_stat_type_active (stat_type, is_active)
);

-- ============================================
-- 4. USER FEEDBACK TABLE (Future)
-- ============================================
-- Allow users to report incorrect predictions
CREATE TABLE IF NOT EXISTS prediction_feedback (
    id SERIAL PRIMARY KEY,
    
    -- Reference
    prediction_uuid UUID REFERENCES predictions(prediction_uuid),
    user_id VARCHAR(100),  -- If authenticated
    
    -- Feedback
    feedback_type VARCHAR(20) NOT NULL,  -- 'incorrect', 'misleading', 'helpful', etc.
    feedback_text TEXT,
    reported_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    
    -- Status
    reviewed BOOLEAN DEFAULT FALSE,
    reviewed_at TIMESTAMP WITH TIME ZONE,
    action_taken VARCHAR(100),
    
    -- Index
    INDEX idx_prediction_uuid (prediction_uuid)
);

-- ============================================
-- VIEWS FOR EASY QUERYING
-- ============================================

-- Overall Accuracy View
CREATE OR REPLACE VIEW v_overall_accuracy AS
SELECT 
    COUNT(*) as total_predictions,
    SUM(CASE WHEN was_correct THEN 1 ELSE 0 END) as correct_predictions,
    ROUND(AVG(CASE WHEN was_correct THEN 100.0 ELSE 0.0 END), 2) as accuracy_pct,
    ROUND(AVG(brier_score), 4) as avg_brier_score,
    ROUND(AVG(log_loss), 4) as avg_log_loss,
    ROUND(AVG(margin_of_error), 2) as avg_margin_of_error
FROM predictions
WHERE actual_value IS NOT NULL;

-- Accuracy by Stat Type
CREATE OR REPLACE VIEW v_accuracy_by_stat AS
SELECT 
    stat_type,
    COUNT(*) as total_predictions,
    SUM(CASE WHEN was_correct THEN 1 ELSE 0 END) as correct_predictions,
    ROUND(AVG(CASE WHEN was_correct THEN 100.0 ELSE 0.0 END), 2) as accuracy_pct,
    ROUND(AVG(brier_score), 4) as avg_brier_score,
    ROUND(AVG(margin_of_error), 2) as avg_margin_of_error
FROM predictions
WHERE actual_value IS NOT NULL
GROUP BY stat_type
ORDER BY total_predictions DESC;

-- Accuracy by Confidence Level
CREATE OR REPLACE VIEW v_accuracy_by_confidence AS
SELECT 
    confidence_level,
    COUNT(*) as total_predictions,
    SUM(CASE WHEN was_correct THEN 1 ELSE 0 END) as correct_predictions,
    ROUND(AVG(CASE WHEN was_correct THEN 100.0 ELSE 0.0 END), 2) as accuracy_pct,
    ROUND(AVG(probability), 2) as avg_probability,
    ROUND(AVG(brier_score), 4) as avg_brier_score
FROM predictions
WHERE actual_value IS NOT NULL
GROUP BY confidence_level
ORDER BY 
    CASE confidence_level 
        WHEN 'High' THEN 1 
        WHEN 'Medium' THEN 2 
        WHEN 'Low' THEN 3 
        ELSE 4 
    END;

-- Recent Predictions with Results
CREATE OR REPLACE VIEW v_recent_predictions AS
SELECT 
    p.prediction_uuid,
    p.prediction_date,
    p.game_date,
    p.player_name,
    p.team,
    p.opponent_team,
    p.stat_type,
    p.predicted_line,
    p.probability,
    p.actual_value,
    p.was_correct,
    p.margin_of_error,
    CASE 
        WHEN p.actual_value IS NULL THEN 'Pending'
        WHEN p.was_correct THEN 'Correct ✅'
        ELSE 'Incorrect ❌'
    END as result_label
FROM predictions p
ORDER BY p.game_date DESC, p.created_at DESC
LIMIT 100;

-- Calibration Curve Data
CREATE OR REPLACE VIEW v_calibration_curve AS
SELECT 
    ROUND(probability / 10) * 10 as probability_bucket,  -- Group by 10% buckets
    COUNT(*) as predictions,
    ROUND(AVG(CASE WHEN was_correct THEN 100.0 ELSE 0.0 END), 2) as actual_success_rate,
    ROUND(AVG(probability), 2) as avg_predicted_probability,
    ROUND(AVG(probability) - AVG(CASE WHEN was_correct THEN 100.0 ELSE 0.0 END), 2) as calibration_error
FROM predictions
WHERE actual_value IS NOT NULL
GROUP BY probability_bucket
ORDER BY probability_bucket;

-- ============================================
-- SAMPLE QUERIES
-- ============================================

-- Get accuracy for specific player
-- SELECT * FROM v_accuracy_by_stat WHERE player_id = '2544';

-- Get recent performance
-- SELECT * FROM v_recent_predictions WHERE game_date >= CURRENT_DATE - INTERVAL '7 days';

-- Check calibration
-- SELECT * FROM v_calibration_curve;

-- Find predictions that need results
-- SELECT * FROM predictions WHERE game_date < CURRENT_DATE AND actual_value IS NULL;

-- ============================================
-- COMMENTS
-- ============================================
COMMENT ON TABLE predictions IS 'Stores all predictions made by the system for accuracy tracking';
COMMENT ON TABLE accuracy_metrics IS 'Aggregated accuracy metrics by time period and filters';
COMMENT ON TABLE model_calibration IS 'Track model calibration adjustments over time';
COMMENT ON COLUMN predictions.brier_score IS 'Brier Score = (probability - actual)^2, lower is better (0-1)';
COMMENT ON COLUMN predictions.log_loss IS 'Log Loss = -log(probability if correct), lower is better';
COMMENT ON VIEW v_calibration_curve IS 'Shows if our probabilities match actual success rates';

