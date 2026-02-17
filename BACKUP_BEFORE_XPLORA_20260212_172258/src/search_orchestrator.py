"""
Search Orchestrator - Main search workflow with context management
Handles semantic search, floor plans, and conversational follow-ups
"""

from typing import Dict, Any, List, Optional
from nodes.intent_parser import parse_intent, parse_intent_with_context, SearchState
from nodes.health_checker import run_health_check
from nodes.embeddings import generate_embeddings, build_query_texts
from nodes.qdrant_search import search_qdrant_properties, search_qdrant_floor_plans
from database import search_properties_db
import sys
import os

# Add context manager
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from context_manager import context_manager
from floor_plans import search_floor_plans_by_slugs, search_floor_plans_by_features

from config.settings import settings
import time


async def orchestrate_search(
    text: str,
    session_id: str,
    user_location: Optional[Dict[str, float]] = None,
    conversation_history: List[Dict[str, str]] = None
) -> Dict[str, Any]:
    """
    Main search orchestration function with context management
    
    Workflow:
    1. Load conversation context from database
    2. Parse intent (context-aware if follow-up)
    3. Generate embeddings (if needed)
    4. Search Qdrant (properties + floor plans)
    5. Query database (hybrid: Qdrant IDs + SQL filters)
    6. Save conversation state
    7. Return results
    """
    
    start_time = time.time()
    
    print("\n" + "="*60)
    print("🚀 SEARCH ORCHESTRATION (CONTEXT-AWARE)")
    print("="*60)
    
    # Initialize state
    state: SearchState = {
        "text": text,
        "session_id": session_id,
        "user_location": user_location,
        "conversation_history": conversation_history or [],
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S")
    }
    
    # ═══════════════════════════════════════════════════════════
    # STEP 0: Load Conversation Context
    # ═══════════════════════════════════════════════════════════
    
    print("\n📚 Step 0: Loading Conversation Context")
    
    try:
        # Get full context from database
        context = await context_manager.get_full_context(session_id)
        
        print(f"   Previous messages: {len(context.get('conversation_history', []))}")
        print(f"   Has search history: {context.get('has_history', False)}")
        
        if context.get('last_search_params'):
            print(f"   Last search params: {context['last_search_params']}")
        if context.get('last_result_count'):
            print(f"   Last result count: {context['last_result_count']}")
        
        # Save current user message to database
        await context_manager.save_message(
            session_id=session_id,
            message_type="human",
            message=text,
            metadata={"user_location": user_location}
        )
        
    except Exception as e:
        print(f"⚠️ Failed to load context: {e}")
        context = {"has_history": False}
    
    # ═══════════════════════════════════════════════════════════
    # STEP 1: Health Check
    # ═══════════════════════════════════════════════════════════
    
    print("\n📊 Step 1: Health Check")
    health_result = await run_health_check()
    state["service_health"] = health_result["service_health"]
    state["capabilities"] = health_result["capabilities"]
    state["operation_mode"] = health_result["operation_mode"]
    
    # ═══════════════════════════════════════════════════════════
    # STEP 2: Parse Intent (Context-Aware)
    # ═══════════════════════════════════════════════════════════
    
    print("\n📊 Step 2: Intent Parsing (Context-Aware)")
    
    if context.get("has_history"):
        # Use context-aware parser for follow-ups
        state = await parse_intent_with_context(
            state, 
            settings.openai_api_key,
            context
        )
    else:
        # Use regular parser for first query
        state = await parse_intent(state, settings.openai_api_key)
    
    # ═══════════════════════════════════════════════════════════
    # STEP 3: Route Based on Intent
    # ═══════════════════════════════════════════════════════════
    
    # Handle property reference queries (view details)
    if state.get("intent") == "view_details":
        print("\n📊 Step 3: Routing to Property Details")
        return await _handle_property_details(state, context, time.time() - start_time)
    
    # Handle questions (RAG)
    if state.get("route_to_rag") or state.get("intent") == "question":
        print("\n📊 Step 3: Routing to RAG (Question)")
        return _build_rag_response(state, time.time() - start_time)
    
    # ═══════════════════════════════════════════════════════════
    # STEP 4: Build Query Texts
    # ═══════════════════════════════════════════════════════════
    
    print("\n📊 Step 3: Building Query Texts")
    search_params = state.get("search_params", {})
    has_visual = state.get("has_visual_criteria", False)
    
    query_texts = build_query_texts(search_params, has_visual)
    
    # ═══════════════════════════════════════════════════════════
    # STEP 5: Generate Embeddings
    # ═══════════════════════════════════════════════════════════
    
    print("\n📊 Step 4: Generating Embeddings")
    embeddings = await generate_embeddings(
        property_query_text=query_texts["property_query_text"],
        floor_plan_query_text=query_texts["floor_plan_query_text"],
        openai_api_key=settings.openai_api_key
    )
    
    # ═══════════════════════════════════════════════════════════
    # STEP 6: Qdrant Property Search
    # ═══════════════════════════════════════════════════════════
    
    qdrant_property_ids = []
    qdrant_project_slugs = []
    
    if embeddings["property_embedding"]:
        print("\n📊 Step 5: Qdrant Property Search")
        qdrant_matches = await search_qdrant_properties(
            embedding=embeddings["property_embedding"],
            limit=100,
            score_threshold=0.3
        )
        qdrant_property_ids = [m["property_id"] for m in qdrant_matches]
    
    # ═══════════════════════════════════════════════════════════
    # STEP 7: Qdrant Floor Plan Search
    # ═══════════════════════════════════════════════════════════
    
    if embeddings["floor_plan_embedding"]:
        print("\n📊 Step 6: Qdrant Floor Plan Search")
        floor_plan_matches = await search_qdrant_floor_plans(
            embedding=embeddings["floor_plan_embedding"],
            limit=50,
            score_threshold=0.3
        )
        qdrant_project_slugs = [m["project_slug"] for m in floor_plan_matches]
    
    # ═══════════════════════════════════════════════════════════
    # STEP 8: Database Property Search
    # ═══════════════════════════════════════════════════════════
    
    print("\n📊 Step 7: Database Property Search")
    
    if qdrant_property_ids:
        # Use Qdrant property IDs to filter database query
        properties = await _get_properties_by_qdrant_ids(
            qdrant_property_ids=qdrant_property_ids,
            search_params=search_params
        )
        search_method = "semantic_qdrant"
    else:
        # Fallback to direct database search
        print("   ⚠️ No Qdrant results, falling back to direct SQL")
        properties = await _get_real_properties(search_params, has_visual)
        search_method = "direct_sql"
    
    # ═══════════════════════════════════════════════════════════
    # STEP 9: Floor Plan Database Search
    # ═══════════════════════════════════════════════════════════
    
    print("\n📊 Step 8: Floor Plan Database Search")
    floor_plans = []
    
    if qdrant_project_slugs and has_visual:
        # Search by Qdrant project slugs
        print(f"   Searching {len(qdrant_project_slugs)} projects from Qdrant")
        floor_plans = await search_floor_plans_by_slugs(
            project_slugs=qdrant_project_slugs,
            bedrooms=search_params.get("bedrooms"),
            limit=20
        )
        floor_plan_method = "qdrant_semantic"
    elif has_visual:
        # Fallback: Search by features
        print(f"   Searching by visual features")
        floor_plans = await search_floor_plans_by_features(
            has_open_kitchen=search_params.get("kitchen_type") == "Open Kitchen" or search_params.get("hasOpenKitchen"),
            has_balcony=search_params.get("balcony_access") or search_params.get("hasBalcony"),
            is_corner_unit=search_params.get("corner_unit"),
            bedrooms=search_params.get("bedrooms"),
            limit=20
        )
        floor_plan_method = "feature_based"
    else:
        print(f"   No visual criteria - skipping floor plan search")
        floor_plan_method = "none"
    
    # ═══════════════════════════════════════════════════════════
    # STEP 10: Save Conversation State
    # ═══════════════════════════════════════════════════════════
    
    elapsed_time = time.time() - start_time
    
    try:
        # Save AI response to chat history
        response_message = f"Found {len(properties)} properties"
        if floor_plans:
            response_message += f" and {len(floor_plans)} floor plans"
        
        await context_manager.save_message(
            session_id=session_id,
            message_type="ai",
            message=response_message,
            metadata={
                "result_count": len(properties),
                "floor_plans_count": len(floor_plans),
                "search_method": search_method,
                "processing_time": elapsed_time
            }
        )
        
        # Save search state for next query
        await context_manager.save_search_state(
            session_id=session_id,
            search_params=search_params,
            results=properties
        )
        
        print(f"\n💾 Saved conversation state")
        
    except Exception as e:
        print(f"⚠️ Failed to save conversation state: {e}")
    
    # ═══════════════════════════════════════════════════════════
    # STEP 11: Build Response
    # ═══════════════════════════════════════════════════════════
    
    print(f"\n✅ Search completed in {elapsed_time:.2f}s")
    print(f"   Properties found: {len(properties)}")
    print(f"   Floor plans found: {len(floor_plans)}")
    print(f"   Property search method: {search_method}")
    print(f"   Floor plan search method: {floor_plan_method}")
    print("="*60 + "\n")
    
    return {
        "message": f"Found {len(properties)} properties matching your criteria" if properties else "No properties found matching your criteria",
        "intent": state.get("intent"),
        "has_results": len(properties) > 0,
        "result_count": len(properties),
        "properties": properties,
        "floor_plan_images": floor_plans,
        "metadata": {
            "search_params": search_params,
            "has_visual_criteria": has_visual,
            "operation_mode": state.get("operation_mode"),
            "processing_time_seconds": round(elapsed_time, 2),
            "session_id": session_id,
            "search_method": search_method,
            "floor_plan_search_method": floor_plan_method,
            "qdrant_property_matches": len(qdrant_property_ids),
            "qdrant_floor_plan_matches": len(qdrant_project_slugs),
            "floor_plans_returned": len(floor_plans),
            "is_followup": state.get("is_followup", False),
            "has_conversation_history": context.get("has_history", False)
        }
    }


