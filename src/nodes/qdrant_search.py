"""
Qdrant Search Node
Performs semantic vector search in Qdrant
"""

import httpx
from typing import List, Dict, Any, Optional
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from config.settings import settings


async def search_qdrant_properties(
    embedding: List[float],
    limit: int = 100,
    score_threshold: float = 0.5
) -> List[Dict[str, Any]]:
    """
    Search Qdrant properties collection
    Returns property IDs with similarity scores
    """
    
    print(f"\n🔍 QDRANT PROPERTY SEARCH\n")
    print(f"   Embedding dimensions: {len(embedding)}")
    print(f"   Limit: {limit}")
    print(f"   Score threshold: {score_threshold}")
    
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                f"{settings.qdrant_url}/collections/properties/points/search",
                headers={"api-key": settings.qdrant_api_key},
                json={
                    "vector": embedding,
                    "limit": limit,
                    "score_threshold": score_threshold,
                    "with_payload": True
                }
            )
            
            response.raise_for_status()
            data = response.json()
            
            results = data.get("result", [])
            
            print(f"✅ Found {len(results)} results from Qdrant")
            
            # DEBUG: Print first result to see structure
            if results:
                print(f"\n🔍 DEBUG - First result structure:")
                print(f"   Keys: {results[0].keys()}")
                print(f"   Payload keys: {results[0].get('payload', {}).keys()}")
                print(f"   Full payload: {results[0].get('payload', {})}")
            
            # Extract property IDs and scores
            property_matches = []
            for i, item in enumerate(results):
                payload = item.get("payload", {})
                
                # Try different possible field names for property ID
                property_id = (
                    payload.get("Property_ID") or 
                    payload.get("property_id") or
                    payload.get("id") or
                    payload.get("propertyId")
                )
                
                score = item.get("score", 0)
                
                if property_id:
                    property_matches.append({
                        "property_id": property_id,
                        "score": score,
                        "rank": i + 1
                    })
                else:
                    print(f"   ⚠️ No property_id found in item {i}, payload keys: {payload.keys()}")
            
            print(f"   Extracted {len(property_matches)} property IDs")
            if property_matches:
                print(f"   Top match: {property_matches[0]['property_id']} (score: {property_matches[0]['score']:.4f})")
            
            return property_matches
            
    except Exception as e:
        print(f"❌ Qdrant search failed: {e}")
        import traceback
        traceback.print_exc()
        return []


async def search_qdrant_floor_plans(
    embedding: List[float],
    limit: int = 50,
    score_threshold: float = 0.5
) -> List[Dict[str, Any]]:
    """
    Search Qdrant floor_plans collection
    Returns project slugs with similarity scores
    """
    
    print(f"\n🏠 QDRANT FLOOR PLAN SEARCH\n")
    print(f"   Embedding dimensions: {len(embedding)}")
    print(f"   Limit: {limit}")
    print(f"   Score threshold: {score_threshold}")
    
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                f"{settings.qdrant_url}/collections/floor_plans/points/search",
                headers={"api-key": settings.qdrant_api_key},
                json={
                    "vector": embedding,
                    "limit": limit,
                    "score_threshold": score_threshold,
                    "with_payload": True
                }
            )
            
            response.raise_for_status()
            data = response.json()
            
            results = data.get("result", [])
            
            print(f"✅ Found {len(results)} floor plan results from Qdrant")
            
            # DEBUG: Print first result to see structure
            if results:
                print(f"\n🔍 DEBUG - First floor plan result:")
                print(f"   Payload keys: {results[0].get('payload', {}).keys()}")
                print(f"   Full payload: {results[0].get('payload', {})}")
            
            # Extract project slugs and scores
            floor_plan_matches = []
            for i, item in enumerate(results):
                payload = item.get("payload", {})
                
                # Try different possible field names
                project_slug = (
                    payload.get("projectSlug") or
                    payload.get("project_slug") or
                    payload.get("slug") or
                    payload.get("project")
                )
                
                score = item.get("score", 0)
                
                if project_slug:
                    floor_plan_matches.append({
                        "project_slug": project_slug,
                        "score": score,
                        "rank": i + 1,
                        "unit_type": payload.get("unitType") or payload.get("unit_type"),
                        "bedrooms": payload.get("bedrooms"),
                        "image_url": payload.get("imageUrl") or payload.get("image_url")
                    })
                else:
                    print(f"   ⚠️ No project_slug found in item {i}, payload keys: {payload.keys()}")
            
            print(f"   Extracted {len(floor_plan_matches)} project slugs")
            if floor_plan_matches:
                print(f"   Top match: {floor_plan_matches[0]['project_slug']} (score: {floor_plan_matches[0]['score']:.4f})")
            
            return floor_plan_matches
            
    except Exception as e:
        print(f"❌ Qdrant floor plan search failed: {e}")
        import traceback
        traceback.print_exc()
        return []


# Test function
async def test_qdrant_search():
    """Test Qdrant search with sample embeddings"""
    
    print("\n" + "="*60)
    print("🧪 TESTING QDRANT SEARCH")
    print("="*60)
    
    # Import embeddings module with proper path
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).parent))
    from embeddings import generate_embeddings
    
    # Test 1: Search properties
    print("\n📊 Test 1: Search properties collection")
    embedding_result = await generate_embeddings(
        property_query_text="2 bedroom apartment in Dubai Marina"
    )
    
    if embedding_result["property_embedding"]:
        matches = await search_qdrant_properties(
            embedding=embedding_result["property_embedding"],
            limit=10,
            score_threshold=0.3
        )
        
        print(f"\n   Top 5 matches:")
        for match in matches[:5]:
            print(f"      {match['rank']}. {match['property_id']} - Score: {match['score']:.4f}")
    
    # Test 2: Search floor plans
    print("\n📊 Test 2: Search floor_plans collection")
    embedding_result = await generate_embeddings(
        floor_plan_query_text="corner unit with open kitchen"
    )
    
    if embedding_result["floor_plan_embedding"]:
        matches = await search_qdrant_floor_plans(
            embedding=embedding_result["floor_plan_embedding"],
            limit=10,
            score_threshold=0.3
        )
        
        print(f"\n   Top 5 floor plan matches:")
        for match in matches[:5]:
            print(f"      {match['rank']}. {match['project_slug']} - Score: {match['score']:.4f}")
    
    print("\n" + "="*60)
    print("✅ QDRANT SEARCH TESTS COMPLETE")
    print("="*60 + "\n")


if __name__ == "__main__":
    import asyncio
    asyncio.run(test_qdrant_search())