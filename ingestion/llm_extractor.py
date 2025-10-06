#!/usr/bin/env python3
"""
Advanced LLM-based Financial Document Extractor
Uses sophisticated prompts to handle varying document structures
"""

import json
import openai
from typing import Dict, Any, List
import asyncio

class FinancialLLMExtractor:
    """Advanced LLM-based financial document extractor"""
    
    def __init__(self):
        import os
        from dotenv import load_dotenv
        load_dotenv()
        self.client = openai.OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    
    def create_comprehensive_prompt(self, text: str) -> str:
        """Create a comprehensive prompt for financial data extraction"""
        return f"""
You are an expert financial analyst with deep knowledge of global equity research reports, quarterly results, and financial statements. Your task is to extract structured financial data from research reports with high accuracy.

DOCUMENT TEXT:
{text[:8000]}  # Limit to first 8000 characters for context

EXTRACTION REQUIREMENTS:
Extract the following information from this financial document. Be thorough and look for data in various formats, tables, and sections. If information is not found, use null.

COMPANY INFORMATION:
- company_name: Full company name (e.g., "Apple Inc.", "Tesla Inc.", "Reliance Industries Limited")
- ticker_symbol: Stock exchange ticker symbol (e.g., "AAPL", "TSLA", "RELIANCE")
- sector: Industry sector (e.g., "Technology", "Automotive", "Energy", "Healthcare")
- subsector: More specific business area if mentioned
- currency: Primary reporting currency (e.g., "USD", "EUR", "GBP", "JPY", "INR", "CNY")
- country: Country of incorporation (e.g., "United States", "India", "Germany", "Japan")
- exchange: Primary stock exchange (e.g., "NYSE", "NASDAQ", "NSE", "BSE", "LSE", "TSE")

ANALYST & RATING INFORMATION:
- analyst_name: Name of the analyst or research firm
- rating: Investment rating (BUY, HOLD, SELL, ACCUMULATE, REDUCE, OUTPERFORM, UNDERPERFORM)
- target_price: Target price (numeric value only, maintain original currency)
- current_price: Current market price (numeric value only, maintain original currency)
- expected_return: Expected return percentage (numeric value only)
- report_date: Date of the report (YYYY-MM-DD format)
- period: Fiscal period (e.g., "Q4FY24", "FY24", "Q1FY25", "Q4 2024", "FY 2024")
- source: Publisher/source of the report
- investment_horizon: Investment time frame (e.g., "12 Months", "6 Months", "Long-term")

FINANCIAL METRICS (Latest Quarter/Period):
- revenue: Total revenue (numeric value only, maintain original currency units)
  For financial services companies (banks, NBFCs, insurance), use Net Interest Income (NII) as revenue
  For other companies, use traditional revenue/sales/turnover
- ebitda: EBITDA (numeric value only, maintain original currency units)
- ebit: EBIT (numeric value only, maintain original currency units)
- pat: Profit After Tax/Net Income (numeric value only, maintain original currency units)
- eps: Earnings Per Share (numeric value only, maintain original currency units)

MARGINS & RATIOS:
- ebitda_margin: EBITDA margin percentage (numeric value only)
- ebit_margin: EBIT margin percentage (numeric value only)
- net_profit_margin: Net profit margin percentage (numeric value only)
- roe: Return on Equity percentage (numeric value only)
- roce: Return on Capital Employed percentage (numeric value only)

VALUATION METRICS:
- pe_ratio: Price-to-Earnings ratio (numeric value only)
- pb_ratio: Price-to-Book ratio (numeric value only)
- ps_ratio: Price-to-Sales ratio (numeric value only)
- market_cap: Market capitalization (numeric value only, maintain original currency units)
- enterprise_value: Enterprise value (numeric value only, maintain original currency units)

LEVERAGE & EFFICIENCY:
- de_ratio: Debt-to-Equity ratio (numeric value only)
- interest_coverage_ratio: Interest coverage ratio (numeric value only)
- current_ratio: Current ratio (numeric value only)
- quick_ratio: Quick ratio (numeric value only)

WORKING CAPITAL METRICS:
- receivables_days: Receivables days (numeric value only)
- inventory_days: Inventory days (numeric value only)
- payables_days: Payables days (numeric value only)

TURNOVER RATIOS:
- gross_asset_turnover: Gross asset turnover (numeric value only)
- total_asset_turnover: Total asset turnover (numeric value only)

COST STRUCTURE:
- cost_of_sales: Cost of sales (numeric value only, maintain original currency units)
- cost_of_materials: Cost of materials (numeric value only, maintain original currency units)
- power_fuel_cost: Power and fuel cost (numeric value only, maintain original currency units)

BUSINESS SEGMENTS (if available):
- business_segments: Array of objects with segment_name and segment_revenue

SHAREHOLDING PATTERN (if available):
- shareholding: Array of objects with shareholder_type and percentage

VALUATION SOTP (Sum of Parts):
- valuation_sotp: Array of objects with segment and valuation

IMPORTANT INSTRUCTIONS:
1. Look for data in tables, bullet points, and narrative text
2. Extract currency information from document headers, financial statements, or price data
3. Maintain original currency units (USD, EUR, GBP, JPY, INR, etc.) - do not convert
4. Extract only numeric values for financial metrics (no currency symbols)
5. For dates, use YYYY-MM-DD format
6. Be flexible with document structure - data might be in different sections
7. Look for both current period and historical data - extract ALL available periods
8. For historical_financials, include at least 2-3 previous quarters/years if available
9. If multiple values exist for the same metric, use the most recent or relevant one
9. For ratios and percentages, extract the numeric value only
10. If a field is not found or unclear, use null
11. Pay special attention to tables, financial statements, and key metrics sections
12. Handle different accounting standards (US GAAP, IFRS, local standards)
13. Extract data regardless of company location or exchange
14. Look for currency indicators like "$", "€", "£", "¥", "₹", "CN¥" or text like "USD", "EUR", "GBP", "JPY", "INR"
15. CRITICAL: For financial services companies (banks, NBFCs, insurance, fintech):
    - Use Net Interest Income (NII) as the revenue field
    - Look for "Net Interest Income", "NII", "Interest Income" in financial tables
    - For NBFCs and banks, NII is the primary revenue metric, not traditional sales

OUTPUT FORMAT:
Return a valid JSON object with all the above fields. Do not include any explanatory text, only the JSON object.

EXAMPLE OUTPUT STRUCTURE:
{{
  "company_name": "Apple Inc.",
  "ticker_symbol": "AAPL",
  "sector": "Technology",
  "currency": "USD",
  "country": "United States",
  "exchange": "NASDAQ",
  "analyst_name": "Goldman Sachs",
  "rating": "BUY",
  "target_price": 250,
  "current_price": 200,
  "expected_return": 25,
  "revenue": 123000,
  "ebitda": 45000,
  "pat": 35000,
  "eps": 2.15,
  "pe_ratio": 18.5,
  "pb_ratio": 3.2,
  "business_segments": [
    {{"segment_name": "iPhone", "segment_revenue": 70000}},
    {{"segment_name": "Services", "segment_revenue": 20000}}
  ],
  "historical_financials": [
    {{
      "period": "Q4 FY24",
      "period_end_date": "2024-09-30",
      "revenue": 120000,
      "ebitda": 44000,
      "pat": 34000,
      "eps": 2.10
    }},
    {{
      "period": "Q3 FY24", 
      "period_end_date": "2024-06-30",
      "revenue": 115000,
      "ebitda": 42000,
      "pat": 32000,
      "eps": 2.00
    }}
  ]
}}
"""

    def extract_financial_data(self, text: str) -> Dict[str, Any]:
        """Extract comprehensive financial data using LLM"""
        try:
            prompt = self.create_comprehensive_prompt(text)
            
            response = self.client.chat.completions.create(
                model="gpt-4o",  # Using GPT-4 for better accuracy
                messages=[
                    {
                        "role": "system", 
                        "content": "You are an expert financial analyst specializing in Indian equity research reports. Extract financial data with high accuracy and attention to detail."
                    },
                    {
                        "role": "user", 
                        "content": prompt
                    }
                ],
                temperature=0.1,  # Low temperature for consistent results
                max_tokens=4000
            )
            
            result = response.choices[0].message.content.strip()
            
            # Clean the response to ensure it's valid JSON
            if result.startswith('```json'):
                result = result[7:]
            if result.endswith('```'):
                result = result[:-3]
            
            return json.loads(result)
            
        except json.JSONDecodeError as e:
            print(f"JSON decode error: {str(e)}")
            print(f"Raw response: {result}")
            return {}
        except Exception as e:
            print(f"Error in LLM extraction: {str(e)}")
            return {}

    def extract_business_segments(self, text: str) -> List[Dict[str, Any]]:
        """Extract business segment information specifically"""
        try:
            segment_prompt = f"""
Extract business segment information from this financial document:

{text[:4000]}

Look for:
- Segment names (e.g., "iPhone", "Services", "Automotive", "Energy", "Pharmaceuticals", "API", "Formulations")
- Segment revenues (maintain original currency units)
- Segment EBITDA or margins if available

Return as JSON array:
[
  {{"segment_name": "Segment 1", "segment_revenue": 1000, "segment_ebitda": 200}},
  {{"segment_name": "Segment 2", "segment_revenue": 500, "segment_ebitda": 100}}
]

If no segments found, return empty array: []
"""
            
            response = self.client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {"role": "system", "content": "Extract business segment data from financial documents."},
                    {"role": "user", "content": segment_prompt}
                ],
                temperature=0.1
            )
            
            result = response.choices[0].message.content.strip()
            if result.startswith('```json'):
                result = result[7:]
            if result.endswith('```'):
                result = result[:-3]
            
            return json.loads(result)
            
        except Exception as e:
            print(f"Error extracting business segments: {str(e)}")
            return []

    def extract_shareholding(self, text: str) -> List[Dict[str, Any]]:
        """Extract shareholding pattern information"""
        try:
            shareholding_prompt = f"""
Extract shareholding pattern from this financial document:

{text[:4000]}

Look for:
- Promoter/Insider holding percentage
- Institutional holding percentage
- Public/Retail holding percentage
- FII/DII holdings (Foreign/Domestic Institutional Investors)
- Mutual fund holdings
- Pension fund holdings
- Government holdings
- Employee stock ownership

Return as JSON array:
[
  {{"shareholder_type": "Promoters/Insiders", "percentage": 34.6}},
  {{"shareholder_type": "Institutions", "percentage": 25.8}},
  {{"shareholder_type": "Public", "percentage": 39.6}}
]

If no shareholding data found, return empty array: []
"""
            
            response = self.client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {"role": "system", "content": "Extract shareholding pattern from financial documents."},
                    {"role": "user", "content": shareholding_prompt}
                ],
                temperature=0.1
            )
            
            result = response.choices[0].message.content.strip()
            if result.startswith('```json'):
                result = result[7:]
            if result.endswith('```'):
                result = result[:-3]
            
            return json.loads(result)
            
        except Exception as e:
            print(f"Error extracting shareholding: {str(e)}")
            return []

    def extract_valuation_sotp(self, text: str) -> List[Dict[str, Any]]:
        """Extract Sum of Parts valuation"""
        try:
            sotp_prompt = f"""
Extract Sum of Parts (SOTP) valuation from this financial document:

{text[:4000]}

Look for:
- Business segment valuations
- Subsidiary valuations
- Asset valuations
- Discounted cash flow valuations

Return as JSON array:
[
  {{"segment": "Aluminium Business", "valuation": 50000}},
  {{"segment": "Copper Business", "valuation": 30000}},
  {{"segment": "Cash & Investments", "valuation": 10000}}
]

If no SOTP data found, return empty array: []
"""
            
            response = self.client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {"role": "system", "content": "Extract Sum of Parts valuation from financial documents."},
                    {"role": "user", "content": sotp_prompt}
                ],
                temperature=0.1
            )
            
            result = response.choices[0].message.content.strip()
            if not result:
                print("  ⚠️  Empty response from LLM for SOTP valuation")
                return []
            
            if result.startswith('```json'):
                result = result[7:]
            if result.endswith('```'):
                result = result[:-3]
            
            # Handle empty or invalid responses
            if result.strip() in ['[]', 'null', '']:
                return []
            
            return json.loads(result)
            
        except json.JSONDecodeError as e:
            print(f"  ⚠️  JSON parsing error for SOTP valuation: {str(e)}")
            return []
        except Exception as e:
            print(f"Error extracting SOTP valuation: {str(e)}")
            return []

    def extract_all_data(self, text: str) -> Dict[str, Any]:
        """Extract all financial data using comprehensive LLM approach"""
        print("🔍 Extracting financial data with advanced LLM...")
        
        # Main extraction
        main_data = self.extract_financial_data(text)
        
        # Additional extractions for complex data
        business_segments = self.extract_business_segments(text)
        shareholding = self.extract_shareholding(text)
        valuation_sotp = self.extract_valuation_sotp(text)
        
        # Combine all data
        combined_data = {
            **main_data,
            'business_segments': business_segments,
            'shareholding': shareholding,
            'valuation_sotp': valuation_sotp
        }
        
        return combined_data

# Test function
def test_llm_extractor():
    """Test the LLM extractor on a sample document"""
    import fitz
    
    # Test on sample document
    sample_file = "/Users/sprabu/code/financialServices/FRD Latest Report Updates/Hindalco Industries_20240604.pdf"
    
    try:
        # Extract text
        doc = fitz.open(sample_file)
        text = ""
        for page in doc:
            text += page.get_text()
        doc.close()
        
        # Extract data
        extractor = FinancialLLMExtractor()
        data = extractor.extract_all_data(text)
        
        print("=== LLM EXTRACTION RESULTS ===")
        print(json.dumps(data, indent=2, default=str))
        return data
        
    except Exception as e:
        print(f"Error testing LLM extractor: {str(e)}")
        return {}

if __name__ == "__main__":
    test_llm_extractor()
