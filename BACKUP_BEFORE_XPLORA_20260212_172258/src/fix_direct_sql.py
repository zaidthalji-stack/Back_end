"""
Quick fix for direct SQL latitude/longitude issue
"""

import asyncio
import asyncpg
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config.settings import settings


async def check_columns():
    """Check actual column names in database"""
    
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
        query = """
        SELECT column_name, data_type 
        FROM information_schema.columns 
        WHERE table_name = 'properties_data'
        AND column_name ILIKE '%lat%' OR column_name ILIKE '%long%'
        ORDER BY column_name
        """
        
        rows = await conn.fetch(query)
        
        print("\n" + "="*60)
        print("📊 LOCATION COLUMNS IN DATABASE")
        print("="*60)
        
        for row in rows:
            print(f"   Column: {row['column_name']}")
            print(f"   Type: {row['data_type']}")
            print()
        
        # Test query
        test_query = 'SELECT "Latitude", "Longitude" FROM properties_data LIMIT 1'
        
        try:
            result = await conn.fetchrow(test_query)
            print("✅ Latitude/Longitude columns exist and work!")
            print(f"   Sample: Lat={result['Latitude']}, Lng={result['Longitude']}")
        except Exception as e:
            print(f"❌ Error with Latitude/Longitude: {e}")
            
            # Try alternate names
            alt_query = 'SELECT * FROM properties_data LIMIT 1'
            result = await conn.fetchrow(alt_query)
            print("\n   Available columns:")
            for col in result.keys():
                if 'lat' in col.lower() or 'lon' in col.lower() or 'lng' in col.lower():
                    print(f"      - {col}")
    
    finally:
        await conn.close()


if __name__ == "__main__":
    asyncio.run(check_columns())