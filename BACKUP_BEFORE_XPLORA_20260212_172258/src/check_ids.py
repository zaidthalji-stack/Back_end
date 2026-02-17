"""
ID Mapping Investigation
Check Qdrant vs Database property IDs
"""

import asyncio
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database import db_manager
from nodes.qdrant_search import search_qdrant_properties
from nodes.embeddings import generate_embeddings


async def investigate_id_mapping():
    """
    Compare Qdrant property IDs with Database property IDs
    """
    
    print("\n" + "="*60)
    print("🔍 INVESTIGATING ID MAPPING")
    print("="*60)
    
    # Step 1: Get sample from Qdrant
    print("\n📊 Step 1: Get sample property IDs from Qdrant")
    
    embedding_result = await generate_embeddings(
        property_query_text="apartment in Dubai Marina"
    )
    
    qdrant_matches = await search_qdrant_properties(
        embedding=embedding_result["property_embedding"],
        limit=10,
        score_threshold=0.3
    )
    
    print(f"\n   Qdrant returned {len(qdrant_matches)} results")
    print(f"\n   Sample Qdrant IDs:")
    for i, match in enumerate(qdrant_matches[:5]):
        print(f"      {i+1}. {match['property_id']}")
    
    # Step 2: Get sample from Database (with statement_cache_size=0 for Supabase pooler)
    print("\n📊 Step 2: Get sample property IDs from Database")
    
    import asyncpg
    from config.settings import settings
    
    # Create single connection with statement_cache_size=0 for Supabase transaction pooler
async def connect(self):
    """Create connection pool"""
    if self.pool is None:
        self.pool = await asyncpg.create_pool(
            host=settings.postgres_host,
            port=settings.postgres_port,
            database=settings.postgres_db,
            user=settings.postgres_user,
            password=settings.postgres_password,
            min_size=2,
            max_size=10,
            command_timeout=60,
            statement_cache_size=0  # ← ADD THIS for Supabase transaction pooler
        )
        print("✅ Database pool created")
    try:
        # Get sample IDs from database
        db_sample = await conn.fetch('''
            SELECT "Property_ID" 
            FROM properties_data 
            LIMIT 10
        ''')
        
        print(f"\n   Database has properties")
        print(f"\n   Sample Database IDs:")
        for i, row in enumerate(db_sample[:5]):
            print(f"      {i+1}. {row['Property_ID']}")
        
        # Step 3: Check ID format patterns
        print("\n📊 Step 3: Analyze ID patterns")
        
        qdrant_id_sample = qdrant_matches[0]['property_id']
        db_id_sample = db_sample[0]['Property_ID']
        
        print(f"\n   Qdrant ID example: '{qdrant_id_sample}'")
        print(f"   Database ID example: '{db_id_sample}'")
        print(f"\n   Format comparison:")
        print(f"      Qdrant prefix: '{qdrant_id_sample.split('-')[0] if '-' in qdrant_id_sample else 'N/A'}'")
        print(f"      Database prefix: '{db_id_sample.split('-')[0] if '-' in db_id_sample else 'N/A'}'")
        
        # Check if there's any overlap
        qdrant_ids = [m['property_id'] for m in qdrant_matches]
        
        overlap_check = await conn.fetchval('''
            SELECT COUNT(*)
            FROM properties_data
            WHERE "Property_ID" = ANY($1::text[])
        ''', qdrant_ids)
        
        print(f"\n   📊 Direct ID match: {overlap_check}/{len(qdrant_ids)} properties exist in database")
        
        if overlap_check == 0:
            print("\n   ⚠️ ZERO MATCHES - Qdrant and Database have different datasets!")
            
            # Check if any partial matches exist
            print("\n   Checking for partial/pattern matches...")
            
            # Try to find any pattern
            for qid in qdrant_ids[:3]:
                partial_match = await conn.fetch('''
                    SELECT "Property_ID"
                    FROM properties_data
                    WHERE "Property_ID" LIKE $1
                    LIMIT 3
                ''', f'%{qid.split("-")[1] if "-" in qid else qid}%')
                
                if partial_match:
                    print(f"\n      Qdrant ID '{qid}' - Similar DB IDs found:")
                    for pm in partial_match:
                        print(f"         - {pm['Property_ID']}")
        
        # Step 4: Count total properties
        print("\n📊 Step 4: Database Statistics")
        
        total_count = await conn.fetchval('SELECT COUNT(*) FROM properties_data')
        print(f"\n   Total properties in database: {total_count:,}")
        
        # Get ID prefix distribution in database
        prefix_dist = await conn.fetch('''
            SELECT 
                LEFT("Property_ID", POSITION('-' IN "Property_ID") - 1) as prefix,
                COUNT(*) as count
            FROM properties_data
            WHERE "Property_ID" LIKE '%-%'
            GROUP BY prefix
            ORDER BY count DESC
            LIMIT 5
        ''')
        
        print(f"\n   Database ID prefixes:")
        for row in prefix_dist:
            print(f"      {row['prefix']}: {row['count']:,} properties")
        
        # Step 5: Check Dubai Marina specifically
        print("\n📊 Step 5: Dubai Marina Properties Check")
        
        marina_count = await conn.fetchval('''
            SELECT COUNT(*)
            FROM properties_data
            WHERE CAST("Community" AS TEXT) ILIKE '%Dubai Marina%'
        ''')
        
        print(f"\n   Properties in Dubai Marina: {marina_count}")
        
        marina_sample = await conn.fetch('''
            SELECT "Property_ID", "Building_Name", "Bedrooms", "Price"
            FROM properties_data
            WHERE CAST("Community" AS TEXT) ILIKE '%Dubai Marina%'
            LIMIT 5
        ''')
        
        print(f"\n   Sample Marina properties in DB:")
        for row in marina_sample:
            print(f"      {row['Property_ID']} - {row['Building_Name']} ({row['Bedrooms']}BR) - AED {row['Price']:,}")
        
    finally:
        await conn.close()
    
    print("\n" + "="*60)
    print("✅ INVESTIGATION COMPLETE")
    print("="*60 + "\n")
    print("\n🔍 CONCLUSION:")
    print("   If overlap = 0: Qdrant was built from OLD data")
    print("   If overlap > 0: IDs match, search should work")
    print("\n💡 NEXT STEPS:")
    print("   1. If no overlap: Rebuild Qdrant with current database IDs")
    print("   2. If overlap exists: Fix the query to use matched IDs")
    print("="*60 + "\n")

if __name__ == "__main__":
    asyncio.run(investigate_id_mapping())