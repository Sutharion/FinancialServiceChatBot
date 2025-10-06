"""
Query Tools for Financial Services Assistant
Handles both quantitative and qualitative queries with automatic fallback
"""

import json
import logging
import re
from typing import List, Dict, Any, Optional, Tuple
from openai import AsyncOpenAI
import os

logger = logging.getLogger(__name__)

class QueryTools:
    def __init__(self):
        self.openai = AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    
    async def classify_query(self, user_query: str) -> Dict[str, Any]:
        """Classify whether a query is quantitative (needs SQL) or qualitative (needs vector search)"""
        try:
            # Use OpenAI to classify the query
            classification_prompt = f"""
            Analyze this financial query and determine if it's quantitative or qualitative:

            Query: "{user_query}"

            Quantitative queries:
            - Ask for specific numbers, metrics, or data points
            - Request calculations, comparisons, or rankings
            - Need structured data from database tables
            - Examples: "What is the revenue of Reliance?", "Show me top 5 companies by market cap", "Compare P/E ratios"

            Qualitative queries:
            - Ask for explanations, analysis, or insights
            - Request opinions, recommendations, or interpretations
            - Need document content or analysis
            - Examples: "What are the growth prospects for IT sector?", "Explain the business model", "What are the risks?"

            Respond with JSON:
            {{
                "query_type": "quantitative" or "qualitative",
                "confidence": 0.0-1.0,
                "reasoning": "brief explanation",
                "suggested_approach": "SQL query" or "vector search" or "both"
            }}
            """
            
            response = await self.openai.chat.completions.create(
                model="gpt-4",
                messages=[{"role": "user", "content": classification_prompt}],
                temperature=0.1
            )
            
            result = json.loads(response.choices[0].message.content)
            
            return {
                "query": user_query,
                "classification": result,
                "classified_at": str(__import__("asyncio").get_event_loop().time())
            }
            
        except Exception as error:
            logger.error(f"Error classifying query: {error}")
            # Fallback to simple keyword-based classification
            return self._fallback_classification(user_query)
    
    def _fallback_classification(self, user_query: str) -> Dict[str, Any]:
        """Fallback classification based on keywords"""
        quantitative_keywords = [
            'revenue', 'profit', 'ebitda', 'margin', 'ratio', 'growth', 'market cap',
            'pe ratio', 'pb ratio', 'roe', 'roce', 'debt', 'equity', 'cash',
            'top', 'highest', 'lowest', 'compare', 'ranking', 'list', 'show',
            'calculate', 'percentage', 'increase', 'decrease', 'trend'
        ]
        
        qualitative_keywords = [
            'explain', 'why', 'how', 'what is', 'analysis', 'outlook', 'prospects',
            'risks', 'opportunities', 'strategy', 'business model', 'competitive',
            'recommendation', 'opinion', 'insights', 'overview', 'summary'
        ]
        
        query_lower = user_query.lower()
        quantitative_score = sum(1 for keyword in quantitative_keywords if keyword in query_lower)
        qualitative_score = sum(1 for keyword in qualitative_keywords if keyword in query_lower)
        
        if quantitative_score > qualitative_score:
            query_type = "quantitative"
            confidence = min(0.8, quantitative_score / 5.0)
        elif qualitative_score > quantitative_score:
            query_type = "qualitative"
            confidence = min(0.8, qualitative_score / 5.0)
        else:
            query_type = "qualitative"  # Default to qualitative for ambiguous queries
            confidence = 0.5
        
        return {
            "query": user_query,
            "classification": {
                "query_type": query_type,
                "confidence": confidence,
                "reasoning": f"Keyword-based classification: {quantitative_score} quantitative, {qualitative_score} qualitative",
                "suggested_approach": "vector search" if query_type == "qualitative" else "SQL query"
            },
            "classified_at": str(__import__("asyncio").get_event_loop().time())
        }
    
    async def execute_quantitative_query(self, user_query: str, postgres_client) -> Dict[str, Any]:
        """Execute quantitative query with automatic retry mechanism"""
        max_attempts = 3
        attempt = 0
        
        while attempt < max_attempts:
            try:
                attempt += 1
                logger.info(f"🔢 Attempting quantitative query (attempt {attempt}/{max_attempts})")
                
                # Generate SQL query using OpenAI
                sql_query = await self._generate_sql_query(user_query, attempt)
                
                if not sql_query:
                    raise Exception("Failed to generate SQL query")
                
                # Execute the query
                results = await postgres_client.query(sql_query)
                
                return {
                    "query_type": "quantitative",
                    "sql_query": sql_query,
                    "attempt": attempt,
                    "success": True,
                    "row_count": len(results),
                    "data": results,
                    "executed_at": str(__import__("asyncio").get_event_loop().time())
                }
                
            except Exception as error:
                logger.warning(f"Quantitative query attempt {attempt} failed: {error}")
                
                if attempt >= max_attempts:
                    return {
                        "query_type": "quantitative",
                        "success": False,
                        "error": str(error),
                        "attempts": attempt,
                        "suggestion": "Consider using vector search for this query",
                        "failed_at": str(__import__("asyncio").get_event_loop().time())
                    }
                
                # Wait before retry
                await __import__("asyncio").sleep(1)
    
    async def _generate_sql_query(self, user_query: str, attempt: int) -> str:
        """Generate SQL query using OpenAI with context about database schema"""
        schema_context = """
        Available tables and key fields (use EXACT column names):
        - companies: company_id, name (NOT company_name), ticker_nse, ticker_bse, ticker_primary, sector, industry, country, currency, outstanding_shares, free_float, dividend_yield, face_value, beta, week_52_high, week_52_low, avg_volume_6m
        - financials_quarterly: company_id, period_end_date, revenue, ebitda, pat, eps, ebitda_margin, roe, de_ratio
        - financials_annual: company_id, period_end_date, revenue, ebitda, pat, eps, ebitda_margin, roe, de_ratio
        - reports: company_id, rating, target_price, current_market_price, expected_return_pct, report_date, analyst_name
        - valuation_metrics: company_id, pe_ratio, pb_ratio, ps_ratio, ev_ebitda, market_cap, enterprise_value
        - business_segments: company_id, segment_name, segment_revenue, segment_ebitda, segment_margin
        - price_performance: company_id, period, absolute_return, relative_return, benchmark_return, period_end_date
        
        DATA AVAILABILITY:
        - market_cap: Available in valuation_metrics table (use vm.market_cap)
        - revenue: Available in financials_quarterly table (use f.revenue)
        - ebitda: Available in financials_quarterly table (use f.ebitda)
        - pat: Available in financials_quarterly table (use f.pat)
        - sector: Available in companies table (use c.sector)
        - outstanding_shares: Available in companies table (use c.outstanding_shares)
        - free_float: Available in companies table (use c.free_float)
        - dividend_yield: Available in companies table (use c.dividend_yield)
        - face_value: Available in companies table (use c.face_value)
        - beta: Available in companies table (use c.beta)
        - week_52_high: Available in companies table (use c.week_52_high)
        - week_52_low: Available in companies table (use c.week_52_low)
        - avg_volume_6m: Available in companies table (use c.avg_volume_6m)
        - price_performance: Available in price_performance table (use pp.absolute_return, pp.relative_return)
        
        IMPORTANT: 
        1. Use 'name' for company name, NOT 'company_name'
        2. For market cap queries, JOIN with valuation_metrics table: vm.market_cap
        3. For revenue queries, JOIN with financials_quarterly table: f.revenue
        4. For 52-week high/low queries, use c.week_52_high, c.week_52_low from companies table
        5. For outstanding shares, free float, dividend yield, beta queries, use c.outstanding_shares, c.free_float, c.dividend_yield, c.beta from companies table
        6. Always use proper table aliases (c for companies, f for financials, vm for valuation_metrics, pp for price_performance)
        7. Use the latest period_end_date for current financial data
        """
        
        retry_context = ""
        if attempt > 1:
            retry_context = f"\n\nThis is attempt {attempt}. The previous query failed. Please try a simpler approach or different table joins."
        
        prompt = f"""
        Generate a PostgreSQL query for this financial question: "{user_query}"
        
        {schema_context}
        
        {retry_context}
        
        IMPORTANT: If the query mentions stock symbols like BATA, SUNPHARMA, ONGC, HINDALCO, TATAPOWER, etc., 
        these are STOCK SYMBOLS, not company names. Use ticker columns for these queries.
        
        Requirements:
        1. Use only SELECT statements
        2. Include proper JOINs between companies and other tables
        3. Use appropriate WHERE clauses for filtering
        4. Include ORDER BY for rankings/comparisons
        5. Limit results to reasonable numbers (use LIMIT)
        6. Handle NULL values appropriately - EXCLUDE records where key metrics are NULL
        7. Use EXACT column names from the schema (companies.name, NOT company_name)
        8. Use proper table aliases (c for companies, f for financials, etc.)
        9. Always use the correct column names: 'name' for company name, 'company_id' for IDs
        10. For EBITDA queries, use WHERE f.ebitda IS NOT NULL
        11. For revenue queries, use WHERE f.revenue IS NOT NULL
        12. For market cap queries, use WHERE vm.market_cap IS NOT NULL
        13. Use DISTINCT to avoid duplicate entries
        14. For "top" or "highest" queries, use the latest period_end_date only
        15. Use GROUP BY when aggregating data to avoid duplicates
        16. For company rankings, use MAX(period_end_date) to get latest data only
        17. Use subqueries to get the latest financial data for each company
        18. For company name matching, use LOWER(c.name) LIKE LOWER('%company_name%') for partial matches
        19. When searching for specific companies, use pattern matching: WHERE LOWER(c.name) LIKE LOWER('%bata%')
        20. For stock symbol queries, use: WHERE LOWER(c.ticker_nse) = LOWER('SYMBOL') OR LOWER(c.ticker_bse) = LOWER('SYMBOL') OR LOWER(c.ticker_primary) = LOWER('SYMBOL')
        21. When user mentions stock symbols like 'BATA', 'SUNPHARMA', 'ONGC', search in ticker columns
        22. For symbol-based queries, use: WHERE c.ticker_nse = 'SYMBOL' OR c.ticker_bse = 'SYMBOL' OR c.ticker_primary = 'SYMBOL'
        
        CRITICAL: Use 'companies.name' for company names, NOT 'company_name'
        CRITICAL: Always filter out NULL values for the metric being queried
        CRITICAL: Use DISTINCT to avoid duplicate entries in results
        CRITICAL: Use LOWER() and LIKE for company name matching, not exact matches
        CRITICAL: For stock symbols, use exact matches with ticker_nse, ticker_bse, or ticker_primary columns
        
        Return only the SQL query, no explanations.
        """
        
        try:
            response = await self.openai.chat.completions.create(
                model="gpt-4",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.1
            )
            
            sql_query = response.choices[0].message.content.strip()
            
            # Basic validation
            if not sql_query.upper().startswith('SELECT'):
                raise Exception("Generated query is not a SELECT statement")
            
            return sql_query
            
        except Exception as error:
            logger.error(f"Error generating SQL query: {error}")
            return None
    
    async def execute_vector_search(self, user_query: str, postgres_client) -> Dict[str, Any]:
        """Execute vector search for qualitative queries"""
        try:
            logger.info(f"🔍 Executing vector search for: {user_query}")
            
            # Create query embedding
            query_embedding = await self._create_query_embedding(user_query)
            if not query_embedding:
                raise Exception("Failed to create query embedding")
            
            # Search using pgvector
            search_query = """
                SELECT 
                    dm.id,
                    dm.filename,
                    dm.extracted_text,
                    dm.extracted_fields,
                    dc.chunk_text,
                    dc.chunk_index,
                    c.name as company_name,
                    c.sector,
                    c.currency,
                    c.country,
                    1 - (dc.vector_embedding <=> $1::vector) as similarity
                FROM document_chunks dc
                JOIN document_metadata dm ON dc.document_id = dm.id
                LEFT JOIN companies c ON dm.company_id = c.company_id
                WHERE dm.processing_status = 'completed'
                AND dc.vector_embedding IS NOT NULL
                AND 1 - (dc.vector_embedding <=> $1::vector) >= 0.4
                ORDER BY dc.vector_embedding <=> $1::vector
                LIMIT 10
            """
            
            # Convert embedding to string format for PostgreSQL
            embedding_str = '[' + ','.join(map(str, query_embedding)) + ']'
            results = await postgres_client.query(search_query, [embedding_str])
            
            return {
                "query_type": "qualitative",
                "search_query": user_query,
                "success": True,
                "results_count": len(results),
                "results": results,
                "searched_at": str(__import__("asyncio").get_event_loop().time())
            }
            
        except Exception as error:
            logger.error(f"Vector search failed: {error}")
            return {
                "query_type": "qualitative",
                "success": False,
                "error": str(error),
                "searched_at": str(__import__("asyncio").get_event_loop().time())
            }
    
    async def _create_query_embedding(self, query: str) -> List[float]:
        """Create embedding for search query"""
        try:
            response = await self.openai.embeddings.create(
                model="text-embedding-3-large",
                input=query
            )
            return response.data[0].embedding
        except Exception as error:
            logger.error(f"Error creating query embedding: {error}")
            return None
    
    async def execute_hybrid_query(self, user_query: str, postgres_client) -> Dict[str, Any]:
        """Execute both quantitative and qualitative approaches and combine results"""
        try:
            logger.info(f"🔄 Executing hybrid query: {user_query}")
            
            # Execute both approaches in parallel
            quantitative_result = await self.execute_quantitative_query(user_query, postgres_client)
            vector_result = await self.execute_vector_search(user_query, postgres_client)
            
            return {
                "query_type": "hybrid",
                "user_query": user_query,
                "quantitative_result": quantitative_result,
                "vector_result": vector_result,
                "success": True,  # Hybrid query always succeeds if both sub-queries execute
                "has_quantitative_data": quantitative_result.get("success", False) and quantitative_result.get("row_count", 0) > 0,
                "has_qualitative_data": vector_result.get("success", False) and vector_result.get("results_count", 0) > 0,
                "executed_at": str(__import__("asyncio").get_event_loop().time())
            }
            
        except Exception as error:
            logger.error(f"Hybrid query failed: {error}")
            return {
                "query_type": "hybrid",
                "success": False,
                "error": str(error),
                "executed_at": str(__import__("asyncio").get_event_loop().time())
            }
    
    async def process_user_query(self, user_query: str, postgres_client) -> Dict[str, Any]:
        """Main query processing function that orchestrates the entire process"""
        try:
            logger.info(f"🎯 Processing user query: {user_query}")
            
            # Step 1: Classify the query
            classification = await self.classify_query(user_query)
            query_type = classification["classification"]["query_type"]
            confidence = classification["classification"]["confidence"]
            
            logger.info(f"📊 Query classified as: {query_type} (confidence: {confidence})")
            
            # Step 2: Execute appropriate approach
            if query_type == "quantitative" and confidence > 0.6:
                result = await self.execute_quantitative_query(user_query, postgres_client)
            elif query_type == "qualitative" and confidence > 0.6:
                result = await self.execute_vector_search(user_query, postgres_client)
            else:
                # Low confidence or ambiguous - try hybrid approach
                result = await self.execute_hybrid_query(user_query, postgres_client)
            
            # Step 3: Check if we have enough information
            has_data = False
            if result.get("success"):
                if result.get("query_type") == "quantitative":
                    has_data = result.get("row_count", 0) > 0
                elif result.get("query_type") == "qualitative":
                    has_data = result.get("results_count", 0) > 0
                elif result.get("query_type") == "hybrid":
                    has_data = result.get("has_quantitative_data", False) or result.get("has_qualitative_data", False)
            
            # Step 4: If no data found, try the other approach
            if not has_data and result.get("query_type") in ["quantitative", "qualitative"]:
                logger.info("🔄 No data found with primary approach, trying alternative")
                if result.get("query_type") == "quantitative":
                    fallback_result = await self.execute_vector_search(user_query, postgres_client)
                else:
                    fallback_result = await self.execute_quantitative_query(user_query, postgres_client)
                
                if fallback_result.get("success"):
                    result["fallback_result"] = fallback_result
                    result["has_fallback_data"] = True
            
            # Step 5: Final assessment
            final_has_data = has_data or result.get("has_fallback_data", False)
            
            return {
                "success": True,
                "data": {
                    "user_query": user_query,
                    "classification": classification,
                    "result": result,
                    "has_sufficient_data": final_has_data,
                    "recommendation": "sufficient_data" if final_has_data else "insufficient_data",
                    "processed_at": str(__import__("asyncio").get_event_loop().time())
                }
            }
            
        except Exception as error:
            logger.error(f"Error processing user query: {error}")
            return {
                "success": False,
                "error": str(error),
                "data": {
                    "user_query": user_query,
                    "has_sufficient_data": False,
                    "recommendation": "error",
                    "processed_at": str(__import__("asyncio").get_event_loop().time())
                }
            }
