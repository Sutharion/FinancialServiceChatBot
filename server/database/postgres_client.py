"""
PostgreSQL Client for Financial Services Assistant
"""

import asyncio
import logging
import os
from typing import List, Dict, Any, Optional

import asyncpg
from asyncpg import Pool

logger = logging.getLogger(__name__)

class PostgresClient:
    def __init__(self):
        self.pool: Optional[Pool] = None
        self.host = os.getenv("DB_HOST", "localhost")
        self.port = int(os.getenv("DB_PORT", "5432"))
        self.database = os.getenv("DB_NAME", "financial_services")
        self.user = os.getenv("DB_USER", "postgres")
        self.password = os.getenv("DB_PASSWORD", "")
    
    async def connect(self):
        """Create database connection pool"""
        if self.pool is None:
            try:
                self.pool = await asyncpg.create_pool(
                    host=self.host,
                    port=self.port,
                    database=self.database,
                    user=self.user,
                    password=self.password,
                    min_size=1,
                    max_size=20,
                    command_timeout=60
                )
                logger.info("✅ Database connection pool created")
            except Exception as error:
                logger.error(f"❌ Failed to create database connection pool: {error}")
                raise error
    
    async def query(self, sql: str, params: List[Any] = None) -> List[Dict[str, Any]]:
        """Execute a query and return results"""
        if self.pool is None:
            await self.connect()
        
        try:
            logger.info(f"🔍 Executing query: {sql[:100]}...")
            async with self.pool.acquire() as connection:
                rows = await connection.fetch(sql, *(params or []))
                results = [dict(row) for row in rows]
                logger.info(f"✅ Query executed successfully, returned {len(results)} rows")
                return results
        except Exception as error:
            logger.error(f"❌ Database query error: {error}")
            raise error
    
    async def test_connection(self) -> bool:
        """Test database connection"""
        try:
            if self.pool is None:
                await self.connect()
            
            async with self.pool.acquire() as connection:
                result = await connection.fetchval("SELECT NOW() as current_time")
                logger.info(f"✅ Database connection successful: {result}")
                return True
        except Exception as error:
            logger.error(f"❌ Database connection failed: {error}")
            return False
    
    async def close(self):
        """Close database connection pool"""
        if self.pool:
            await self.pool.close()
            self.pool = None
            logger.info("🔌 Database connection pool closed")
