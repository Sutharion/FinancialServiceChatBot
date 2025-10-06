#!/usr/bin/env python3
"""
Missing Data Ingestion Script
Extracts missing financial data points from existing corpus
"""

import asyncio
import json
import os
import sys
import logging
from pathlib import Path
from typing import Dict, List, Any, Optional
from openai import AsyncOpenAI

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from server.database.postgres_client import PostgresClient

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class MissingDataIngestion:
    def __init__(self):
        self.openai = AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        self.postgres_client = PostgresClient()
        
    async def connect(self):
        """Connect to database"""
        await self.postgres_client.connect()
        logger.info("✅ Database connected")
    
    async def close(self):
        """Close database connection"""
        await self.postgres_client.close()
        logger.info("✅ Database connection closed")
    
    async def extract_missing_data_from_text(self, text: str, company_id: str) -> Dict[str, Any]:
        """Extract missing data points from financial text"""
        
        prompt = f"""
        Extract the following missing financial data points from this text:
        
        {text[:3000]}
        
        Extract ONLY these specific data points:
        
        1. MARKET DATA:
           - Outstanding Shares (in crores)
           - Free Float percentage
           - Dividend Yield percentage
           - Face Value
           - Beta
           - 52-week high price
           - 52-week low price
           - 6-month average volume (in lacs)
        
        2. SHAREHOLDING DATA (if available):
           - Promoters percentage
           - FIIs percentage
           - MFs/Institutional percentage
           - Public percentage
           - Others percentage
           - Promoters' pledge percentage
        
        3. PRICE PERFORMANCE (if available):
           - 3-month absolute return
           - 6-month absolute return
           - 1-year absolute return
           - 3-month relative return vs Sensex
           - 6-month relative return vs Sensex
           - 1-year relative return vs Sensex
        
        Return JSON with only the data points that are found:
        {{
            "market_data": {{
                "outstanding_shares": number or null,
                "free_float": number or null,
                "dividend_yield": number or null,
                "face_value": number or null,
                "beta": number or null,
                "week_52_high": number or null,
                "week_52_low": number or null,
                "avg_volume_6m": number or null
            }},
            "shareholding": {{
                "promoters": number or null,
                "fiis": number or null,
                "mfs_institutional": number or null,
                "public": number or null,
                "others": number or null,
                "promoters_pledge": number or null
            }},
            "price_performance": {{
                "return_3m": number or null,
                "return_6m": number or null,
                "return_1y": number or null,
                "relative_return_3m": number or null,
                "relative_return_6m": number or null,
                "relative_return_1y": number or null
            }}
        }}
        
        Only include data points that are explicitly mentioned in the text.
        Use null for missing data points.
        """
        
        try:
            response = await self.openai.chat.completions.create(
                model="gpt-4o",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.1,
                max_tokens=1000
            )
            
            result = json.loads(response.choices[0].message.content)
            return result
            
        except Exception as e:
            logger.error(f"Error extracting missing data: {e}")
            return {}
    
    async def update_company_market_data(self, company_id: str, market_data: Dict[str, Any]):
        """Update companies table with market data"""
        
        if not market_data:
            return
        
        try:
            # Build update query dynamically based on available data
            update_fields = []
            values = []
            
            for field, value in market_data.items():
                if value is not None:
                    update_fields.append(f"{field} = %s")
                    values.append(value)
            
            if update_fields:
                query = f"""
                    UPDATE companies 
                    SET {', '.join(update_fields)}
                    WHERE company_id = %s
                """
                values.append(company_id)
                
                await self.postgres_client.query(query, values)
                logger.info(f"✅ Updated {company_id} with market data: {list(market_data.keys())}")
                
        except Exception as e:
            logger.error(f"Error updating market data for {company_id}: {e}")
    
    async def insert_price_performance_data(self, company_id: str, price_data: Dict[str, Any]):
        """Insert price performance data"""
        
        if not price_data or all(v is None for v in price_data.values()):
            return
        
        try:
            # Check if data already exists
            existing = await self.postgres_client.query("""
                SELECT id FROM price_performance 
                WHERE company_id = %s
            """, (company_id,))
            
            if existing:
                logger.info(f"Price performance data already exists for {company_id}")
                return
            
            # Insert new data
            await self.postgres_client.query("""
                INSERT INTO price_performance 
                (company_id, period_end_date, week_52_high, week_52_low, 
                 avg_volume_6m, return_3m, return_6m, return_1y,
                 relative_return_3m, relative_return_6m, relative_return_1y)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                company_id,
                "2024-03-31",  # Default period
                price_data.get("week_52_high"),
                price_data.get("week_52_low"),
                price_data.get("avg_volume_6m"),
                price_data.get("return_3m"),
                price_data.get("return_6m"),
                price_data.get("return_1y"),
                price_data.get("relative_return_3m"),
                price_data.get("relative_return_6m"),
                price_data.get("relative_return_1y")
            ))
            
            logger.info(f"✅ Inserted price performance data for {company_id}")
            
        except Exception as e:
            logger.error(f"Error inserting price performance for {company_id}: {e}")
    
    async def insert_shareholding_data(self, company_id: str, shareholding_data: Dict[str, Any]):
        """Insert shareholding data"""
        
        if not shareholding_data or all(v is None for v in shareholding_data.values()):
            return
        
        try:
            # Check if data already exists
            existing = await self.postgres_client.query("""
                SELECT id FROM shareholding 
                WHERE company_id = %s
            """, (company_id,))
            
            if existing:
                logger.info(f"Shareholding data already exists for {company_id}")
                return
            
            # Insert new data
            await self.postgres_client.query("""
                INSERT INTO shareholding 
                (company_id, period_end_date, period_type, promoters, fiis,
                 mfs_institutional, public, others, promoters_pledge)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                company_id,
                "2024-03-31",  # Default period
                "quarterly",
                shareholding_data.get("promoters"),
                shareholding_data.get("fiis"),
                shareholding_data.get("mfs_institutional"),
                shareholding_data.get("public"),
                shareholding_data.get("others"),
                shareholding_data.get("promoters_pledge")
            ))
            
            logger.info(f"✅ Inserted shareholding data for {company_id}")
            
        except Exception as e:
            logger.error(f"Error inserting shareholding for {company_id}: {e}")
    
    async def process_document(self, document_id: int, company_id: str, text: str):
        """Process a single document for missing data"""
        
        logger.info(f"🔍 Processing document {document_id} for company {company_id}")
        
        try:
            # Extract missing data
            missing_data = await self.extract_missing_data_from_text(text, company_id)
            
            if not missing_data:
                logger.warning(f"No missing data found for {company_id}")
                return
            
            # Update market data in companies table
            market_data = missing_data.get("market_data", {})
            if market_data:
                await self.update_company_market_data(company_id, market_data)
            
            # Insert price performance data
            price_data = missing_data.get("price_performance", {})
            if price_data:
                await self.insert_price_performance_data(company_id, price_data)
            
            # Insert shareholding data
            shareholding_data = missing_data.get("shareholding", {})
            if shareholding_data:
                await self.insert_shareholding_data(company_id, shareholding_data)
            
            logger.info(f"✅ Completed processing {company_id}")
            
        except Exception as e:
            logger.error(f"Error processing document {document_id}: {e}")
    
    async def process_all_documents(self):
        """Process all documents in the corpus for missing data"""
        
        logger.info("🚀 Starting missing data ingestion from corpus")
        
        try:
            # Get all processed documents
            documents = await self.postgres_client.query("""
                SELECT dm.id, dm.company_id, dm.extracted_text
                FROM document_metadata dm
                WHERE dm.processing_status = 'completed'
                AND dm.extracted_text IS NOT NULL
                ORDER BY dm.id
            """)
            
            logger.info(f"📄 Found {len(documents)} documents to process")
            
            for doc in documents:
                document_id = doc["id"]
                company_id = doc["company_id"]
                text = doc["extracted_text"]
                
                await self.process_document(document_id, company_id, text)
                
                # Small delay to avoid rate limiting
                await asyncio.sleep(0.5)
            
            logger.info("✅ Missing data ingestion completed")
            
        except Exception as e:
            logger.error(f"Error in missing data ingestion: {e}")
    
    async def verify_ingestion(self):
        """Verify the ingestion results"""
        
        logger.info("🔍 Verifying ingestion results")
        
        try:
            # Check market data
            market_data_count = await self.postgres_client.query("""
                SELECT COUNT(*) as count
                FROM companies 
                WHERE outstanding_shares IS NOT NULL 
                OR free_float IS NOT NULL 
                OR dividend_yield IS NOT NULL 
                OR beta IS NOT NULL
            """)
            
            # Check price performance data
            price_data_count = await self.postgres_client.query("""
                SELECT COUNT(*) as count
                FROM price_performance
            """)
            
            # Check shareholding data
            shareholding_data_count = await self.postgres_client.query("""
                SELECT COUNT(*) as count
                FROM shareholding
            """)
            
            logger.info(f"📊 Ingestion Results:")
            logger.info(f"  Companies with market data: {market_data_count[0]['count']}")
            logger.info(f"  Price performance records: {price_data_count[0]['count']}")
            logger.info(f"  Shareholding records: {shareholding_data_count[0]['count']}")
            
        except Exception as e:
            logger.error(f"Error verifying ingestion: {e}")

async def main():
    """Main function"""
    
    logger.info("🚀 MISSING DATA INGESTION SCRIPT")
    logger.info("=" * 50)
    
    ingestion = MissingDataIngestion()
    
    try:
        await ingestion.connect()
        await ingestion.process_all_documents()
        await ingestion.verify_ingestion()
        
    except Exception as e:
        logger.error(f"Error in main: {e}")
    
    finally:
        await ingestion.close()

if __name__ == "__main__":
    asyncio.run(main())
