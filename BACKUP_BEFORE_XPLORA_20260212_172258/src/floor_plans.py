"""
Floor Plan Database Module
Queries floor_plan_analysis table for visual floor plan data
"""

import asyncpg
from typing import Dict, Any, List, Optional
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config.settings import settings


class FloorPlanManager:
    """Manages floor plan database queries"""
    
    def __init__(self):
        self.pool = None
    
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
                statement_cache_size=0  # Required for Supabase transaction pooler
            )
            print("✅ Floor plan database pool created")
    
    async def disconnect(self):
        """Close connection pool"""
        if self.pool:
            await self.pool.close()
            print("✅ Floor plan database pool closed")
    
    async def search_by_project_slugs(
        self,
        project_slugs: List[str],
        bedrooms: Optional[int] = None,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """
        Search floor plans by project slugs from Qdrant
        """
        
        if not self.pool:
            await self.connect()
        
        print(f"\n🏠 FLOOR PLAN DATABASE SEARCH\n")
        print(f"   Project slugs: {len(project_slugs)}")
        print(f"   Sample slugs: {project_slugs[:3]}")
        
        # Build WHERE clause
        where_conditions = []
        query_params = []
        param_count = 1
        
        # Filter by project slugs
        placeholders = ",".join([f"${i}" for i in range(1, len(project_slugs) + 1)])
        where_conditions.append(f'fp."project_slug" = ANY(ARRAY[{placeholders}]::text[])')
        query_params.extend(project_slugs)
        param_count += len(project_slugs)
        
        # Optional: Filter by bedrooms
        if bedrooms is not None:
            where_conditions.append(f'fp."bedrooms" = ${param_count}')
            query_params.append(bedrooms)
            param_count += 1
            print(f"   ✅ Filter: bedrooms = {bedrooms}")
        
        where_clause = " AND ".join(where_conditions)
        
        # Build query
        query = f"""
        SELECT 
            fp."id",
            fp."project_slug",
            fp."bedrooms",
            fp."bathrooms",
            fp."square_footage",
            fp."image_url",
            fp."features",
            fp."layout_analysis",
            fp."series_number"
        FROM floor_plan_analysis fp
        WHERE {where_clause}
        ORDER BY ARRAY_POSITION(ARRAY[{placeholders}]::text[], fp."project_slug")
        LIMIT ${param_count}
        """
        
        query_params.append(limit)
        
        print(f"📊 Executing floor plan query...")
        
        try:
            async with self.pool.acquire() as conn:
                rows = await conn.fetch(query, *query_params)
            
            # Convert to list of dicts
            floor_plans = []
            for row in rows:
                # Parse layout_analysis JSON (it comes as a string, needs parsing)
                import json
                
                layout = {}
                if row["layout_analysis"]:
                    if isinstance(row["layout_analysis"], str):
                        layout = json.loads(row["layout_analysis"])
                    else:
                        layout = row["layout_analysis"]
                
                features_list = []
                if row["features"]:
                    if isinstance(row["features"], str):
                        features_list = json.loads(row["features"])
                    else:
                        features_list = row["features"]
                
                floor_plans.append({
                    "id": str(row["id"]),
                    "project_slug": row["project_slug"],
                    "bedrooms": row["bedrooms"],
                    "bathrooms": float(row["bathrooms"]) if row["bathrooms"] else None,
                    "sqft": row["square_footage"],
                    "imageUrl": row["image_url"],
                    "features": features_list,
                    "layoutAnalysis": layout,
                    "seriesNumber": row["series_number"],
                    # Extract from layout_analysis
                    "hasBalcony": "terrace" in str(features_list).lower() or "balcony" in str(features_list).lower(),
                    "hasOpenKitchen": "open plan kitchen" in str(features_list).lower() or "open kitchen" in str(features_list).lower(),
                    "isCornerUnit": layout.get("unit_position", "").lower().find("corner") >= 0 if isinstance(layout, dict) else False
                })
            
            print(f"✅ Found {len(floor_plans)} floor plans")
            
            return floor_plans
            
        except Exception as e:
            print(f"❌ Floor plan query failed: {e}")
            import traceback
            traceback.print_exc()
            return []
    
    async def search_by_features(
        self,
        has_open_kitchen: Optional[bool] = None,
        has_balcony: Optional[bool] = None,
        is_corner_unit: Optional[bool] = None,
        bedrooms: Optional[int] = None,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """
        Search floor plans by visual features (fallback when no Qdrant results)
        """
        
        if not self.pool:
            await self.connect()
        
        print(f"\n🏠 FLOOR PLAN FEATURE SEARCH\n")
        
        # Build WHERE clause
        where_conditions = []
        query_params = []
        param_count = 1
        
        if has_open_kitchen is not None:
            # Search in features JSONB array - simpler approach
            where_conditions.append(f"CAST(fp.\"features\" AS TEXT) ILIKE '%open%kitchen%'")
            print(f"   ✅ Filter: hasOpenKitchen = {has_open_kitchen}")
        
        if has_balcony is not None:
            # Search for balcony or terrace in features
            where_conditions.append(f"(CAST(fp.\"features\" AS TEXT) ILIKE '%balcony%' OR CAST(fp.\"features\" AS TEXT) ILIKE '%terrace%')")
            print(f"   ✅ Filter: hasBalcony = {has_balcony}")
        
        if is_corner_unit is not None:
            # Search in layout_analysis->unit_position
            where_conditions.append(f"CAST(fp.\"layout_analysis\" AS TEXT) ILIKE '%corner%'")
            print(f"   ✅ Filter: isCornerUnit = {is_corner_unit}")
        
        if bedrooms is not None:
            where_conditions.append(f'fp."bedrooms" = ${param_count}')
            query_params.append(bedrooms)
            param_count += 1
            print(f"   ✅ Filter: bedrooms = {bedrooms}")
        
        where_clause = " AND ".join(where_conditions) if where_conditions else "1=1"
        
        # Build query
        query = f"""
        SELECT 
            fp."id",
            fp."project_slug",
            fp."bedrooms",
            fp."bathrooms",
            fp."square_footage",
            fp."image_url",
            fp."features",
            fp."layout_analysis",
            fp."series_number"
        FROM floor_plan_analysis fp
        WHERE {where_clause}
        LIMIT ${param_count}
        """
        
        query_params.append(limit)
        
        print(f"📊 Executing floor plan feature query...")
        print(f"   Query params: {query_params}")
        
        try:
            async with self.pool.acquire() as conn:
                rows = await conn.fetch(query, *query_params)
            
            print(f"   Raw rows returned: {len(rows)}")
            if rows:
                print(f"   First row features type: {type(rows[0]['features'])}")
                print(f"   First row features value: {rows[0]['features']}")
            
# Convert to list of dicts
            import json
            
            floor_plans = []
            for row in rows:
                # Parse JSONB fields that come as strings
                layout = {}
                if row["layout_analysis"]:
                    if isinstance(row["layout_analysis"], str):
                        try:
                            layout = json.loads(row["layout_analysis"])
                        except:
                            layout = {}
                    else:
                        layout = row["layout_analysis"]
                
                features_list = []
                if row["features"]:
                    if isinstance(row["features"], str):
                        try:
                            features_list = json.loads(row["features"])
                        except:
                            features_list = []
                    else:
                        features_list = row["features"]
                
                # Extract unit position safely
                unit_position = ""
                if isinstance(layout, dict):
                    unit_position = layout.get("unit_position", "")
                
                # Extract from data - improved detection
                features_str = " ".join(str(f).lower() for f in features_list)
                
                floor_plans.append({
                    "id": str(row["id"]),
                    "project_slug": row["project_slug"],
                    "bedrooms": row["bedrooms"],
                    "bathrooms": float(row["bathrooms"]) if row["bathrooms"] else None,
                    "sqft": row["square_footage"],
                    "imageUrl": row["image_url"],
                    "features": features_list,
                    "layoutAnalysis": layout,
                    "seriesNumber": row["series_number"],
                    # Extract from data - improved detection
                    "hasBalcony": ("terrace" in features_str or "balcony" in features_str),
                    "hasOpenKitchen": (("open plan kitchen" in features_str) or ("open kitchen" in features_str) or ("open plan" in features_str)),
                    "isCornerUnit": "corner" in unit_position.lower() if unit_position else False
                })
            
            print(f"✅ Found {len(floor_plans)} floor plans")
            
            return floor_plans
            
        except Exception as e:
            print(f"❌ Floor plan feature query failed: {e}")
            import traceback
            traceback.print_exc()
            return []


# Global floor plan manager instance
floor_plan_manager = FloorPlanManager()


# Helper functions
async def search_floor_plans_by_slugs(
    project_slugs: List[str],
    bedrooms: Optional[int] = None,
    limit: int = 50
) -> List[Dict[str, Any]]:
    """Convenience function to search by project slugs"""
    return await floor_plan_manager.search_by_project_slugs(project_slugs, bedrooms, limit)


async def search_floor_plans_by_features(
    has_open_kitchen: Optional[bool] = None,
    has_balcony: Optional[bool] = None,
    is_corner_unit: Optional[bool] = None,
    bedrooms: Optional[int] = None,
    limit: int = 50
) -> List[Dict[str, Any]]:
    """Convenience function to search by features"""
    return await floor_plan_manager.search_by_features(
        has_open_kitchen, has_balcony, is_corner_unit, bedrooms, limit
    )


# Test function
async def test_floor_plans():
    """Test floor plan database queries"""
    
    print("\n" + "="*60)
    print("🧪 TESTING FLOOR PLAN QUERIES")
    print("="*60)
    
    # Test 1: Search by features
    print("\n📊 Test 1: Search for open kitchen units")
    floor_plans = await search_floor_plans_by_features(
        has_open_kitchen=True,
        bedrooms=1,
        limit=5
    )
    
    print(f"\n   Found {len(floor_plans)} floor plans")
    if floor_plans:
        for i, fp in enumerate(floor_plans[:3]):
            print(f"   {i+1}. {fp['project_slug']} - {fp['bedrooms']}BR - {fp['sqft']} sqft")
            print(f"      Open Kitchen: {fp['hasOpenKitchen']}")
            print(f"      Balcony: {fp['hasBalcony']}")
            print(f"      Sample features: {fp['features'][:1]}")  # Show first feature
    
    # Test 2: Search by project slug
    print("\n📊 Test 2: Search by project slug (the-court)")
    floor_plans = await search_floor_plans_by_slugs(
        project_slugs=["the-court"],
        limit=5
    )
    
    print(f"\n   Found {len(floor_plans)} floor plans for the-court")
    if floor_plans:
        for i, fp in enumerate(floor_plans[:3]):
            print(f"   {i+1}. {fp['bedrooms']}BR, {fp['bathrooms']} bath - {fp['sqft']} sqft")
            print(f"      Features: {fp['features'][:2]}")  # Show first 2 features
    
    await floor_plan_manager.disconnect()
    
    print("\n" + "="*60)
    print("✅ FLOOR PLAN TESTS COMPLETE")
    print("="*60 + "\n")


if __name__ == "__main__":
    import asyncio
    asyncio.run(test_floor_plans())