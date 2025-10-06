#!/usr/bin/env python3
"""
One-time Document Ingestion Script
Processes all PDF documents in the FRD Latest Report Updates folder
"""

import os
import uuid
import asyncio
import json
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional

import fitz  # PyMuPDF
import numpy as np
import openai
import psycopg2
from psycopg2.extras import RealDictCursor
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Database configuration
DB_CONFIG = {
    'host': os.getenv('DB_HOST', 'localhost'),
    'port': os.getenv('DB_PORT', '5433'),  # Docker pgvector container
    'database': os.getenv('DB_NAME', 'financial_services'),
    'user': os.getenv('DB_USER', 'financial_user'),
    'password': os.getenv('DB_PASSWORD', 'financial_password')
}

# OpenAI client for embeddings
print("Initializing OpenAI client for embeddings...")

# OpenAI client
openai.api_key = os.getenv("OPENAI_API_KEY")

def get_db_connection():
    """Get database connection"""
    return psycopg2.connect(**DB_CONFIG)

def clean_numeric_value(value):
    """Clean numeric values by extracting only numbers"""
    if value is None:
        return None
    
    if isinstance(value, (int, float)):
        return value
    
    if isinstance(value, str):
        # Remove common text patterns and extract numbers
        import re
        
        # Remove currency symbols, percentages, and text
        cleaned = re.sub(r'[^\d.,\-]', '', str(value))
        
        # Handle empty strings
        if not cleaned:
            return None
        
        # Convert to float, handling commas
        try:
            return float(cleaned.replace(',', ''))
        except ValueError:
            return None
    
    return None

def extract_text_from_pdf(file_path: str) -> str:
    """Extract and clean text from PDF using PyMuPDF"""
    try:
        doc = fitz.open(file_path)
        text = ""
        for page in doc:
            text += page.get_text()
        doc.close()
        
        # Clean up the text
        import re
        
        # Remove excessive whitespace and newlines
        text = re.sub(r'\n\s*\n\s*\n+', '\n\n', text)  # Replace multiple newlines with double
        text = re.sub(r'[ \t]+', ' ', text)  # Replace multiple spaces/tabs with single space
        text = re.sub(r'\n\s+', '\n', text)  # Remove spaces at start of lines
        text = re.sub(r'\s+\n', '\n', text)  # Remove spaces before newlines
        
        # Remove common PDF artifacts
        text = re.sub(r'[^\w\s\.\,\:\;\-\(\)\[\]\{\}\"\'\/\@\#\$\%\&\*\+\=\<\>\?\!]', '', text)
        
        return text.strip()
    except Exception as e:
        raise Exception(f"Error extracting text from PDF: {str(e)}")

def vectorize_text(text: str) -> list:
    """Convert text to vector embedding using OpenAI"""
    try:
        # Split text into chunks if too long (OpenAI has 8192 token limit)
        max_length = 6000  # Conservative limit for tokens
        if len(text) > max_length:
            # Split into chunks and get embeddings for each
            chunks = [text[i:i+max_length] for i in range(0, len(text), max_length)]
            embeddings = []
            for chunk in chunks:
                response = openai.embeddings.create(
                    model="text-embedding-3-large",
                    input=chunk
                )
                embeddings.append(response.data[0].embedding)
            # Average the embeddings
            return np.mean(embeddings, axis=0).tolist()
        else:
            response = openai.embeddings.create(
                model="text-embedding-3-large",
                input=text
            )
            return response.data[0].embedding
    except Exception as e:
        raise Exception(f"Error vectorizing text: {str(e)}")

def extract_structured_fields(text: str) -> Dict[str, Any]:
    """Extract structured fields using advanced LLM"""
    try:
        from llm_extractor import FinancialLLMExtractor
        
        extractor = FinancialLLMExtractor()
        extracted_data = extractor.extract_all_data(text)
        
        return extracted_data
    except Exception as e:
        print(f"Error extracting structured fields: {str(e)}")
        return {}

def get_or_create_company(conn, company_name: str, ticker_symbol: str = None, sector: str = None, subsector: str = None, currency: str = None, country: str = None, exchange: str = None) -> str:
    """Get existing company or create new one"""
    cursor = conn.cursor()
    
    # Try to find existing company by name
    cursor.execute("SELECT company_id FROM companies WHERE name ILIKE %s", (f"%{company_name}%",))
    result = cursor.fetchone()
    
    if result:
        return result[0]
    
    # Create new company
    company_id = company_name.upper().replace(" ", "_").replace(".", "").replace("LTD", "").replace("LIMITED", "").strip()
    
    cursor.execute("""
        INSERT INTO companies (company_id, name, ticker_primary, sector, subsector, currency, country, exchange, created_at, updated_at)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (company_id) DO NOTHING
        RETURNING company_id
    """, (company_id, company_name, ticker_symbol, sector, subsector, currency, country, exchange, datetime.now(), datetime.now()))
    
    result = cursor.fetchone()
    if result:
        conn.commit()
        return result[0]
    else:
        # If conflict, get the existing ID
        cursor.execute("SELECT company_id FROM companies WHERE company_id = %s", (company_id,))
        result = cursor.fetchone()
        conn.commit()
        return result[0] if result else company_id

