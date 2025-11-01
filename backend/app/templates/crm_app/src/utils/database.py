
import os
import asyncpg
from contextlib import asynccontextmanager

DATABASE_URL = os.getenv("DATABASE_URL")

_pool = None

async def init_db():
    """Initialize database connection pool"""
    global _pool
    _pool = await asyncpg.create_pool(DATABASE_URL)
    print("✅ Database pool created")

@asynccontextmanager
async def get_db_connection():
    """Get database connection from pool"""
    async with _pool.acquire() as connection:
        yield connection
