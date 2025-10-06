#!/usr/bin/env python3
"""
Run ingestion with Docker pgvector container settings
"""

import os
import sys

# Set environment variables for Docker container
os.environ['DB_HOST'] = 'localhost'
os.environ['DB_PORT'] = '5433'
os.environ['DB_NAME'] = 'financial_services'
os.environ['DB_USER'] = 'financial_user'
os.environ['DB_PASSWORD'] = 'financial_password'

# Import and run the main ingestion
from ingest_documents import main

if __name__ == "__main__":
    print("🚀 Starting document ingestion with Docker pgvector container...")
    print(f"📊 Database: {os.environ['DB_HOST']}:{os.environ['DB_PORT']}")
    main()