def process_document(file_path: str, filename: str) -> Dict[str, Any]:
    """Process a single document"""
    print(f"Processing: {filename}")
    
    try:
        # Extract and clean text
        print(f"  📄 Extracting and cleaning text from {filename}...")
        text = extract_text_from_pdf(file_path)
        
        if not text.strip():
            return {"status": "error", "message": "No text extracted from PDF"}
        
        # Vectorize text using efficient approach
        print(f"  🧠 Vectorizing text with OpenAI embeddings...")
        from simple_vectorization import SimpleFinancialVectorizer
        vectorizer = SimpleFinancialVectorizer()
        
        # Create simple chunks and embeddings for each chunk
        chunks = vectorizer.create_simple_chunks(text, chunk_size=1000)
        print(f"  📦 Created {len(chunks)} chunks, creating embeddings...")
        
        # Create embeddings for each chunk
        chunk_embeddings = []
        for i, chunk in enumerate(chunks):
            print(f"    📄 Processing chunk {i+1}/{len(chunks)}")
            embedding = vectorizer.create_embedding(chunk)
            if embedding:
                chunk_embeddings.append({
                    'chunk_text': chunk,
                    'embedding': embedding,
                    'chunk_index': i
                })
        
        # Use first chunk embedding as main embedding for backward compatibility
        vector_embedding = chunk_embeddings[0]['embedding'] if chunk_embeddings else []
        
        # Extract structured fields using advanced LLM
        print(f"  🤖 Extracting structured data with advanced LLM...")
        extracted_fields = extract_structured_fields(text)
        
        return {
            "status": "success",
            "filename": filename,
            "file_path": file_path,
            "extracted_text": text,
            "vector_embedding": vector_embedding,
            "chunk_embeddings": chunk_embeddings,
            "extracted_fields": extracted_fields
        }
        
    except Exception as e:
        return {
            "status": "error",
            "filename": filename,
            "message": str(e)
        }

