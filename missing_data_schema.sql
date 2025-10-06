-- Missing Data Schema Additions
-- Based on financial data table analysis

-- Add missing fields to companies table
ALTER TABLE companies ADD COLUMN IF NOT EXISTS outstanding_shares DECIMAL(15,2);
ALTER TABLE companies ADD COLUMN IF NOT EXISTS free_float DECIMAL(5,2);
ALTER TABLE companies ADD COLUMN IF NOT EXISTS dividend_yield DECIMAL(5,2);
ALTER TABLE companies ADD COLUMN IF NOT EXISTS face_value DECIMAL(10,2);
ALTER TABLE companies ADD COLUMN IF NOT EXISTS beta DECIMAL(5,2);

-- Create price performance table
CREATE TABLE IF NOT EXISTS price_performance (
    id SERIAL PRIMARY KEY,
    company_id VARCHAR(50) REFERENCES companies(company_id),
    period_end_date DATE,
    
    -- 52-week data
    week_52_high DECIMAL(10,2),
    week_52_low DECIMAL(10,2),
    
    -- Volume data
    avg_volume_6m DECIMAL(15,2), -- 6-month average volume
    
    -- Price performance returns
    return_3m DECIMAL(5,2),      -- 3-month absolute return
    return_6m DECIMAL(5,2),      -- 6-month absolute return
    return_1y DECIMAL(5,2),      -- 1-year absolute return
    
    -- Relative performance vs benchmark
    relative_return_3m DECIMAL(5,2),  -- vs Sensex
    relative_return_6m DECIMAL(5,2),  -- vs Sensex
    relative_return_1y DECIMAL(5,2),  -- vs Sensex
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create shareholding table
CREATE TABLE IF NOT EXISTS shareholding (
    id SERIAL PRIMARY KEY,
    company_id VARCHAR(50) REFERENCES companies(company_id),
    period_end_date DATE,
    period_type VARCHAR(20), -- 'quarterly' or 'annual'
    
    -- Shareholding percentages
    promoters DECIMAL(5,2),
    fiis DECIMAL(5,2),           -- Foreign Institutional Investors
    mfs_institutional DECIMAL(5,2), -- Mutual Funds/Institutional
    public DECIMAL(5,2),
    others DECIMAL(5,2),
    
    -- Promoter pledge
    promoters_pledge DECIMAL(5,2),
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create indexes for better performance
CREATE INDEX IF NOT EXISTS idx_price_performance_company ON price_performance(company_id);
CREATE INDEX IF NOT EXISTS idx_price_performance_date ON price_performance(period_end_date);
CREATE INDEX IF NOT EXISTS idx_shareholding_company ON shareholding(company_id);
CREATE INDEX IF NOT EXISTS idx_shareholding_date ON shareholding(period_end_date);
