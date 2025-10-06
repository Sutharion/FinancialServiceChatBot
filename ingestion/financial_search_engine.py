#!/usr/bin/env python3
"""
Financial Document Search Engine
Industry-standard semantic search for financial documents
"""

import os
import json
import numpy as np
from typing import List, Dict, Any, Tuple
from pathlib import Path
from dotenv import load_dotenv
import openai
import psycopg2
from psycopg2.extras import RealDictCursor

load_dotenv()

class FinancialSearchEngine:
    """Industry-standard search engine for financial documents"""
    
    def __init__(self):
        self.client = openai.OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        self.embedding_model = "text-embedding-3-large"
        
        # Database connection
        self.db_config = {
            'host': os.getenv('DB_HOST', 'localhost'),
            'port': os.getenv('DB_PORT', '5432'),
            'database': os.getenv('DB_NAME', 'financial_services'),
            'user': os.getenv('DB_USER', 'financial_user'),
            'password': os.getenv('DB_PASSWORD', 'financial_password')
        }
    
    def create_query_embedding(self, query: str) -> List[float]:
        """Create embedding for search query"""
        try:
            response = self.client.embeddings.create(
                model=self.embedding_model,
                input=query
            )
            return response.data[0].embedding
        except Exception as e:
            print(f"Error creating query embedding: {str(e)}")
            return []
    
    def cosine_similarity(self, vec1: List[float], vec2: List[float]) -> float:
        """Calculate cosine similarity between two vectors"""
        try:
            vec1 = np.array(vec1)
            vec2 = np.array(vec2)
            
            dot_product = np.dot(vec1, vec2)
            norm1 = np.linalg.norm(vec1)
            norm2 = np.linalg.norm(vec2)
            
            if norm1 == 0 or norm2 == 0:
                return 0.0
            
            return dot_product / (norm1 * norm2)
        except Exception as e:
            print(f"Error calculating similarity: {str(e)}")
            return 0.0
    
    def search_documents(self, query: str, limit: int = 10, threshold: float = 0.7) -> List[Dict[str, Any]]:
        """Search for relevant documents using semantic similarity"""
        print(f"🔍 Searching for: '{query}'")
        
        # Create query embedding
        query_embedding = self.create_query_embedding(query)
        if not query_embedding:
            return []
        
        # Get all document chunks from database
        chunks = self._get_document_chunks()
        if not chunks:
            print("❌ No document chunks found in database")
            return []
        
        # Calculate similarities
        results = []
        for chunk in chunks:
            if 'embedding' in chunk and chunk['embedding']:
                similarity = self.cosine_similarity(query_embedding, chunk['embedding'])
                
                if similarity >= threshold:
                    results.append({
                        'document_id': chunk.get('document_id'),
                        'filename': chunk.get('filename'),
                        'company_name': chunk.get('company_name'),
                        'text': chunk.get('text'),
                        'similarity': similarity,
                        'metadata': chunk.get('metadata', {})
                    })
        
        # Sort by similarity (highest first)
        results.sort(key=lambda x: x['similarity'], reverse=True)
        
        return results[:limit]
    
    def _get_document_chunks(self) -> List[Dict[str, Any]]:
        """Get document chunks from database"""
        try:
            conn = psycopg2.connect(**self.db_config)
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            
            # Get documents with extracted text
            cursor.execute("""
                SELECT 
                    dm.id,
                    dm.filename,
                    dm.extracted_text,
                    dm.extracted_fields,
                    c.name as company_name,
                    c.currency,
                    c.sector
                FROM document_metadata dm
                LEFT JOIN companies c ON dm.company_id = c.company_id
                WHERE dm.processing_status = 'completed'
                AND dm.extracted_text IS NOT NULL
            """)
            
            documents = cursor.fetchall()
            chunks = []
            
            for doc in documents:
                # Parse extracted fields
                try:
                    metadata = json.loads(doc['extracted_fields']) if doc['extracted_fields'] else {}
                except:
                    metadata = {}
                
                # Create simple chunks from document text
                text = doc['extracted_text'] or ''
                if text:
                    # Simple chunking
                    chunk_size = 1000
                    words = text.split()
                    
                    for i in range(0, len(words), chunk_size):
                        chunk_words = words[i:i+chunk_size]
                        chunk_text = ' '.join(chunk_words)
                        
                        if len(chunk_text.strip()) > 100:  # Only meaningful chunks
                            # Create embedding for this chunk
                            embedding = self._create_chunk_embedding(chunk_text)
                            
                            chunks.append({
                                'document_id': doc['id'],
                                'filename': doc['filename'],
                                'text': chunk_text,
                                'embedding': embedding,
                                'company_name': doc['company_name'],
                                'currency': doc['currency'],
                                'sector': doc['sector'],
                                'metadata': metadata
                            })
            
            cursor.close()
            conn.close()
            
            return chunks
            
        except Exception as e:
            print(f"Error getting document chunks: {str(e)}")
            return []
    
    def _create_chunk_embedding(self, text: str) -> List[float]:
        """Create embedding for a text chunk"""
        try:
            response = self.client.embeddings.create(
                model=self.embedding_model,
                input=text
            )
            return response.data[0].embedding
        except Exception as e:
            print(f"Error creating chunk embedding: {str(e)}")
            return []
    
    def search_by_company(self, company_name: str, query: str = "", limit: int = 5) -> List[Dict[str, Any]]:
        """Search documents for a specific company"""
        print(f"🏢 Searching {company_name} documents...")
        
        try:
            conn = psycopg2.connect(**self.db_config)
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            
            # Get company documents
            cursor.execute("""
                SELECT 
                    dm.id,
                    dm.filename,
                    dm.extracted_text,
                    dm.extracted_fields,
                    c.name as company_name,
                    c.currency,
                    c.sector
                FROM document_metadata dm
                JOIN companies c ON dm.company_id = c.company_id
                WHERE c.name ILIKE %s
                AND dm.processing_status = 'completed'
            """, (f"%{company_name}%",))
            
            documents = cursor.fetchall()
            
            if not documents:
                print(f"❌ No documents found for company: {company_name}")
                return []
            
            results = []
            for doc in documents:
                try:
                    metadata = json.loads(doc['extracted_fields']) if doc['extracted_fields'] else {}
                except:
                    metadata = {}
                
                # If query provided, check if it matches document content
                if query:
                    text = doc['extracted_text'] or ''
                    if query.lower() not in text.lower():
                        continue
                
                results.append({
                    'document_id': doc['id'],
                    'filename': doc['filename'],
                    'company_name': doc['company_name'],
                    'currency': doc['currency'],
                    'sector': doc['sector'],
                    'metadata': metadata,
                    'text_preview': (doc['extracted_text'] or '')[:500] + '...' if doc['extracted_text'] else ''
                })
            
            cursor.close()
            conn.close()
            
            return results[:limit]
            
        except Exception as e:
            print(f"Error searching company documents: {str(e)}")
            return []
    
    def get_company_summary(self, company_name: str) -> Dict[str, Any]:
        """Get comprehensive summary for a company"""
        print(f"📊 Getting summary for: {company_name}")
        
        try:
            conn = psycopg2.connect(**self.db_config)
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            
            # Get company info
            cursor.execute("""
                SELECT * FROM companies 
                WHERE name ILIKE %s
            """, (f"%{company_name}%",))
            
            company = cursor.fetchone()
            if not company:
                return {'error': f'Company not found: {company_name}'}
            
            # Get latest financials
            cursor.execute("""
                SELECT * FROM financials_quarterly 
                WHERE company_id = %s
                ORDER BY period_end_date DESC
                LIMIT 1
            """, (company['company_id'],))
            
            financials = cursor.fetchone()
            
            # Get latest reports
            cursor.execute("""
                SELECT * FROM reports 
                WHERE company_id = %s
                ORDER BY report_date DESC
                LIMIT 1
            """, (company['company_id'],))
            
            report = cursor.fetchone()
            
            cursor.close()
            conn.close()
            
            return {
                'company': dict(company),
                'latest_financials': dict(financials) if financials else None,
                'latest_report': dict(report) if report else None
            }
            
        except Exception as e:
            return {'error': f'Error getting company summary: {str(e)}'}

def test_search_engine():
    """Test the search engine functionality"""
    search_engine = FinancialSearchEngine()
    
    # Test queries
    test_queries = [
        "revenue growth",
        "EBITDA margin", 
        "target price",
        "buy rating",
        "debt to equity ratio"
    ]
    
    print("🔍 Testing Financial Search Engine")
    print("=" * 50)
    
    for query in test_queries:
        print(f"\n📝 Query: '{query}'")
        results = search_engine.search_documents(query, limit=3)
        
        if results:
            print(f"✅ Found {len(results)} relevant documents:")
            for i, result in enumerate(results, 1):
                print(f"  {i}. {result['filename']} (similarity: {result['similarity']:.3f})")
                print(f"     Company: {result.get('company_name', 'N/A')}")
        else:
            print("❌ No relevant documents found")
    
    # Test company search
    print(f"\n🏢 Testing Company Search")
    print("=" * 50)
    
    company_results = search_engine.search_by_company("Zydus", limit=2)
    if company_results:
        print(f"✅ Found {len(company_results)} documents for Zydus:")
        for result in company_results:
            print(f"  - {result['filename']} ({result['currency']})")
    else:
        print("❌ No documents found for Zydus")

if __name__ == "__main__":
    test_search_engine()
