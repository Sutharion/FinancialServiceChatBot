#!/usr/bin/env python3
"""
Enhanced Data Extractor for Missing Financial Data Points
Extracts market data, shareholding, and price performance information
"""

import json
import re
from typing import Dict, List, Any, Optional
from openai import AsyncOpenAI
import os

class EnhancedDataExtractor:
    def __init__(self):
        self.openai = AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    
    async def extract_market_data(self, text: str) -> Dict[str, Any]:
        """Extract market cap, enterprise value, shares, etc."""
        
        prompt = f"""
        Extract market data from this financial text:
        
        {text[:2000]}
        
        Look for and extract:
        1. Market Cap (in crores)
        2. Enterprise Value (in crores) 
        3. Outstanding Shares (in crores)
        4. Free Float percentage
        5. Dividend Yield percentage
        6. Face Value
        7. Beta
        8. 52-week high price
        9. 52-week low price
        10. 6-month average volume
        
        Return JSON:
        {{
            "market_cap": number,
            "enterprise_value": number,
            "outstanding_shares": number,
            "free_float": number,
            "dividend_yield": number,
            "face_value": number,
            "beta": number,
            "week_52_high": number,
            "week_52_low": number,
            "avg_volume_6m": number
        }}
        """
        
        try:
            response = await self.openai.chat.completions.create(
                model="gpt-4o",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.1,
                max_tokens=500
            )
            
            result = json.loads(response.choices[0].message.content)
            return result
            
        except Exception as e:
            print(f"Error extracting market data: {e}")
            return {}
    
    async def extract_shareholding_data(self, text: str) -> List[Dict[str, Any]]:
        """Extract shareholding pattern data"""
        
        prompt = f"""
        Extract shareholding data from this financial text:
        
        {text[:2000]}
        
        Look for shareholding percentages across different quarters:
        - Promoters
        - FIIs (Foreign Institutional Investors)
        - MFs/Institutional
        - Public
        - Others
        - Promoters' pledge
        
        Return JSON array with quarters:
        [
            {{
                "period": "Q2FY24",
                "period_end_date": "2024-09-30",
                "promoters": number,
                "fiis": number,
                "mfs_institutional": number,
                "public": number,
                "others": number,
                "promoters_pledge": number
            }}
        ]
        """
        
        try:
            response = await self.openai.chat.completions.create(
                model="gpt-4o",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.1,
                max_tokens=800
            )
            
            result = json.loads(response.choices[0].message.content)
            return result if isinstance(result, list) else []
            
        except Exception as e:
            print(f"Error extracting shareholding data: {e}")
            return []
    
    async def extract_price_performance(self, text: str) -> Dict[str, Any]:
        """Extract price performance data"""
        
        prompt = f"""
        Extract price performance data from this financial text:
        
        {text[:2000]}
        
        Look for:
        1. Absolute returns (3M, 6M, 1Y)
        2. Relative returns vs benchmark (Sensex)
        3. 52-week high and low prices
        4. Volume data
        
        Return JSON:
        {{
            "week_52_high": number,
            "week_52_low": number,
            "avg_volume_6m": number,
            "return_3m": number,
            "return_6m": number,
            "return_1y": number,
            "relative_return_3m": number,
            "relative_return_6m": number,
            "relative_return_1y": number
        }}
        """
        
        try:
            response = await self.openai.chat.completions.create(
                model="gpt-4o",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.1,
                max_tokens=500
            )
            
            result = json.loads(response.choices[0].message.content)
            return result
            
        except Exception as e:
            print(f"Error extracting price performance: {e}")
            return {}
    
    async def extract_comprehensive_data(self, text: str) -> Dict[str, Any]:
        """Extract all missing data points in one go"""
        
        prompt = f"""
        Extract comprehensive financial data from this text:
        
        {text[:3000]}
        
        Extract ALL of the following data points:
        
        1. MARKET DATA:
           - Market Cap (in crores)
           - Enterprise Value (in crores)
           - Outstanding Shares (in crores)
           - Free Float percentage
           - Dividend Yield percentage
           - Face Value
           - Beta
           - 52-week high price
           - 52-week low price
           - 6-month average volume
        
        2. SHAREHOLDING DATA (for each quarter):
           - Promoters percentage
           - FIIs percentage
           - MFs/Institutional percentage
           - Public percentage
           - Others percentage
           - Promoters' pledge percentage
        
        3. PRICE PERFORMANCE:
           - 3-month absolute return
           - 6-month absolute return
           - 1-year absolute return
           - 3-month relative return vs Sensex
           - 6-month relative return vs Sensex
           - 1-year relative return vs Sensex
        
        Return comprehensive JSON:
        {{
            "market_data": {{
                "market_cap": number,
                "enterprise_value": number,
                "outstanding_shares": number,
                "free_float": number,
                "dividend_yield": number,
                "face_value": number,
                "beta": number,
                "week_52_high": number,
                "week_52_low": number,
                "avg_volume_6m": number
            }},
            "shareholding": [
                {{
                    "period": "Q2FY24",
                    "period_end_date": "2024-09-30",
                    "promoters": number,
                    "fiis": number,
                    "mfs_institutional": number,
                    "public": number,
                    "others": number,
                    "promoters_pledge": number
                }}
            ],
            "price_performance": {{
                "return_3m": number,
                "return_6m": number,
                "return_1y": number,
                "relative_return_3m": number,
                "relative_return_6m": number,
                "relative_return_1y": number
            }}
        }}
        """
        
        try:
            response = await self.openai.chat.completions.create(
                model="gpt-4o",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.1,
                max_tokens=1500
            )
            
            result = json.loads(response.choices[0].message.content)
            return result
            
        except Exception as e:
            print(f"Error extracting comprehensive data: {e}")
            return {}

# Example usage
async def main():
    extractor = EnhancedDataExtractor()
    
    # Sample text with financial data
    sample_text = """
    Company Data:
    Market Cap (cr): Rs. 158,857
    Enterprise Value (cr): Rs. 360,493
    Outstanding Shares (cr): 66.3
    Free Float: 56.0%
    Dividend Yield: 0.4%
    52 week high: Rs. 2,535
    52 week low: Rs. 1,691
    6m average volume (lacs): 8.6
    Beta: 1.0
    Face value: Rs. 2
    
    Shareholding (%):
    Q2FY24: Promoters 42.8, FII's 16.1, MFs/Insti 17.3, Public 21.2, Others 2.7
    Q3FY24: Promoters 42.8, FII's 16.4, MFs/Insti 17.0, Public 21.1, Others 2.7
    Q4FY24: Promoters 43.1, FII's 16.5, MFs/Insti 17.0, Public 20.8, Others 2.6
    
    Price Performance:
    3 Month: 9.5% (vs Sensex 2.8%)
    6 Month: 19.8% (vs Sensex 11.4%)
    1 Year: 40.0% (vs Sensex 18.5%)
    """
    
    result = await extractor.extract_comprehensive_data(sample_text)
    print(json.dumps(result, indent=2))

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
