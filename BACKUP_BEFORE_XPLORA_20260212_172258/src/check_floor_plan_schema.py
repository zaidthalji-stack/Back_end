"""
Check floor_plan_analysis table schema
"""

import asyncio
import asyncpg
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config.settings import settings


async def check_schema():
    """Check the actual column names in floor_plan_analysis table"""
    
    print("\n" + "="*60)
    print("🔍 CHECKING FLOOR PLAN TABLE SCHEMA")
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
        # Get column names
        columns = await conn.fetch('''
            SELECT column_name, data_type
            FROM information_schema.columns
            WHERE table_name = 'floor_plan_analysis'
            ORDER BY ordinal_position
        ''')
        
        print(f"\n📊 Columns in floor_plan_analysis table:\n")
        for col in columns:
            print(f"   {col['column_name']} ({col['data_type']})")
        
        # Get sample row
        print(f"\n📊 Sample floor plan record:\n")
        sample = await conn.fetchrow('SELECT * FROM floor_plan_analysis LIMIT 1')
        
        if sample:
            for key, value in dict(sample).items():
                print(f"   {key}: {value}")
        else:
            print("   ⚠️ No records found in table")
        
        # Get count
        count = await conn.fetchval('SELECT COUNT(*) FROM floor_plan_analysis')
        print(f"\n📊 Total floor plans: {count}")
        
    finally:
        await conn.close()
    
    print("\n" + "="*60)
    print("✅ SCHEMA CHECK COMPLETE")
    print("="*60 + "\n")


if __name__ == "__main__":
    asyncio.run(check_schema())