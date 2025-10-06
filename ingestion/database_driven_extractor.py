#!/usr/bin/env python3
"""
Database-Driven Missing Data Extractor
Fully database-driven approach without hardcoded mappings
"""

import asyncio
import json
import os
import sys
import logging
from pathlib import Path
from typing import Dict, List, Any, Optional
from openai import AsyncOpenAI
import fitz  # PyMuPDF

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from server.database.postgres_client import PostgresClient

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DatabaseDrivenExtractor:
    def __init__(self):
        self.openai = AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        self.postgres_client = PostgresClient()
        self.pdf_directory = Path("FRD Latest Report Updates")
        
    async def connect(self):
        """Connect to database"""
        await self.postgres_client.connect()
        logger.info("✅ Database connected")
    
    async def close(self):
        """Close database connection"""
        await self.postgres_client.close()
        logger.info("✅ Database connection closed")
    
    def extract_text_from_pdf(self, pdf_path: Path) -> str:
        """Extract text from PDF using PyMuPDF for better accuracy"""
        try:
            doc = fitz.open(pdf_path)
            text = ""
            
            for page_num in range(doc.page_count):
                page = doc.load_page(page_num)
                text += page.get_text()
            
            doc.close()
            return text
            
        except Exception as e:
            logger.error(f"Error extracting text from {pdf_path}: {e}")
            return ""
    
    async def get_all_companies_from_database(self) -> List[Dict[str, Any]]:
        """Get all companies from database for matching"""
        try:
            companies = await self.postgres_client.query("""
                SELECT company_id, name, ticker_nse, ticker_bse, ticker_primary
                FROM companies 
                ORDER BY company_id
            """)
            return companies
        except Exception as e:
            logger.error(f"Error fetching companies: {e}")
            return []
    
    async def find_company_by_filename(self, pdf_filename: str) -> Optional[str]:
        """Find company using database-driven fuzzy matching"""
        try:
            # Get all companies from database
            companies = await self.get_all_companies_from_database()
            
            if not companies:
                return None
            
            # Clean filename
            clean_filename = pdf_filename.replace("SP2024", "").replace("_", " ").replace("-", " ").strip()
            filename_lower = clean_filename.lower()
            
            # Create search terms from filename
            search_terms = []
            
            # Add full filename
            search_terms.append(clean_filename)
            
            # Add individual words
            words = clean_filename.split()
            search_terms.extend(words)
            
            # Add word combinations
            if len(words) > 1:
                search_terms.append(" ".join(words[:2]))
                search_terms.append(" ".join(words[-2:]))
                if len(words) > 2:
                    search_terms.append(f"{words[0]} {words[-1]}")
            
            # Try to match against all companies
            best_match = None
            best_score = 0
            
            for company in companies:
                company_name = company["name"].lower()
                ticker_nse = (company["ticker_nse"] or "").lower()
                ticker_bse = (company["ticker_bse"] or "").lower()
                ticker_primary = (company["ticker_primary"] or "").lower()
                
                # Calculate match score
                score = 0
                
                for term in search_terms:
                    term_lower = term.lower()
                    
                    # Exact ticker match (highest priority)
                    if term_lower == ticker_nse or term_lower == ticker_bse or term_lower == ticker_primary:
                        score += 100
                    
                    # Partial ticker match
                    elif ticker_nse and term_lower in ticker_nse:
                        score += 80
                    elif ticker_bse and term_lower in ticker_bse:
                        score += 80
                    elif ticker_primary and term_lower in ticker_primary:
                        score += 80
                    
                    # Company name match
                    elif term_lower in company_name:
                        score += 50
                    
                    # Partial company name match
                    elif any(word in company_name for word in term_lower.split()):
                        score += 30
                
                if score > best_score:
                    best_score = score
                    best_match = company["company_id"]
            
            # Only return if we have a reasonable match
            if best_score >= 30:
                return best_match
            
            return None
            
        except Exception as e:
            logger.error(f"Error finding company for {pdf_filename}: {e}")
            return None
    
    async def extract_missing_data_from_pdf_text(self, text: str, company_name: str, pdf_filename: str) -> Dict[str, Any]:
        """Extract missing data points from PDF text"""
        
        prompt = f"""
        Extract the following specific financial data points from this financial document for {company_name} (from file: {pdf_filename}):
        
        {text[:5000]}
        
        Look for and extract ONLY these specific data points if they are mentioned:
        
        1. MARKET DATA:
           - Outstanding Shares (in crores)
           - Free Float percentage
           - Dividend Yield percentage
           - Face Value
           - Beta
        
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
        
        IMPORTANT: 
        - Only extract data that is explicitly mentioned in the text
        - Use null for missing data points
        - Look for specific numbers, percentages, and ratios
        - Be precise with the values you find
        - Focus on the most recent data available
        
        Return JSON with only the data points that are found:
        {{
            "market_data": {{
                "outstanding_shares": number or null,
                "free_float": number or null,
                "dividend_yield": number or null,
                "face_value": number or null,
                "beta": number or null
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
        """
        
        try:
            response = await self.openai.chat.completions.create(
                model="gpt-4o",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.1,
                max_tokens=2000
            )
            
            response_content = response.choices[0].message.content.strip()
            
            # Clean up the response - remove markdown code blocks if present
            if response_content.startswith("```json"):
                response_content = response_content[7:]
            if response_content.startswith("```"):
                response_content = response_content[3:]
            if response_content.endswith("```"):
                response_content = response_content[:-3]
            response_content = response_content.strip()
            
            result = json.loads(response_content)
            return result
            
        except Exception as e:
            logger.error(f"Error extracting missing data from {pdf_filename}: {e}")
            return {}
    
    async def update_company_with_extracted_data(self, company_id: str, market_data: Dict[str, Any]):
        """Update companies table with extracted market data"""
        
        if not market_data or all(v is None for v in market_data.values()):
            return False
        
        try:
            # Update each field individually to avoid SQL syntax issues
            for field, value in market_data.items():
                if value is not None:
                    await self.postgres_client.query(f"""
                        UPDATE companies 
                        SET {field} = {value}
                        WHERE company_id = '{company_id}'
                    """)
            
            logger.info(f"✅ Updated {company_id} with extracted market data: {list(market_data.keys())}")
            return True
                
        except Exception as e:
            logger.error(f"Error updating market data for {company_id}: {e}")
        
        return False
    
    async def process_pdf_file(self, pdf_path: Path):
        """Process a single PDF file for missing data"""
        
        logger.info(f"🔍 Processing PDF: {pdf_path.name}")
        
        try:
            # Extract text from PDF
            text = self.extract_text_from_pdf(pdf_path)
            
            if not text:
                logger.warning(f"No text extracted from {pdf_path.name}")
                return False
            
            # Find company using database-driven approach
            company_id = await self.find_company_by_filename(pdf_path.name)
            
            if not company_id:
                logger.warning(f"Could not find company_id for {pdf_path.name}")
                return False
            
            # Get company name for LLM
            company_name = pdf_path.stem.replace("SP2024", "").replace("_", " ").replace("-", " ").strip()
            
            # Extract missing data
            missing_data = await self.extract_missing_data_from_pdf_text(text, company_name, pdf_path.name)
            
            if not missing_data:
                logger.warning(f"No missing data found in {pdf_path.name}")
                return False
            
            updated = False
            
            # Update market data in companies table
            market_data = missing_data.get("market_data", {})
            if market_data:
                if await self.update_company_with_extracted_data(company_id, market_data):
                    updated = True
            
            if updated:
                logger.info(f"✅ Successfully extracted data from {pdf_path.name}")
            else:
                logger.info(f"⚠️ No extractable data found in {pdf_path.name}")
            
            return updated
            
        except Exception as e:
            logger.error(f"Error processing PDF {pdf_path.name}: {e}")
            return False
    
    async def process_all_pdfs(self):
        """Process all PDFs in the FRD Latest Report Updates directory"""
        
        logger.info("🚀 Starting database-driven missing data extraction from PDFs")
        
        if not self.pdf_directory.exists():
            logger.error(f"PDF directory not found: {self.pdf_directory}")
            return
        
        pdf_files = list(self.pdf_directory.glob("*.pdf"))
        logger.info(f"📄 Found {len(pdf_files)} PDF files to process")
        
        updated_count = 0
        
        for pdf_path in pdf_files:
            if await self.process_pdf_file(pdf_path):
                updated_count += 1
            
            # Small delay to avoid rate limiting
            await asyncio.sleep(2)
        
        logger.info(f"✅ PDF processing completed - {updated_count} files updated with missing data")
    
    async def verify_extraction_results(self):
        """Verify the extraction results"""
        
        logger.info("🔍 Verifying extraction results")
        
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
            
            # Show some examples
            examples = await self.postgres_client.query("""
                SELECT name, outstanding_shares, free_float, dividend_yield, beta
                FROM companies 
                WHERE outstanding_shares IS NOT NULL
                LIMIT 5
            """)
            
            logger.info(f"📊 Extraction Results:")
            logger.info(f"  Companies with extracted market data: {market_data_count[0]['count']}")
            
            if examples:
                logger.info(f"  Examples of extracted data:")
                for example in examples:
                    logger.info(f"    {example['name']}: Shares={example['outstanding_shares']}, Float={example['free_float']}%, Yield={example['dividend_yield']}%, Beta={example['beta']}")
            
        except Exception as e:
            logger.error(f"Error verifying extraction results: {e}")

async def main():
    """Main function"""
    
    logger.info("🚀 DATABASE-DRIVEN MISSING DATA EXTRACTION")
    logger.info("=" * 60)
    
    extractor = DatabaseDrivenExtractor()
    
    try:
        await extractor.connect()
        await extractor.process_all_pdfs()
        await extractor.verify_extraction_results()
        
    except Exception as e:
        logger.error(f"Error in main: {e}")
    
    finally:
        await extractor.close()

if __name__ == "__main__":
    asyncio.run(main())