# ═══════════════════════════════════════════════════════════
# HELPER FUNCTIONS
# ═══════════════════════════════════════════════════════════

async def _handle_property_details(
    state: SearchState,
    context: Dict[str, Any],
    elapsed_time: float
) -> Dict[str, Any]:
    """
    Handle property detail requests
    E.g., "show me floor plans for the first one"
    """
    
    property_ref = state.get("property_reference")
    last_results = context.get("last_results", [])
    
    if not property_ref or not last_results:
        return {
            "message": "I don't have any previous search results to reference. Please search for properties first.",
            "intent": "view_details",
            "has_results": False,
            "result_count": 0,
            "properties": [],
            "floor_plans": floor_plans,
            "floor_plan_images": [],
            "metadata": {
                "processing_time_seconds": elapsed_time,
                "session_id": state["session_id"],
                "error": "no_previous_results"
            }
        }
    
    # Get referenced property
    if "index" in property_ref:
        index = property_ref["index"] - 1  # Convert to 0-indexed
        if 0 <= index < len(last_results):
            property_id = last_results[index]["id"]
            property_name = last_results[index]["name"]
            
            # TODO: Fetch detailed property info and floor plans
            # For now, return basic info
            
            return {
                "message": f"Here are details for {property_name}",
                "intent": "view_details",
                "has_results": True,
                "result_count": 1,
                "properties": [last_results[index]],
                "floor_plan_images": [],  # TODO: Fetch floor plans for this property
                "metadata": {
                    "processing_time_seconds": elapsed_time,
                    "session_id": state["session_id"],
                    "property_reference": property_ref
                }
            }
    
    return {
        "message": "I couldn't find that property in the previous results.",
        "intent": "view_details",
        "has_results": False,
        "result_count": 0,
        "properties": [],
        "floor_plan_images": [],
        "metadata": {
            "processing_time_seconds": elapsed_time,
            "session_id": state["session_id"],
            "error": "property_not_found"
        }
    }


