"""
Database Tools for Financial Services Assistant
"""

import logging
from typing import List, Dict, Any, Optional

logger = logging.getLogger(__name__)

class DatabaseTools:
    async def query_database(self, query: str, query_type: str, postgres_client) -> Dict[str, Any]:
        """Execute a database query"""
        try:
            # Basic SQL injection protection - only allow SELECT statements
            trimmed_query = query.strip().lower()
            if not trimmed_query.startswith('select'):
                raise ValueError("Only SELECT queries are allowed")
            
            results = await postgres_client.query(query)
            
            return {
                "query_type": query_type,
                "row_count": len(results),
                "data": results,
                "executed_at": str(__import__("asyncio").get_event_loop().time())
            }
        except Exception as error:
            raise Exception(f"Database query failed: {error}")
    
    async def get_company_financials(self, company_id: str, period: str, metrics: List[str], postgres_client) -> Dict[str, Any]:
        """Get company financial data"""
        try:
            query = """
                SELECT 
                    c.name,
                    c.ticker_nse,
                    c.ticker_bse,
                    f.period_type,
                    f.period_end_date,
                    f.revenue,
                    f.ebitda,
                    f.pat,
                    f.eps,
                    f.pe_ratio,
                    f.roe,
                    f.de_ratio
                FROM companies c
                JOIN financials_quarterly f ON c.company_id = f.company_id
                WHERE c.company_id = $1
            """
            
            params = [company_id]
            
            if period == "latest":
                query += " ORDER BY f.period_end_date DESC LIMIT 1"
            elif period == "quarterly":
                query += " AND f.period_type = 'quarterly' ORDER BY f.period_end_date DESC LIMIT 4"
            elif period == "annual":
                query += " AND f.period_type = 'annual' ORDER BY f.period_end_date DESC LIMIT 2"
            
            results = await postgres_client.query(query, params)
            
            return {
                "company_id": company_id,
                "period": period,
                "metrics": metrics,
                "financial_data": results,
                "retrieved_at": str(__import__("asyncio").get_event_loop().time())
            }
        except Exception as error:
            raise Exception(f"Failed to get company financials: {error}")
    
    async def get_analyst_reports(self, company_id: str, report_type: str, rating_filter: Optional[str], 
                                 date_range: Optional[str], postgres_client) -> Dict[str, Any]:
        """Get analyst reports for a company"""
        try:
            query = """
                SELECT 
                    r.report_id,
                    r.analyst_name,
                    r.rating,
                    r.target_price,
                    r.report_date,
                    r.summary,
                    c.name as company_name
                FROM reports r
                JOIN companies c ON r.company_id = c.company_id
                WHERE r.company_id = $1
            """
            
            params = [company_id]
            
            if rating_filter:
                query += f" AND r.rating = ${len(params) + 1}"
                params.append(rating_filter)
            
            if date_range:
                days = self._get_date_range_days(date_range)
                query += f" AND r.report_date >= CURRENT_DATE - INTERVAL '{days} days'"
            
            query += " ORDER BY r.report_date DESC"
            
            if report_type == "latest":
                query += " LIMIT 1"
            elif report_type == "by_rating" and rating_filter:
                query += " LIMIT 5"
            
            results = await postgres_client.query(query, params)
            
            return {
                "company_id": company_id,
                "report_type": report_type,
                "rating_filter": rating_filter,
                "date_range": date_range,
                "reports": results,
                "retrieved_at": str(__import__("asyncio").get_event_loop().time())
            }
        except Exception as error:
            raise Exception(f"Failed to get analyst reports: {error}")
    
    def _get_date_range_days(self, date_range: str) -> int:
        """Convert date range string to days"""
        range_map = {
            "last_7_days": 7,
            "last_30_days": 30,
            "last_quarter": 90,
            "last_6_months": 180,
            "last_year": 365
        }
        return range_map.get(date_range, 30)
