#!/usr/bin/env python3
"""
Industry-Standard Vectorization Pipeline for Financial Documents
Implements best practices for semantic search and document retrieval
"""

import os
import re
import json
import numpy as np
from typing import List, Dict, Any, Tuple
from pathlib import Path
from dotenv import load_dotenv
import openai
import fitz  # PyMuPDF

load_dotenv()

class FinancialDocumentVectorizer:
    """Industry-standard vectorization for financial documents"""
    
    def __init__(self):
        self.client = openai.OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        self.embedding_model = "text-embedding-3-large"
        self.max_chunk_size = 800   # Smaller chunks for memory efficiency
        self.chunk_overlap = 100    # Reduced overlap
    
    def preprocess_text(self, text: str) -> str:
        """Advanced text preprocessing for financial documents"""
        # Remove excessive whitespace
        text = re.sub(r'\n\s*\n\s*\n+', '\n\n', text)
        text = re.sub(r'[ \t]+', ' ', text)
        text = re.sub(r'\n\s+', '\n', text)
        text = re.sub(r'\s+\n', '\n', text)
        
        # Clean financial document artifacts
        text = re.sub(r'[^\w\s\.\,\:\;\-\(\)\[\]\{\}\"\'\/\@\#\$\%\&\*\+\=\<\>\?\!]', '', text)
        
        # Normalize financial terms
        text = re.sub(r'\bRs\.?\s*([0-9,]+)\s*(?:cr|crore|lakh|million|billion)\b', 
                      lambda m: f"₹{m.group(1)} Cr", text, flags=re.IGNORECASE)
        
        # Normalize percentages
        text = re.sub(r'\b([0-9,]+\.?[0-9]*)\s*%\b', r'\1%', text)
        
        return text.strip()
    
    def create_semantic_chunks(self, text: str, metadata: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Create semantic chunks optimized for financial document retrieval"""
        chunks = []
        
        # Split by sections (common in financial reports)
        sections = self._split_by_sections(text)
        
        for section_name, section_text in sections.items():
            if len(section_text) <= self.max_chunk_size:
                # Single chunk for small sections
                chunks.append({
                    'text': section_text,
                    'section': section_name,
                    'metadata': metadata,
                    'chunk_type': 'section'
                })
            else:
                # Split large sections into overlapping chunks
                section_chunks = self._create_overlapping_chunks(section_text, section_name)
                for chunk in section_chunks:
                    chunk['metadata'] = metadata
                    chunk['chunk_type'] = 'subsection'
                chunks.extend(section_chunks)
        
        return chunks
    
    def _split_by_sections(self, text: str) -> Dict[str, str]:
        """Split text into logical sections for financial documents"""
        sections = {}
        
        # Common financial report sections
        section_patterns = [
            (r'(?:EXECUTIVE SUMMARY|SUMMARY|OVERVIEW)', 'executive_summary'),
            (r'(?:FINANCIAL HIGHLIGHTS|KEY METRICS|FINANCIAL PERFORMANCE)', 'financial_highlights'),
            (r'(?:BUSINESS SEGMENTS|SEGMENT PERFORMANCE|SEGMENT WISE)', 'business_segments'),
            (r'(?:VALUATION|VALUATION METRICS|PRICE TARGET)', 'valuation'),
            (r'(?:RISK FACTORS|RISKS|KEY RISKS)', 'risk_factors'),
            (r'(?:OUTLOOK|FORECAST|PROJECTIONS)', 'outlook'),
            (r'(?:ANALYST RECOMMENDATION|RATING|RECOMMENDATION)', 'recommendation'),
            (r'(?:SHAREHOLDING|SHAREHOLDER|OWNERSHIP)', 'shareholding'),
            (r'(?:BALANCE SHEET|PROFIT & LOSS|CASH FLOW)', 'financial_statements'),
            (r'(?:RATIOS|KEY RATIOS|FINANCIAL RATIOS)', 'ratios')
        ]
        
        current_section = 'introduction'
        current_text = []
        lines = text.split('\n')
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
                
            # Check if this line starts a new section
            section_found = False
            for pattern, section_name in section_patterns:
                if re.search(pattern, line, re.IGNORECASE):
                    # Save previous section
                    if current_text:
                        sections[current_section] = '\n'.join(current_text)
                    
                    # Start new section
                    current_section = section_name
                    current_text = [line]
                    section_found = True
                    break
            
            if not section_found:
                current_text.append(line)
        
        # Add final section
        if current_text:
            sections[current_section] = '\n'.join(current_text)
        
        return sections
    
    def _create_overlapping_chunks(self, text: str, section_name: str) -> List[Dict[str, Any]]:
        """Create overlapping chunks for large sections"""
        chunks = []
        words = text.split()
        
        start = 0
        while start < len(words):
            end = min(start + self.max_chunk_size, len(words))
            chunk_words = words[start:end]
            chunk_text = ' '.join(chunk_words)
            
            chunks.append({
                'text': chunk_text,
                'section': section_name,
                'chunk_index': len(chunks),
                'start_word': start,
                'end_word': end
            })
            
            # Move start with overlap
            start = end - self.chunk_overlap
            if start >= len(words):
                break
        
        return chunks
    
    def create_embeddings(self, chunks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Create embeddings for chunks using OpenAI (batch processing)"""
        embeddings = []
        
        # Process in smaller batches to avoid memory issues
        batch_size = 5
        for i in range(0, len(chunks), batch_size):
            batch = chunks[i:i+batch_size]
            print(f"  📦 Processing batch {i//batch_size + 1}/{(len(chunks)-1)//batch_size + 1}")
            
            for j, chunk in enumerate(batch):
                try:
                    # Create enhanced text for embedding
                    enhanced_text = self._enhance_text_for_embedding(chunk)
                    
                    response = self.client.embeddings.create(
                        model=self.embedding_model,
                        input=enhanced_text
                    )
                    
                    embedding = response.data[0].embedding
                    
                    # Store chunk with embedding
                    chunk_with_embedding = {
                        **chunk,
                        'embedding': embedding,
                        'embedding_model': self.embedding_model,
                        'embedding_dimension': len(embedding)
                    }
                    
                    embeddings.append(chunk_with_embedding)
                    
                except Exception as e:
                    print(f"  ❌ Error creating embedding for chunk {i+j+1}: {str(e)}")
                    continue
        
        return embeddings
    
    def _enhance_text_for_embedding(self, chunk: Dict[str, Any]) -> str:
        """Enhance text with metadata for better semantic search"""
        text = chunk['text']
        metadata = chunk.get('metadata', {})
        section = chunk.get('section', '')
        
        # Add contextual information
        enhanced_parts = []
        
        # Company context
        if 'company_name' in metadata:
            enhanced_parts.append(f"Company: {metadata['company_name']}")
        
        # Section context
        if section:
            enhanced_parts.append(f"Section: {section}")
        
        # Financial context
        if 'currency' in metadata:
            enhanced_parts.append(f"Currency: {metadata['currency']}")
        
        if 'sector' in metadata:
            enhanced_parts.append(f"Sector: {metadata['sector']}")
        
        # Add enhanced context to text
        if enhanced_parts:
            context = " | ".join(enhanced_parts)
            enhanced_text = f"{context}\n\n{text}"
        else:
            enhanced_text = text
        
        return enhanced_text
    
    def vectorize_document(self, file_path: str, filename: str) -> Dict[str, Any]:
        """Complete vectorization pipeline for a financial document"""
        print(f"🔍 Vectorizing: {filename}")
        
        try:
            # Extract and preprocess text
            doc = fitz.open(file_path)
            text = ""
            for page in doc:
                text += page.get_text()
            doc.close()
            
            cleaned_text = self.preprocess_text(text)
            
            # Extract metadata using LLM
            from llm_extractor import FinancialLLMExtractor
            extractor = FinancialLLMExtractor()
            metadata = extractor.extract_all_data(cleaned_text)
            
            # Create semantic chunks
            print(f"  📄 Creating semantic chunks...")
            chunks = self.create_semantic_chunks(cleaned_text, metadata)
            print(f"  ✅ Created {len(chunks)} chunks")
            
            # Create embeddings
            print(f"  🧠 Creating embeddings...")
            vectorized_chunks = self.create_embeddings(chunks)
            
            return {
                'status': 'success',
                'filename': filename,
                'file_path': file_path,
                'metadata': metadata,
                'chunks': vectorized_chunks,
                'total_chunks': len(vectorized_chunks),
                'embedding_model': self.embedding_model
            }
            
        except Exception as e:
            return {
                'status': 'error',
                'filename': filename,
                'message': str(e)
            }

def test_vectorization():
    """Test the vectorization pipeline"""
    vectorizer = FinancialDocumentVectorizer()
    
    # Test with sample PDF
    pdf_folder = Path(__file__).parent.parent / "FRD Latest Report Updates"
    pdf_files = list(pdf_folder.glob("*.pdf"))
    
    if not pdf_files:
        print("❌ No PDF files found")
        return
    
    sample_pdf = pdf_files[0]
    print(f"📄 Testing vectorization with: {sample_pdf.name}")
    
    result = vectorizer.vectorize_document(str(sample_pdf), sample_pdf.name)
    
    if result['status'] == 'success':
        print(f"\n📊 VECTORIZATION RESULTS:")
        print(f"✅ Status: {result['status']}")
        print(f"✅ Total chunks: {result['total_chunks']}")
        print(f"✅ Embedding model: {result['embedding_model']}")
        
        # Show chunk distribution
        sections = {}
        for chunk in result['chunks']:
            section = chunk.get('section', 'unknown')
            sections[section] = sections.get(section, 0) + 1
        
        print(f"\n📋 CHUNK DISTRIBUTION:")
        for section, count in sections.items():
            print(f"  - {section}: {count} chunks")
        
        # Show sample chunk
        if result['chunks']:
            sample_chunk = result['chunks'][0]
            print(f"\n📝 SAMPLE CHUNK:")
            print(f"Section: {sample_chunk.get('section', 'N/A')}")
            print(f"Text length: {len(sample_chunk['text'])}")
            print(f"Embedding dimension: {len(sample_chunk['embedding'])}")
            print(f"Text preview: {sample_chunk['text'][:200]}...")
    
    else:
        print(f"❌ Vectorization failed: {result.get('message', 'Unknown error')}")

if __name__ == "__main__":
    test_vectorization()