def _build_rag_response(state: SearchState, elapsed_time: float) -> Dict[str, Any]:
    """Build response for RAG/question queries"""
    
    return {
        "message": "I understand you have a question. Currently, I can help you search for properties. RAG integration is coming soon!",
        "intent": "question",
        "has_results": False,
        "result_count": 0,
        "properties": [],
        "floor_plan_images": [],
        "metadata": {
            "search_params": {},
            "has_visual_criteria": False,
            "operation_mode": state.get("operation_mode"),
            "processing_time_seconds": round(elapsed_time, 2),
            "session_id": state["session_id"],
            "search_method": None,
            "floor_plan_search_method": None,
            "qdrant_property_matches": 0,
            "qdrant_floor_plan_matches": 0
        }
    }


async def _get_properties_by_qdrant_ids(
    qdrant_property_ids: List[str],
    search_params: Dict[str, Any]
) -> List[Dict[str, Any]]:
    """
    Get properties from database filtered by Qdrant property IDs
    This combines semantic search (Qdrant) with structured filters (SQL)
    """
    
    print(f"\n🔍 Fetching properties by Qdrant IDs...")
    print(f"   Qdrant IDs: {len(qdrant_property_ids)}")
    print(f"   Sample IDs: {qdrant_property_ids[:5]}")
    print(f"   Additional filters: {search_params}")
    
    try:
        from database import db_manager
        
        if not db_manager.pool:
            await db_manager.connect()
        
        # Build WHERE clause with Qdrant IDs + additional filters
        where_conditions = []
        query_params = []
        param_count = 1
        
        # Primary filter: Property IDs from Qdrant
        placeholders = ",".join([f"${i}" for i in range(1, len(qdrant_property_ids) + 1)])
        where_conditions.append(f'p."Property_ID" = ANY(ARRAY[{placeholders}]::text[])')
        query_params.extend(qdrant_property_ids)
        param_count += len(qdrant_property_ids)
        
        # Additional filters from search_params
        # ONLY apply filters that are very specific (price, transaction_type)
        # Do NOT apply bedroom/bathroom filters as Qdrant already ranked by similarity
        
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
        
        if search_params.get("transaction_type"):
            where_conditions.append(f'p."Transaction_Type" = ${param_count}')
            query_params.append(search_params["transaction_type"])
            param_count += 1
            print(f"   ✅ Filter: transaction_type = {search_params['transaction_type']}")
        
        # NOTE: We do NOT filter by bedrooms/location here because:
        # - Qdrant already ranked properties by semantic similarity
        # - Filtering would eliminate semantically relevant results
        # - Better to return Qdrant's ranking and let user filter on frontend
        
        where_clause = " AND ".join(where_conditions)
        
        # Build query - maintain Qdrant ranking order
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
        ORDER BY ARRAY_POSITION(ARRAY[{placeholders}]::text[], p."Property_ID")
        """
        
        print(f"📊 Executing hybrid query (Qdrant + SQL filters)...")
        
        async with db_manager.pool.acquire() as conn:
            rows = await conn.fetch(query, *query_params)
        
        # Convert to list of dicts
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
                "latitude": row["Latitude"],
                "longitude": row["Longitude"],
                "Features": row["Features"],
                "is_binghatti": row["is_binghatti"]
            })
        
        print(f"✅ Found {len(properties)} properties")
        
        return properties
        
    except Exception as e:
        print(f"❌ Hybrid search failed: {e}")
        import traceback
        traceback.print_exc()
        return []


async def _get_real_properties(
    search_params: Dict[str, Any],
    has_visual: bool
) -> List[Dict[str, Any]]:
    """
    Direct database search (fallback when Qdrant returns no results)
    """
    
    print(f"\n🔍 Direct database search...")
    print(f"   Params: {search_params}")
    print(f"   Visual search: {has_visual}")
    
    try:
        properties = await search_properties_db(search_params, has_visual)
        print(f"✅ Database returned {len(properties)} properties")
        return properties
    except Exception as e:
        print(f"❌ Database search failed: {e}")
        return []


# ═══════════════════════════════════════════════════════════
# TEST FUNCTION
# ═══════════════════════════════════════════════════════════

async def test_search():
    """Test the search orchestrator with context"""
    
    test_cases = [
        {
            "text": "2 bedroom apartment in Dubai Marina",
            "session_id": "context-test-001",
            "user_location": None
        },
        {
            "text": "show me cheaper options",  # Follow-up
            "session_id": "context-test-001"  # Same session
        },
        {
            "text": "what about 3 bedrooms instead?",  # Another follow-up
            "session_id": "context-test-001"
        },
        {
            "text": "corner unit with balcony",
            "session_id": "context-test-002",  # New session
        }
    ]
    
    for i, test in enumerate(test_cases):
        print(f"\n{'='*60}")
        print(f"TEST CASE {i+1}: {test['text']}")
        print(f"Session: {test['session_id']}")
        print(f"{'='*60}")
        
        result = await orchestrate_search(**test)
        
        print("\n📦 RESULT:")
        print(f"   Message: {result['message']}")
        print(f"   Intent: {result['intent']}")
        print(f"   Is followup: {result['metadata'].get('is_followup', False)}")
        print(f"   Has history: {result['metadata'].get('has_conversation_history', False)}")
        print(f"   Properties: {result['result_count']}")
        print(f"   Floor plans: {result['metadata'].get('floor_plans_returned')}")
        print(f"   Search method: {result['metadata'].get('search_method')}")
        
        if result['properties']:
            print(f"   First property: {result['properties'][0]['Building_Name']}")
        
        print()
        
        # Small delay between tests
        import asyncio
        await asyncio.sleep(1)


if __name__ == "__main__":
    import asyncio
    asyncio.run(test_search())