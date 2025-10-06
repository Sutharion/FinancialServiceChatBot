-- Revised Financial Services Database Schema

-- Enable pgvector extension for vector embeddings
CREATE EXTENSION IF NOT EXISTS vector;
-- Based on analysis of FRD Latest Report Updates documents
-- This schema addresses gaps identified in the current schema

-- Create companies table with enhanced global fields
CREATE TABLE IF NOT EXISTS companies (
    company_id VARCHAR(50) PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    ticker_primary VARCHAR(20),     -- Primary ticker symbol
    ticker_nse VARCHAR(20),         -- NSE ticker (for Indian companies)
    ticker_bse VARCHAR(20),         -- BSE ticker (for Indian companies)
    ticker_bloomberg VARCHAR(20),   -- Bloomberg ticker
    exchange VARCHAR(50),           -- Primary stock exchange (NYSE, NASDAQ, NSE, BSE, LSE, etc.)
    sector VARCHAR(100),
    subsector VARCHAR(100),
    industry VARCHAR(100),          -- Industry classification (GICS, ICB, etc.)
    country VARCHAR(50),             -- Country of incorporation
    currency VARCHAR(3),            -- Primary reporting currency (USD, EUR, GBP, JPY, INR, etc.)
    location VARCHAR(100),
    market_cap BIGINT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create business segments table for segment-wise performance
CREATE TABLE IF NOT EXISTS business_segments (
    id SERIAL PRIMARY KEY,
    company_id VARCHAR(50) REFERENCES companies(company_id),
    segment_name VARCHAR(100) NOT NULL,
    segment_revenue BIGINT,
    segment_ebitda BIGINT,
    segment_margin DECIMAL(5,2),
    currency VARCHAR(3),              -- Currency for segment data
    segment_revenue_currency VARCHAR(3), -- Currency for segment revenue
    segment_ebitda_currency VARCHAR(3),  -- Currency for segment EBITDA
    period_end_date DATE,
    period_type VARCHAR(20),  -- 'quarterly' or 'annual'
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Enhanced financials_quarterly table with comprehensive metrics
CREATE TABLE IF NOT EXISTS financials_quarterly (
    id SERIAL PRIMARY KEY,
    company_id VARCHAR(50) REFERENCES companies(company_id),
    period_type VARCHAR(20),
    period_end_date DATE,
    
    -- Revenue and Profitability
    revenue BIGINT,
    ebitda BIGINT,
    ebit BIGINT,
    pat BIGINT,
    eps DECIMAL(10,2),
    
    -- Margins
    ebitda_margin DECIMAL(5,2),
    ebit_margin DECIMAL(5,2),
    net_profit_margin DECIMAL(5,2),
    
    -- Return Ratios
    roe DECIMAL(5,2),
    roce DECIMAL(5,2),
    
    -- Leverage Ratios
    de_ratio DECIMAL(5,2),
    interest_coverage_ratio DECIMAL(5,2),
    
    -- Working Capital Metrics
    receivables_days DECIMAL(5,2),
    inventory_days DECIMAL(5,2),
    payables_days DECIMAL(5,2),
    current_ratio DECIMAL(5,2),
    quick_ratio DECIMAL(5,2),
    
    -- Turnover Ratios
    gross_asset_turnover DECIMAL(5,2),
    total_asset_turnover DECIMAL(5,2),
    
    -- Cost Structure
    cost_of_sales BIGINT,
    cost_of_materials BIGINT,
    power_fuel_cost BIGINT,
    
    -- Currency Information
    currency VARCHAR(3),              -- Currency for financial metrics
    revenue_currency VARCHAR(3),     -- Currency for revenue
    ebitda_currency VARCHAR(3),      -- Currency for EBITDA
    pat_currency VARCHAR(3),          -- Currency for PAT
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Enhanced financials_annual table with comprehensive metrics
CREATE TABLE IF NOT EXISTS financials_annual (
    id SERIAL PRIMARY KEY,
    company_id VARCHAR(50) REFERENCES companies(company_id),
    period_type VARCHAR(20),
    period_end_date DATE,
    
    -- Revenue and Profitability
    revenue BIGINT,
    ebitda BIGINT,
    ebit BIGINT,
    pat BIGINT,
    eps DECIMAL(10,2),
    
    -- Margins
    ebitda_margin DECIMAL(5,2),
    ebit_margin DECIMAL(5,2),
    net_profit_margin DECIMAL(5,2),
    
    -- Return Ratios
    roe DECIMAL(5,2),
    roce DECIMAL(5,2),
    
    -- Leverage Ratios
    de_ratio DECIMAL(5,2),
    interest_coverage_ratio DECIMAL(5,2),
    
    -- Working Capital Metrics
    receivables_days DECIMAL(5,2),
    inventory_days DECIMAL(5,2),
    payables_days DECIMAL(5,2),
    current_ratio DECIMAL(5,2),
    quick_ratio DECIMAL(5,2),
    
    -- Turnover Ratios
    gross_asset_turnover DECIMAL(5,2),
    total_asset_turnover DECIMAL(5,2),
    
    -- Cost Structure
    cost_of_sales BIGINT,
    cost_of_materials BIGINT,
    power_fuel_cost BIGINT,
    
    -- Currency Information
    currency VARCHAR(3),              -- Currency for financial metrics
    revenue_currency VARCHAR(3),     -- Currency for revenue
    ebitda_currency VARCHAR(3),      -- Currency for EBITDA
    pat_currency VARCHAR(3),          -- Currency for PAT
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Enhanced reports table with additional fields
CREATE TABLE IF NOT EXISTS reports (
    report_id SERIAL PRIMARY KEY,
    company_id VARCHAR(50) REFERENCES companies(company_id),
    analyst_name VARCHAR(255),
    analyst_firm VARCHAR(100),          -- Analyst firm name
    rating VARCHAR(20),
    target_price DECIMAL(10,2),
    current_market_price DECIMAL(10,2),  -- Added CMP
    expected_return_pct DECIMAL(5,2),   -- Added expected return
    report_date DATE,
    period VARCHAR(50),                 -- Added period (Q4FY24)
    source VARCHAR(100),                -- Added source (e.g., geojit.com)
    summary TEXT,
    investment_horizon VARCHAR(50),     -- Added investment horizon
    currency VARCHAR(3),                -- Currency for price targets
    target_price_currency VARCHAR(3),  -- Currency for target price
    current_price_currency VARCHAR(3), -- Currency for current price
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Enhanced valuation_sotp table
CREATE TABLE IF NOT EXISTS valuation_sotp (
    id SERIAL PRIMARY KEY,
    company_id VARCHAR(50) REFERENCES companies(company_id),
    segment VARCHAR(100),
    valuation BIGINT,
    per_share_value DECIMAL(10,2),
    valuation_date DATE,
    valuation_method VARCHAR(50),       -- Added valuation method
    currency VARCHAR(3),                -- Currency for SOTP valuation
    valuation_currency VARCHAR(3),     -- Currency for valuation
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Enhanced shareholding table
CREATE TABLE IF NOT EXISTS shareholding (
    id SERIAL PRIMARY KEY,
    company_id VARCHAR(50) REFERENCES companies(company_id),
    shareholder_type VARCHAR(50),
    percentage DECIMAL(5,2),
    shares BIGINT,
    period_end_date DATE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Enhanced price_performance table
CREATE TABLE IF NOT EXISTS price_performance (
    id SERIAL PRIMARY KEY,
    company_id VARCHAR(50) REFERENCES companies(company_id),
    period VARCHAR(20),
    absolute_return DECIMAL(10,2),
    relative_return DECIMAL(10,2),
    benchmark_return DECIMAL(10,2),
    period_end_date DATE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- New table for valuation metrics
CREATE TABLE IF NOT EXISTS valuation_metrics (
    id SERIAL PRIMARY KEY,
    company_id VARCHAR(50) REFERENCES companies(company_id),
    period_end_date DATE,
    period_type VARCHAR(20),  -- 'quarterly' or 'annual'
    
    -- Price-based ratios
    pe_ratio DECIMAL(10,2),
    pb_ratio DECIMAL(10,2),
    ps_ratio DECIMAL(10,2),
    
    -- Enterprise value ratios
    ev_sales DECIMAL(10,2),
    ev_ebitda DECIMAL(10,2),
    ev_ebit DECIMAL(10,2),
    
    -- Market metrics
    market_cap BIGINT,
    enterprise_value BIGINT,
    
    -- Currency Information
    currency VARCHAR(3),              -- Currency for valuation metrics
    market_cap_currency VARCHAR(3),  -- Currency for market cap
    enterprise_value_currency VARCHAR(3), -- Currency for enterprise value
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- New table for document metadata
CREATE TABLE IF NOT EXISTS document_metadata (
    id SERIAL PRIMARY KEY,
    company_id VARCHAR(50) REFERENCES companies(company_id),
    filename VARCHAR(255),
    file_path VARCHAR(500),
    document_type VARCHAR(50),  -- 'research_report', 'earnings_update', etc.
    report_date DATE,
    period VARCHAR(50),
    source VARCHAR(100),
    analyst_name VARCHAR(255),
    rating VARCHAR(20),
    target_price DECIMAL(10,2),
    current_price DECIMAL(10,2),
    expected_return DECIMAL(5,2),
    upload_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    processing_status VARCHAR(50) DEFAULT 'pending',
    extracted_text TEXT,
    extracted_fields JSONB,  -- Store AI-extracted structured data
    vector_embedding vector(3072),  -- Store OpenAI embeddings using pgvector
    embedding_model VARCHAR(50),  -- Track which model was used
    error_message TEXT
);

-- Table for document chunk embeddings
CREATE TABLE IF NOT EXISTS document_chunks (
    id SERIAL PRIMARY KEY,
    document_id INTEGER REFERENCES document_metadata(id) ON DELETE CASCADE,
    chunk_index INTEGER NOT NULL,
    chunk_text TEXT NOT NULL,
    vector_embedding vector(3072),  -- OpenAI embeddings
    embedding_model VARCHAR(50),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create comprehensive indexes for better performance
CREATE INDEX IF NOT EXISTS idx_companies_sector ON companies(sector);
CREATE INDEX IF NOT EXISTS idx_companies_subsector ON companies(subsector);
CREATE INDEX IF NOT EXISTS idx_companies_name ON companies(name);
CREATE INDEX IF NOT EXISTS idx_companies_ticker_primary ON companies(ticker_primary);
CREATE INDEX IF NOT EXISTS idx_companies_ticker_nse ON companies(ticker_nse);
CREATE INDEX IF NOT EXISTS idx_companies_ticker_bse ON companies(ticker_bse);
CREATE INDEX IF NOT EXISTS idx_companies_ticker_bloomberg ON companies(ticker_bloomberg);
CREATE INDEX IF NOT EXISTS idx_companies_exchange ON companies(exchange);
CREATE INDEX IF NOT EXISTS idx_companies_country ON companies(country);
CREATE INDEX IF NOT EXISTS idx_companies_currency ON companies(currency);
CREATE INDEX IF NOT EXISTS idx_companies_industry ON companies(industry);

-- Vector similarity indexes for fast semantic search
-- Note: No index for 3072-dimensional vectors (OpenAI text-embedding-3-large)
-- pgvector will use sequential scan for similarity search
-- For better performance with large datasets, consider using a smaller embedding model

CREATE INDEX IF NOT EXISTS idx_business_segments_company ON business_segments(company_id);
CREATE INDEX IF NOT EXISTS idx_business_segments_date ON business_segments(period_end_date);

CREATE INDEX IF NOT EXISTS idx_financials_quarterly_company ON financials_quarterly(company_id);
CREATE INDEX IF NOT EXISTS idx_financials_quarterly_date ON financials_quarterly(period_end_date);
CREATE INDEX IF NOT EXISTS idx_financials_annual_company ON financials_annual(company_id);
CREATE INDEX IF NOT EXISTS idx_financials_annual_date ON financials_annual(period_end_date);

CREATE INDEX IF NOT EXISTS idx_reports_company ON reports(company_id);
CREATE INDEX IF NOT EXISTS idx_reports_date ON reports(report_date);
CREATE INDEX IF NOT EXISTS idx_reports_rating ON reports(rating);
CREATE INDEX IF NOT EXISTS idx_reports_source ON reports(source);

CREATE INDEX IF NOT EXISTS idx_valuation_metrics_company ON valuation_metrics(company_id);
CREATE INDEX IF NOT EXISTS idx_valuation_metrics_date ON valuation_metrics(period_end_date);

CREATE INDEX IF NOT EXISTS idx_document_metadata_company ON document_metadata(company_id);
CREATE INDEX IF NOT EXISTS idx_document_metadata_date ON document_metadata(report_date);
CREATE INDEX IF NOT EXISTS idx_document_metadata_source ON document_metadata(source);
CREATE INDEX IF NOT EXISTS idx_document_metadata_status ON document_metadata(processing_status);

-- Create views for common queries
CREATE VIEW company_financial_summary AS
SELECT 
    c.company_id,
    c.name,
    c.ticker_primary,
    c.exchange,
    c.country,
    c.currency,
    c.sector,
    c.industry,
    fq.revenue,
    fq.ebitda,
    fq.pat,
    fq.ebitda_margin,
    fq.roe,
    fq.period_end_date,
    fq.currency as financial_currency
FROM companies c
LEFT JOIN financials_quarterly fq ON c.company_id = fq.company_id
WHERE fq.period_end_date = (
    SELECT MAX(period_end_date) 
    FROM financials_quarterly fq2 
    WHERE fq2.company_id = c.company_id
);

CREATE VIEW latest_reports AS
SELECT 
    c.name,
    c.ticker_primary,
    c.exchange,
    c.country,
    c.currency,
    r.rating,
    r.target_price,
    r.current_market_price,
    r.expected_return_pct,
    r.report_date,
    r.source,
    r.currency as report_currency,
    r.target_price_currency
FROM companies c
JOIN reports r ON c.company_id = r.company_id
WHERE r.report_date = (
    SELECT MAX(report_date) 
    FROM reports r2 
    WHERE r2.company_id = c.company_id
);

-- Database schema is ready for data ingestion
-- No sample data inserted - ready for document processing
