"""
Database Connection Module
Handles all Postgres database operations
"""

import asyncpg
from typing import Dict, Any, List, Optional
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config.settings import settings


class DatabaseManager:
    """Manages Postgres database connections and queries"""
    
    def __init__(self):
        self.pool = None
    
    async def connect(self):
        """Create database connection pool"""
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
                statement_cache_size=0  # Required for Supabase transaction pooler
            )
            print("✅ Database pool created")
    
    async def disconnect(self):
        """Close connection pool"""
        if self.pool:
            await self.pool.close()
            print("✅ Database pool closed")
    
    async def search_properties(
        self,
        search_params: Dict[str, Any],
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """
        Search properties based on parameters
        Builds dynamic SQL query from search_params
        """
        
        if not self.pool:
            await self.connect()
        
        print(f"\n🔍 Building SQL query with params: {search_params}")
        
        # Build WHERE clause dynamically
        where_conditions = []
        query_params = []
        param_count = 1
        
        # Bedrooms
        if search_params.get("bedrooms") is not None:
            where_conditions.append(f'p."Bedrooms" = ${param_count}')
            query_params.append(search_params["bedrooms"])
            param_count += 1
            print(f"   ✅ Filter: bedrooms = {search_params['bedrooms']}")
        
        # Bathrooms
        if search_params.get("bathrooms") is not None:
            where_conditions.append(f'p."Bathrooms" = ${param_count}')
            query_params.append(search_params["bathrooms"])
            param_count += 1
            print(f"   ✅ Filter: bathrooms = {search_params['bathrooms']}")
        
        # Transaction Type
        if search_params.get("transaction_type"):
            where_conditions.append(f'p."Transaction_Type" = ${param_count}')
            query_params.append(search_params["transaction_type"])
            param_count += 1
            print(f"   ✅ Filter: transaction_type = {search_params['transaction_type']}")
        
        # Property Type
        if search_params.get("property_type"):
            where_conditions.append(f'p."Property_Type" = ${param_count}')
            query_params.append(search_params["property_type"])
            param_count += 1
            print(f"   ✅ Filter: property_type = {search_params['property_type']}")
        
        # Location (fuzzy match on Community, District, or Building)
        if search_params.get("location"):
            location = search_params["location"]
            where_conditions.append(f'''(
                CAST(p."Community" AS TEXT) ILIKE ${param_count} OR 
                CAST(p."District" AS TEXT) ILIKE ${param_count} OR 
                CAST(p."Building_Name" AS TEXT) ILIKE ${param_count}
            )''')
            query_params.append(f"%{location}%")
            param_count += 1
            print(f"   ✅ Filter: location LIKE {location}")
        
        # Price Range
        if search_params.get("max_price"):
            where_conditions.append(f'p."Price" <= ${param_count}')
            query_params.append(search_params["max_price"])
            param_count += 1
            print(f"   ✅ Filter: max_price = {search_params['max_price']}")
        
        if search_params.get("min_price"):
            where_conditions.append(f'p."Price" >= ${param_count}')
            query_params.append(search_params["min_price"])
            param_count += 1
            print(f"   ✅ Filter: min_price = {search_params['min_price']}")
        
        # Square Footage
        if search_params.get("min_sqft"):
            where_conditions.append(f'p."Property_Size_(sqft)" >= ${param_count}')
            query_params.append(search_params["min_sqft"])
            param_count += 1
            print(f"   ✅ Filter: min_sqft = {search_params['min_sqft']}")
        
        if search_params.get("max_sqft"):
            where_conditions.append(f'p."Property_Size_(sqft)" <= ${param_count}')
            query_params.append(search_params["max_sqft"])
            param_count += 1
            print(f"   ✅ Filter: max_sqft = {search_params['max_sqft']}")
        
        # Furnishing
        if search_params.get("furnishing"):
            where_conditions.append(f'p."Furnishing" = ${param_count}')
            query_params.append(search_params["furnishing"])
            param_count += 1
            print(f"   ✅ Filter: furnishing = {search_params['furnishing']}")
        
        # Developer
        if search_params.get("developer_name"):
            where_conditions.append(f'CAST(p."Developer" AS TEXT) ILIKE ${param_count}')
            query_params.append(f"%{search_params['developer_name']}%")
            param_count += 1
            print(f"   ✅ Filter: developer = {search_params['developer_name']}")
        
        # Off-Plan Status
        if search_params.get("off_plan_status"):
            where_conditions.append(f'p."Off-Plan_Status" = ${param_count}')
            query_params.append(search_params["off_plan_status"])
            param_count += 1
            print(f"   ✅ Filter: off_plan_status = {search_params['off_plan_status']}")
        
        # Visual Criteria - Corner Unit
        if search_params.get("corner_unit") is True:
            where_conditions.append(f'CAST(p."Features" AS TEXT) ILIKE ${param_count}')
            query_params.append("%corner unit%")
            param_count += 1
            print(f"   ✅ Filter: corner_unit = true")
        
        # Visual Criteria - Kitchen Type
        if search_params.get("kitchen_type"):
            where_conditions.append(f'CAST(p."Features" AS TEXT) ILIKE ${param_count}')
            query_params.append(f"%{search_params['kitchen_type']}%")
            param_count += 1
            print(f"   ✅ Filter: kitchen_type = {search_params['kitchen_type']}")
        
        # Visual Criteria - Balcony
        if search_params.get("balcony_access"):
            where_conditions.append(f'CAST(p."Features" AS TEXT) ILIKE ${param_count}')
            query_params.append("%balcony%")
            param_count += 1
            print(f"   ✅ Filter: balcony = true")
        
        # Build final WHERE clause
        where_clause = " AND ".join(where_conditions) if where_conditions else "1=1"
        
        # Build complete query
        query = f"""
        SELECT 
            p."Property_ID",
            p."Building_Name",
            p."Community",
            p."District",
            p."Developer",
            p."Bedrooms",
            p."Bathrooms",
            p."Property_Type",
            p."Transaction_Type",
            p."Price",
            p."Property_Size_(sqft)",
            p."Furnishing",
            p."Off-Plan_Status",
            p."Image_URL",
            p."Floor_Plan_URL",
            p."Latitude",
            p."Longitude",
            p."Features",
            CASE 
                WHEN CAST(p."Developer" AS TEXT) ILIKE '%Binghatti%' 
                THEN true ELSE false 
            END AS is_binghatti
        FROM properties_data p
        WHERE {where_clause}
        ORDER BY 
            is_binghatti DESC,
            CASE WHEN p."Price" IS NOT NULL THEN 0 ELSE 1 END,
            p."Price" ASC
        LIMIT ${param_count}
        """
        
        query_params.append(limit)
        
        print(f"\n📊 Executing query...")
        print(f"   Parameters: {query_params}")
        
        try:
            async with self.pool.acquire() as conn:
                rows = await conn.fetch(query, *query_params)
            
            # Convert to list of dicts with consistent naming
            properties = []
            for row in rows:
                properties.append({
                    "Property_ID": row["Property_ID"],
                    "Building_Name": row["Building_Name"],
                    "Community": row["Community"],
                    "District": row["District"],
                    "Developer": row["Developer"],
                    "Bedrooms": row["Bedrooms"],
                    "Bathrooms": row["Bathrooms"],
                    "Property_Type": row["Property_Type"],
                    "Transaction_Type": row["Transaction_Type"],
                    "Price": row["Price"],
                    "Property_Size_sqft": row["Property_Size_(sqft)"],
                    "Furnishing": row["Furnishing"],
                    "Off_Plan_Status": row["Off-Plan_Status"],
                    "Image_URL": row["Image_URL"],
                    "Floor_Plan_URL": row["Floor_Plan_URL"],
                    "latitude": row["Latitude"],  # lowercase for consistency
                    "longitude": row["Longitude"],  # lowercase for consistency
                    "Features": row["Features"],
                    "is_binghatti": row["is_binghatti"]
                })
            
            print(f"✅ Found {len(properties)} properties")
            
            return properties
            
        except Exception as e:
            print(f"❌ Database query error: {e}")
            import traceback
            traceback.print_exc()
            raise


# Global database manager instance
db_manager = DatabaseManager()


# Helper function for easy access
async def search_properties_db(
    search_params: Dict[str, Any],
    limit: int = 100
) -> List[Dict[str, Any]]:
    """
    Convenience function to search properties
    """
    return await db_manager.search_properties(search_params, limit)


# Test function
async def test_database():
    """Test database connection and queries"""
    
    print("\n" + "="*60)
    print("🧪 TESTING DATABASE CONNECTION")
    print("="*60)
    
    # Test 1: Simple query
    print("\n📊 Test 1: 2 bedroom apartments")
    results = await search_properties_db({"bedrooms": 2}, limit=5)
    print(f"   Found: {len(results)} properties")
    if results:
        print(f"   First: {results[0]['Building_Name']} - AED {results[0]['Price']:,}")
        print(f"   Has latitude: {'latitude' in results[0]}")
        print(f"   Latitude: {results[0].get('latitude')}")
    
    # Test 2: With location
    print("\n📊 Test 2: Properties in Dubai Marina")
    results = await search_properties_db({"location": "Dubai Marina"}, limit=5)
    print(f"   Found: {len(results)} properties")
    if results:
        print(f"   First: {results[0]['Building_Name']}")
        print(f"   Location: ({results[0]['latitude']}, {results[0]['longitude']})")
    
    # Test 3: Corner units
    print("\n📊 Test 3: Corner units")
    results = await search_properties_db({"bedrooms": 2, "corner_unit": True}, limit=5)
    print(f"   Found: {len(results)} properties")
    if results:
        print(f"   First: {results[0]['Building_Name']}")
        print(f"   Features: {results[0]['Features']}")
    
    # Test 4: Price range
    print("\n📊 Test 4: Under 1M AED")
    results = await search_properties_db({"max_price": 1000000}, limit=5)
    print(f"   Found: {len(results)} properties")
    if results:
        print(f"   Cheapest: {results[0]['Building_Name']} - AED {results[0]['Price']:,}")
    
    # Test 5: Transaction type
    print("\n📊 Test 5: Properties for Rent")
    results = await search_properties_db({"transaction_type": "Rent"}, limit=5)
    print(f"   Found: {len(results)} properties")
    if results:
        print(f"   First rental: {results[0]['Building_Name']} - AED {results[0]['Price']:,}/year")
    
    await db_manager.disconnect()
    
    print("\n" + "="*60)
    print("✅ DATABASE TESTS COMPLETE")
    print("="*60 + "\n")


if __name__ == "__main__":
    import asyncio
    asyncio.run(test_database())