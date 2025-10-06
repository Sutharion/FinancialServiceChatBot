#!/usr/bin/env python3
"""
Simple and Efficient Vectorization for Financial Documents
Industry-standard approach with minimal memory usage
"""

import os
import re
from typing import List, Dict, Any
from pathlib import Path
from dotenv import load_dotenv
import openai

load_dotenv()

class SimpleFinancialVectorizer:
    """Simple, efficient vectorization for financial documents"""
    
    def __init__(self):
        self.client = openai.OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        self.embedding_model = "text-embedding-3-large"
    
    def preprocess_text(self, text: str) -> str:
        """Clean and preprocess financial document text"""
        # Remove excessive whitespace
        text = re.sub(r'\n\s*\n\s*\n+', '\n\n', text)
        text = re.sub(r'[ \t]+', ' ', text)
        
        # Clean financial artifacts
        text = re.sub(r'[^\w\s\.\,\:\;\-\(\)\[\]\{\}\"\'\/\@\#\$\%\&\*\+\=\<\>\?\!]', '', text)
        
        return text.strip()
    
    def create_simple_chunks(self, text: str, chunk_size: int = 1000) -> List[str]:
        """Create simple overlapping chunks"""
        words = text.split()
        chunks = []
        
        for i in range(0, len(words), chunk_size):
            chunk_words = words[i:i+chunk_size]
            chunk_text = ' '.join(chunk_words)
            if len(chunk_text.strip()) > 50:  # Only meaningful chunks
                chunks.append(chunk_text)
        
        return chunks
    
    def create_embedding(self, text: str) -> List[float]:
        """Create embedding for a single text"""
        try:
            response = self.client.embeddings.create(
                model=self.embedding_model,
                input=text
            )
            return response.data[0].embedding
        except Exception as e:
            print(f"Error creating embedding: {str(e)}")
            return []
    
    def vectorize_document(self, text: str, metadata: Dict[str, Any] = None) -> Dict[str, Any]:
        """Vectorize a financial document"""
        if metadata is None:
            metadata = {}
        
        # Preprocess text
        cleaned_text = self.preprocess_text(text)
        
        # Create chunks
        chunks = self.create_simple_chunks(cleaned_text)
        
        # Create embeddings for each chunk
        vectorized_chunks = []
        for i, chunk in enumerate(chunks):
            print(f"  📦 Processing chunk {i+1}/{len(chunks)}")
            
            embedding = self.create_embedding(chunk)
            if embedding:
                vectorized_chunks.append({
                    'chunk_id': i,
                    'text': chunk,
                    'embedding': embedding,
                    'metadata': metadata
                })
        
        return {
            'total_chunks': len(vectorized_chunks),
            'chunks': vectorized_chunks,
            'embedding_model': self.embedding_model
        }

def test_simple_vectorization():
    """Test the simple vectorization approach"""
    from pathlib import Path
    import fitz  # PyMuPDF
    
    vectorizer = SimpleFinancialVectorizer()
    
    # Test with sample PDF
    pdf_folder = Path(__file__).parent.parent / "FRD Latest Report Updates"
    pdf_files = list(pdf_folder.glob("*.pdf"))
    
    if not pdf_files:
        print("❌ No PDF files found")
        return
    
    sample_pdf = pdf_files[0]
    print(f"📄 Testing with: {sample_pdf.name}")
    
    try:
        # Extract text
        doc = fitz.open(str(sample_pdf))
        text = ""
        for page in doc:
            text += page.get_text()
        doc.close()
        
        print(f"📄 Extracted {len(text)} characters")
        
        # Vectorize
        result = vectorizer.vectorize_document(text, {
            'company_name': 'Test Company',
            'currency': 'INR'
        })
        
        print(f"✅ Created {result['total_chunks']} vectorized chunks")
        print(f"✅ Using model: {result['embedding_model']}")
        
        if result['chunks']:
            sample_chunk = result['chunks'][0]
            print(f"\n📝 Sample chunk:")
            print(f"  Text length: {len(sample_chunk['text'])}")
            print(f"  Embedding dimension: {len(sample_chunk['embedding'])}")
            print(f"  Text preview: {sample_chunk['text'][:200]}...")
    
    except Exception as e:
        print(f"❌ Error: {str(e)}")

if __name__ == "__main__":
    test_simple_vectorization()