def save_to_database(result: Dict[str, Any]) -> bool:
    """Save processed document to database"""
    if result["status"] != "success":
        return False
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        extracted_fields = result["extracted_fields"]
        
        # Get or create company
        company_name = extracted_fields.get("company_name", "Unknown Company")
        ticker_symbol = extracted_fields.get("ticker_symbol")
        sector = extracted_fields.get("sector")
        subsector = extracted_fields.get("subsector")
        currency = extracted_fields.get("currency")
        country = extracted_fields.get("country")
        exchange = extracted_fields.get("exchange")
        
        company_id = get_or_create_company(conn, company_name, ticker_symbol, sector, subsector, currency, country, exchange)
        
        # Insert document metadata with vector embedding
        cursor.execute("""
            INSERT INTO document_metadata (
                company_id, filename, file_path, document_type, report_date, period,
                source, analyst_name, rating, target_price, current_price, expected_return,
                upload_date, processing_status, extracted_text, extracted_fields,
                vector_embedding, embedding_model
            ) VALUES (
                %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
            ) RETURNING id
        """, (
            company_id,
            result["filename"],
            result["file_path"],
            "research_report",
            extracted_fields.get("report_date"),
            extracted_fields.get("period"),
            extracted_fields.get("source"),
            extracted_fields.get("analyst_name"),
            extracted_fields.get("rating"),
            extracted_fields.get("target_price"),
            extracted_fields.get("current_price"),
            extracted_fields.get("expected_return"),
            datetime.now(),
            "completed",
            result["extracted_text"],
            json.dumps(result["extracted_fields"]),
            result["vector_embedding"],  # Store the main vector embedding
            "text-embedding-3-large"  # Track the model used
        ))
        
        # Get the document ID for chunk storage
        document_id = cursor.fetchone()[0]
        
        # Insert chunk embeddings
        if result.get("chunk_embeddings"):
            print(f"  📦 Storing {len(result['chunk_embeddings'])} chunk embeddings...")
            for chunk_data in result["chunk_embeddings"]:
                cursor.execute("""
                    INSERT INTO document_chunks (
                        document_id, chunk_index, chunk_text, vector_embedding, embedding_model
                    ) VALUES (
                        %s, %s, %s, %s, %s
                    )
                """, (
                    document_id,
                    chunk_data['chunk_index'],
                    chunk_data['chunk_text'],
                    chunk_data['embedding'],
                    "text-embedding-3-large"
                ))
        
        # Insert report if we have rating and target price
        if extracted_fields.get("rating") and extracted_fields.get("target_price"):
            cursor.execute("""
                INSERT INTO reports (
                    company_id, analyst_name, rating, target_price, current_market_price,
                    expected_return_pct, report_date, period, source, summary, investment_horizon
                ) VALUES (
                    %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
                )
            """, (
                company_id,
                extracted_fields.get("analyst_name"),
                extracted_fields.get("rating"),
                clean_numeric_value(extracted_fields.get("target_price")),
                clean_numeric_value(extracted_fields.get("current_price")),
                clean_numeric_value(extracted_fields.get("expected_return")),
                extracted_fields.get("report_date"),
                extracted_fields.get("period"),
                extracted_fields.get("source"),
                extracted_fields.get("summary"),
                "12 Months"
            ))
        
        # Insert current period financial metrics
        if extracted_fields.get("revenue") or extracted_fields.get("ebitda") or extracted_fields.get("pat"):
            cursor.execute("""
                INSERT INTO financials_quarterly (
                    company_id, period_type, period_end_date, revenue, ebitda, ebit, pat, eps,
                    ebitda_margin, ebit_margin, net_profit_margin, roe, roce,
                    de_ratio, interest_coverage_ratio, current_ratio, quick_ratio,
                    receivables_days, inventory_days, payables_days,
                    gross_asset_turnover, total_asset_turnover,
                    cost_of_sales, cost_of_materials, power_fuel_cost,
                    currency, revenue_currency, ebitda_currency, pat_currency
                ) VALUES (
                    %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
                )
            """, (
                company_id,
                "quarterly",
                extracted_fields.get("report_date"),
                clean_numeric_value(extracted_fields.get("revenue")),
                clean_numeric_value(extracted_fields.get("ebitda")),
                clean_numeric_value(extracted_fields.get("ebit")),
                clean_numeric_value(extracted_fields.get("pat")),
                clean_numeric_value(extracted_fields.get("eps")),
                clean_numeric_value(extracted_fields.get("ebitda_margin")),
                clean_numeric_value(extracted_fields.get("ebit_margin")),
                clean_numeric_value(extracted_fields.get("net_profit_margin")),
                clean_numeric_value(extracted_fields.get("roe")),
                clean_numeric_value(extracted_fields.get("roce")),
                clean_numeric_value(extracted_fields.get("de_ratio")),
                clean_numeric_value(extracted_fields.get("interest_coverage_ratio")),
                clean_numeric_value(extracted_fields.get("current_ratio")),
                clean_numeric_value(extracted_fields.get("quick_ratio")),
                clean_numeric_value(extracted_fields.get("receivables_days")),
                clean_numeric_value(extracted_fields.get("inventory_days")),
                clean_numeric_value(extracted_fields.get("payables_days")),
                clean_numeric_value(extracted_fields.get("gross_asset_turnover")),
                clean_numeric_value(extracted_fields.get("total_asset_turnover")),
                clean_numeric_value(extracted_fields.get("cost_of_sales")),
                clean_numeric_value(extracted_fields.get("cost_of_materials")),
                clean_numeric_value(extracted_fields.get("power_fuel_cost")),
                currency,  # currency
                currency,  # revenue_currency
                currency,  # ebitda_currency
                currency   # pat_currency
            ))
        
        # Insert historical financial periods if available
        historical_financials = extracted_fields.get("historical_financials", [])
        if historical_financials:
            print(f"  📊 Storing {len(historical_financials)} historical financial periods...")
            for period_data in historical_financials:
                cursor.execute("""
                    INSERT INTO financials_quarterly (
                        company_id, period_type, period_end_date, revenue, ebitda, ebit, pat, eps,
                        currency, revenue_currency, ebitda_currency, pat_currency
                    ) VALUES (
                        %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
                    )
                """, (
                    company_id,
                    "quarterly",
                    period_data.get("period_end_date"),
                    clean_numeric_value(period_data.get("revenue")),
                    clean_numeric_value(period_data.get("ebitda")),
                    clean_numeric_value(period_data.get("ebit")),
                    clean_numeric_value(period_data.get("pat")),
                    clean_numeric_value(period_data.get("eps")),
                    currency,  # currency
                    currency,  # revenue_currency
                    currency,  # ebitda_currency
                    currency   # pat_currency
                ))
        
        # Insert valuation metrics if available
        if extracted_fields.get("pe_ratio") or extracted_fields.get("pb_ratio") or extracted_fields.get("market_cap"):
            cursor.execute("""
                INSERT INTO valuation_metrics (
                    company_id, period_end_date, period_type, pe_ratio, pb_ratio, ps_ratio, market_cap, enterprise_value
                ) VALUES (
                    %s, %s, %s, %s, %s, %s, %s, %s
                )
            """, (
                company_id,
                extracted_fields.get("report_date"),
                "quarterly",
                clean_numeric_value(extracted_fields.get("pe_ratio")),
                clean_numeric_value(extracted_fields.get("pb_ratio")),
                clean_numeric_value(extracted_fields.get("ps_ratio")),
                clean_numeric_value(extracted_fields.get("market_cap")),
                clean_numeric_value(extracted_fields.get("enterprise_value"))
            ))
        
        # Insert business segments if available
        business_segments = extracted_fields.get("business_segments", [])
        for segment in business_segments:
            cursor.execute("""
                INSERT INTO business_segments (
                    company_id, segment_name, segment_revenue, segment_ebitda, period_end_date, period_type
                ) VALUES (
                    %s, %s, %s, %s, %s, %s
                )
            """, (
                company_id,
                segment.get("segment_name"),
                clean_numeric_value(segment.get("segment_revenue")),
                clean_numeric_value(segment.get("segment_ebitda")),
                extracted_fields.get("report_date"),
                "quarterly"
            ))
        
        # Insert shareholding if available
        shareholding = extracted_fields.get("shareholding", [])
        for shareholder in shareholding:
            cursor.execute("""
                INSERT INTO shareholding (
                    company_id, shareholder_type, percentage, period_end_date
                ) VALUES (
                    %s, %s, %s, %s
                )
            """, (
                company_id,
                shareholder.get("shareholder_type"),
                clean_numeric_value(shareholder.get("percentage")),
                extracted_fields.get("report_date")
            ))
        
        # Insert valuation SOTP if available
        valuation_sotp = extracted_fields.get("valuation_sotp", [])
        for sotp in valuation_sotp:
            cursor.execute("""
                INSERT INTO valuation_sotp (
                    company_id, segment, valuation, valuation_date
                ) VALUES (
                    %s, %s, %s, %s
                )
            """, (
                company_id,
                sotp.get("segment"),
                clean_numeric_value(sotp.get("valuation")),
                extracted_fields.get("report_date")
            ))
        
        conn.commit()
        print(f"  ✅ Saved to database successfully")
        return True
        
    except Exception as e:
        print(f"  ❌ Database error: {str(e)}")
        conn.rollback()
        return False
    finally:
        cursor.close()
        conn.close()

