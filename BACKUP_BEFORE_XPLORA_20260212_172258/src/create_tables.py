"""
Create context management tables
"""

import asyncio
import asyncpg
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config.settings import settings


async def create_tables():
    """Create n8n_chat_history and memory tables"""
    
    print("\n" + "="*60)
    print("📊 CREATING CONTEXT TABLES")
    print("="*60)
    
    conn = await asyncpg.connect(
        host=settings.postgres_host,
        port=settings.postgres_port,
        database=settings.postgres_db,
        user=settings.postgres_user,
        password=settings.postgres_password,
        statement_cache_size=0
    )
    
    try:
        # Create n8n_chat_history table
        print("\n1️⃣ Creating n8n_chat_history table...")
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS n8n_chat_history (
                id SERIAL PRIMARY KEY,
                session_id TEXT NOT NULL,
                message_type TEXT NOT NULL,
                message TEXT NOT NULL,
                metadata JSONB,
                created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
            )
        """)
        print("   ✅ n8n_chat_history table created")
        
        # Create index
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_chat_history_session 
            ON n8n_chat_history(session_id, created_at DESC)
        """)
        print("   ✅ Index created")
        
        # Create memory table
        print("\n2️⃣ Creating memory table...")
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS memory (
                id SERIAL PRIMARY KEY,
                session_id TEXT NOT NULL,
                key TEXT NOT NULL,
                value JSONB,
                created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
            )
        """)
        print("   ✅ memory table created")
        
        # Create index
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_memory_session_key 
            ON memory(session_id, key, created_at DESC)
        """)
        print("   ✅ Index created")
        
        # Verify tables exist
        print("\n3️⃣ Verifying tables...")
        
        chat_count = await conn.fetchval("SELECT COUNT(*) FROM n8n_chat_history")
        memory_count = await conn.fetchval("SELECT COUNT(*) FROM memory")
        
        print(f"   ✅ n8n_chat_history: {chat_count} rows")
        print(f"   ✅ memory: {memory_count} rows")
        
    finally:
        await conn.close()
    
    print("\n" + "="*60)
    print("✅ CONTEXT TABLES CREATED SUCCESSFULLY")
    print("="*60 + "\n")


if __name__ == "__main__":
    asyncio.run(create_tables())