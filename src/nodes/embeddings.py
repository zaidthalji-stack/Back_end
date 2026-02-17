"""
Embedding Generator Node
Generates vector embeddings for semantic search using OpenAI
"""

from openai import AsyncOpenAI
from typing import Dict, Any, List, Optional
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from config.settings import settings


async def generate_embeddings(
    property_query_text: Optional[str] = None,
    floor_plan_query_text: Optional[str] = None,
    openai_api_key: str = None
) -> Dict[str, Any]:
    """
    Generate embeddings for property and/or floor plan queries
    Uses OpenAI's text-embedding-3-small model (1536 dimensions)
    """
    
    if not openai_api_key:
        openai_api_key = settings.openai_api_key
    
    client = AsyncOpenAI(api_key=openai_api_key)
    
    result = {
        "property_embedding": None,
        "floor_plan_embedding": None,
        "property_query_text": property_query_text,
        "floor_plan_query_text": floor_plan_query_text
    }
    
    print("\n🧬 GENERATING EMBEDDINGS\n")
    
    # Generate property embedding
    if property_query_text:
        print(f"   Property query: '{property_query_text}'")
        try:
            response = await client.embeddings.create(
                model="text-embedding-3-small",
                input=property_query_text,
                dimensions=1536
            )
            result["property_embedding"] = response.data[0].embedding
            print(f"   ✅ Property embedding: {len(result['property_embedding'])} dimensions")
        except Exception as e:
            print(f"   ❌ Property embedding failed: {e}")
    
    # Generate floor plan embedding
    if floor_plan_query_text:
        print(f"   Floor plan query: '{floor_plan_query_text}'")
        try:
            response = await client.embeddings.create(
                model="text-embedding-3-small",
                input=floor_plan_query_text,
                dimensions=1536
            )
            result["floor_plan_embedding"] = response.data[0].embedding
            print(f"   ✅ Floor plan embedding: {len(result['floor_plan_embedding'])} dimensions")
        except Exception as e:
            print(f"   ❌ Floor plan embedding failed: {e}")
    
    return result


def build_query_texts(search_params: Dict[str, Any], has_visual_criteria: bool) -> Dict[str, str]:
    """
    Build enriched query texts for embedding generation
    Combines search parameters into natural language
    """
    
    print("\n📝 BUILDING QUERY TEXTS\n")
    
    # ═══════════════════════════════════════════════════════════
    # BUILD PROPERTY QUERY TEXT
    # ═══════════════════════════════════════════════════════════
    property_parts = []
    
    # Bedrooms
    if search_params.get("bedrooms"):
        property_parts.append(f"{search_params['bedrooms']} bedroom")
    
    # Property Type
    if search_params.get("property_type"):
        property_parts.append(search_params["property_type"].lower())
    
    # Location
    if search_params.get("location"):
        property_parts.append(f"in {search_params['location']}")
    
    # Transaction Type
    if search_params.get("transaction_type"):
        property_parts.append(f"for {search_params['transaction_type'].lower()}")
    
    # Developer
    if search_params.get("developer_name"):
        property_parts.append(f"by {search_params['developer_name']}")
    
    # Visual features (merged into search_params)
    if search_params.get("corner_unit"):
        property_parts.append("corner unit")
    
    if search_params.get("kitchen_type"):
        property_parts.append(search_params["kitchen_type"].lower())
    
    if search_params.get("balcony_access"):
        property_parts.append("with balcony")
    
    property_query_text = " ".join(property_parts) if property_parts else None
    
    # ═══════════════════════════════════════════════════════════
    # BUILD FLOOR PLAN QUERY TEXT (if visual search)
    # ═══════════════════════════════════════════════════════════
    floor_plan_query_text = None
    
    if has_visual_criteria:
        floor_plan_parts = []
        
        # Bedrooms
        if search_params.get("bedrooms"):
            floor_plan_parts.append(f"{search_params['bedrooms']} bedroom unit")
        
        # Visual features
        if search_params.get("corner_unit"):
            floor_plan_parts.append("corner unit")
        if search_params.get("kitchen_type"):
            floor_plan_parts.append(search_params["kitchen_type"].lower())
        if search_params.get("balcony_access"):
            floor_plan_parts.append("balcony")
        if search_params.get("natural_light"):
            floor_plan_parts.append(f"{search_params['natural_light']} light")
        
        floor_plan_query_text = " ".join(floor_plan_parts) if floor_plan_parts else None
    
    print(f"   Property query: '{property_query_text or '(none)'}'")
    print(f"   Floor plan query: '{floor_plan_query_text or '(none)'}'")
    
    return {
        "property_query_text": property_query_text,
        "floor_plan_query_text": floor_plan_query_text
    }


# Test function
async def test_embeddings():
    """Test embedding generation"""
    
    print("\n" + "="*60)
    print("🧪 TESTING EMBEDDING GENERATION")
    print("="*60)
    
    # Test 1: Simple property query
    print("\n📊 Test 1: Simple property query")
    result = await generate_embeddings(
        property_query_text="2 bedroom apartment in Dubai Marina"
    )
    print(f"   Embedding dimensions: {len(result['property_embedding'])}")
    print(f"   First 5 values: {result['property_embedding'][:5]}")
    
    # Test 2: Property + Floor plan
    print("\n📊 Test 2: Property + Floor plan query")
    result = await generate_embeddings(
        property_query_text="3 bedroom villa with pool",
        floor_plan_query_text="open kitchen corner unit with balcony"
    )
    print(f"   Property embedding: {len(result['property_embedding'])} dimensions")
    print(f"   Floor plan embedding: {len(result['floor_plan_embedding'])} dimensions")
    
    # Test 3: Build query texts from search params
    print("\n📊 Test 3: Build query texts from search params")
    search_params = {
        "bedrooms": 2,
        "property_type": "Apartment",
        "location": "Dubai Marina",
        "corner_unit": True,
        "kitchen_type": "Open Kitchen"
    }
    
    query_texts = build_query_texts(search_params, has_visual_criteria=True)
    print(f"   Built property query: '{query_texts['property_query_text']}'")
    print(f"   Built floor plan query: '{query_texts['floor_plan_query_text']}'")
    
    # Generate embeddings for these
    result = await generate_embeddings(
        property_query_text=query_texts["property_query_text"],
        floor_plan_query_text=query_texts["floor_plan_query_text"]
    )
    
    print(f"\n✅ Successfully generated embeddings!")
    
    print("\n" + "="*60)
    print("✅ EMBEDDING TESTS COMPLETE")
    print("="*60 + "\n")


if __name__ == "__main__":
    import asyncio
    asyncio.run(test_embeddings())