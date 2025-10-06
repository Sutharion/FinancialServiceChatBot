"""
Search Tools for Financial Services Assistant
"""

import logging
from typing import List, Dict, Any, Optional

logger = logging.getLogger(__name__)

class SearchTools:
    async def search_companies(self, search_term: str, sector: Optional[str], 
                             location: Optional[str], limit: Optional[int], postgres_client) -> Dict[str, Any]:
        """Search for companies by various criteria"""
        try:
            query = """
                SELECT 
                    company_id,
                    name,
                    ticker_nse,
                    ticker_bse,
                    sector,
                    location,
                    market_cap
                FROM companies 
                WHERE name ILIKE $1
            """
            
            params = [f"%{search_term}%"]
            param_index = 2
            
            if sector:
                query += f" AND sector = ${param_index}"
                params.append(sector)
                param_index += 1
            
            if location:
                query += f" AND location = ${param_index}"
                params.append(location)
                param_index += 1
            
            query += f" ORDER BY market_cap DESC NULLS LAST LIMIT ${param_index}"
            params.append(limit or 10)
            
            results = await postgres_client.query(query, params)
            
            return {
                "search_term": search_term,
                "sector": sector,
                "location": location,
                "limit": limit or 10,
                "companies": results,
                "total_found": len(results),
                "searched_at": str(__import__("asyncio").get_event_loop().time())
            }
        except Exception as error:
            raise Exception(f"Failed to search companies: {error}")
    
    async def search_by_ticker(self, ticker: str, exchange: Optional[str], postgres_client) -> Dict[str, Any]:
        """Search for companies by ticker symbol"""
        try:
            query = """
                SELECT 
                    company_id,
                    name,
                    ticker_nse,
                    ticker_bse,
                    sector,
                    location,
                    market_cap
                FROM companies 
                WHERE 
            """
            
            params = []
            if exchange == "NSE" or not exchange:
                query += "ticker_nse = $1"
                params.append(ticker)
            elif exchange == "BSE":
                query += "ticker_bse = $1"
                params.append(ticker)
            else:
                query += "(ticker_nse = $1 OR ticker_bse = $1)"
                params.append(ticker)
            
            results = await postgres_client.query(query, params)
            
            return {
                "ticker": ticker,
                "exchange": exchange,
                "companies": results,
                "found": len(results) > 0,
                "searched_at": str(__import__("asyncio").get_event_loop().time())
            }
        except Exception as error:
            raise Exception(f"Failed to search by ticker: {error}")
    
    async def get_sector_companies(self, sector: str, limit: Optional[int], postgres_client) -> Dict[str, Any]:
        """Get companies in a specific sector"""
        try:
            query = """
                SELECT 
                    company_id,
                    name,
                    ticker_nse,
                    ticker_bse,
                    sector,
                    location,
                    market_cap
                FROM companies 
                WHERE sector = $1
                ORDER BY market_cap DESC NULLS LAST
                LIMIT $2
            """
            
            results = await postgres_client.query(query, [sector, limit or 20])
            
            return {
                "sector": sector,
                "limit": limit or 20,
                "companies": results,
                "total_found": len(results),
                "searched_at": str(__import__("asyncio").get_event_loop().time())
            }
        except Exception as error:
            raise Exception(f"Failed to get sector companies: {error}")