def main():
    """Main ingestion function"""
    print("🚀 Starting Financial Documents Ingestion")
    print("=" * 50)
    
    # Check if database is accessible
    try:
        conn = get_db_connection()
        conn.close()
        print("✅ Database connection successful")
    except Exception as e:
        print(f"❌ Database connection failed: {str(e)}")
        return
    
    # Get PDF files from FRD Latest Report Updates folder
    pdf_folder = Path(__file__).parent.parent / "FRD Latest Report Updates"
    if not pdf_folder.exists():
        print(f"❌ Folder not found: {pdf_folder}")
        return
    
    pdf_files = list(pdf_folder.glob("*.pdf"))
    if not pdf_files:
        print(f"❌ No PDF files found in {pdf_folder}")
        return
    
    print(f"📁 Found {len(pdf_files)} PDF files to process")
    print()
    
    # Process each document
    successful = 0
    failed = 0
    
    for i, pdf_file in enumerate(pdf_files, 1):
        print(f"[{i}/{len(pdf_files)}] Processing: {pdf_file.name}")
        
        # Process document
        result = process_document(str(pdf_file), pdf_file.name)
        
        if result["status"] == "success":
            # Save to database
            if save_to_database(result):
                successful += 1
                print(f"  ✅ Successfully processed and saved")
            else:
                failed += 1
                print(f"  ❌ Failed to save to database")
        else:
            failed += 1
            print(f"  ❌ Processing failed: {result.get('message', 'Unknown error')}")
        
        print()
    
    # Summary
    print("=" * 50)
    print(f"📊 Ingestion Summary:")
    print(f"  ✅ Successful: {successful}")
    print(f"  ❌ Failed: {failed}")
    print(f"  📄 Total: {len(pdf_files)}")
    print()
    
    if successful > 0:
        print("🎉 Ingestion completed! Check your database for the processed documents.")
    else:
        print("⚠️  No documents were successfully processed.")

if __name__ == "__main__":
    main()
