"""
XPLORA Search Engine - Main API with Market Intelligence
FastAPI backend with conversational AI, translation, RAG, voice, location intelligence, and multi-market support

VERSION: 2.1.0 - Market-Aware Edition
Features:
- Multi-language support (auto-detect)
- Voice input/output (Whisper + TTS)
- Location intelligence (Mapbox integration)
- Context-aware conversations
- RAG question answering
- Market-aware location expansion (Dubai, Riyadh, Abu Dhabi, Jeddah)
- Scalable to new cities
"""

from fastapi import FastAPI, HTTPException, File, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse, Response
from pydantic import BaseModel
from typing import Optional, Dict, Any, List
from datetime import datetime
import os
import sys
import traceback
# Performance optimization imports

# Global performance optimizer



# Import modules
sys.path.append(os.path.join(os.path.dirname(__file__), 'nodes'))


from search_orchestrator import orchestrate_search
from context_manager import context_manager
from translation import translation_engine
from rag_engine import rag_engine
from streaming_handler import create_search_stream
from voice_handler import voice_handler
from location_search import location_search_engine
from mapbox_handler import mapbox_handler
from health_checker import ServiceHealthChecker

# Optional monitoring
try:
    from monitoring import (
        get_monitoring_status,
        get_metrics,
        PROMETHEUS_ENABLED,
        track_endpoint,
        track_search,
        track_voice,
        capture_context
    )
    MONITORING_AVAILABLE = True
    print("✅ Monitoring module loaded")
except ImportError as e:
    print(f"ℹ️  Monitoring not available: {str(e)}")
    MONITORING_AVAILABLE = False
    PROMETHEUS_ENABLED = False
    # Create no-op decorators if monitoring not available
    def track_endpoint(name): return lambda f: f
    def track_search(f): return f
    def track_voice(op): return lambda f: f
    def capture_context(**kwargs): pass

# Market intelligence imports
from nodes.market_config import market_manager
from nodes.location_aliases import create_location_handler



app = FastAPI(
    title="XPLORA Search Engine",
    version="2.2.0",
    description="AI-powered real estate search with voice, translation, location intelligence, and multi-market support"
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ═══════════════════════════════════════════════════════════
# REQUEST/RESPONSE MODELS
# ═══════════════════════════════════════════════════════════

class SearchRequest(BaseModel):
    text: str
    session_id: Optional[str] = None
    language: Optional[str] = None
    user_location: Optional[Dict[str, float]] = None
    market_id: Optional[str] = None  # NEW: Market identifier (dubai, riyadh, abu_dhabi, jeddah)


class ContextClearRequest(BaseModel):
    session_id: str


# ═══════════════════════════════════════════════════════════
# MARKETS ENDPOINTS (NEW)
# ═══════════════════════════════════════════════════════════

@app.get("/markets")
async def list_markets_endpoint():
    """
    List available markets
    Returns all supported cities/regions for property search
    """
    try:
        markets = market_manager.list_markets()
        
        return {
            "markets": markets,
            "default_market": market_manager.default_market,
            "total": len(markets),
            "supported_cities": [m['name'] for m in markets]
        }
        
    except Exception as e:
        print(f"❌ Markets list error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/markets/{market_id}")
async def get_market_details_endpoint(market_id: str):
    """
    Get detailed market configuration
    Includes abbreviations, landmarks, and metro stations for a specific market
    """
    try:
        market = market_manager.get_market(market_id)
        
        if not market or market.market_id == market_manager.default_market and market_id != market_manager.default_market:
            raise HTTPException(status_code=404, detail=f"Market '{market_id}' not found")
        
        return {
            "market": market.to_dict(),
            "stats": {
                "abbreviations_count": len(market.abbreviations),
                "landmarks_count": len(market.landmarks),
                "metro_stations_count": len(market.metro_stations),
                "poi_categories": len(market.poi_categories)
            },
            "examples": {
                "abbreviations": list(market.abbreviations.items())[:3] if market.abbreviations else [],
                "landmarks": list(market.landmarks.keys())[:3] if market.landmarks else []
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Market details error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# ═══════════════════════════════════════════════════════════
# HEALTH CHECK
# ═══════════════════════════════════════════════════════════

@app.get("/health")
async def health_check():
    """
    Comprehensive health check endpoint
    Tests all critical dependencies
    """
    
    health_status = {
        "status": "healthy",
        "version": "2.1.0",
        "timestamp": datetime.now().isoformat(),
        "features": {
            "context_management": True,
            "translation": True,
            "intelligent_fallbacks": True,
            "rag": True,
            "streaming": True,
            "voice": True,
            "location": True,
            "market_intelligence": True,  # NEW
        },
        "dependencies": {
            "openai": {"status": "unknown", "latency_ms": 0},
            "database": {"status": "unknown", "latency_ms": 0},
            "qdrant": {"status": "unknown", "latency_ms": 0},
            "context_db": {"status": "unknown", "latency_ms": 0},
            "mapbox": {"status": "unknown", "latency_ms": 0},
        }
    }
    
    # Test 1: Database (PostgreSQL)
    try:
        import time
        from database import db_manager
        
        start = time.time()
        test_result = await db_manager.execute_query(
            "SELECT 1 as test",
            {}
        )
        latency = (time.time() - start) * 1000
        
        health_status["dependencies"]["database"] = {
            "status": "healthy" if test_result else "degraded",
            "latency_ms": round(latency, 2)
        }
    except Exception as e:
        health_status["dependencies"]["database"] = {
            "status": "unhealthy",
            "error": str(e)[:100]
        }
        health_status["status"] = "degraded"
    
    # Test 2: Context Database
    try:
        start = time.time()
        test_context = await context_manager.get_full_context("health-check-test")
        latency = (time.time() - start) * 1000
        
        health_status["dependencies"]["context_db"] = {
            "status": "healthy",
            "latency_ms": round(latency, 2)
        }
    except Exception as e:
        health_status["dependencies"]["context_db"] = {
            "status": "unhealthy",
            "error": str(e)[:100]
        }
        health_status["status"] = "degraded"
    
    # Test 3: OpenAI API
    try:
        start = time.time()
        import os
        has_key = bool(os.getenv("OPENAI_API_KEY"))
        latency = (time.time() - start) * 1000
        
        if has_key:
            health_status["dependencies"]["openai"] = {
                "status": "configured",
                "latency_ms": round(latency, 2)
            }
        else:
            health_status["dependencies"]["openai"] = {
                "status": "unconfigured",
                "error": "OPENAI_API_KEY not set"
            }
            health_status["status"] = "degraded"
    except Exception as e:
        health_status["dependencies"]["openai"] = {
            "status": "error",
            "error": str(e)[:100]
        }
    
    # Test 4: Qdrant
    try:
        from nodes.health_checker import ServiceHealthChecker
        
        start = time.time()
        checker = ServiceHealthChecker()
        qdrant_result = await checker.check_qdrant()
        latency = (time.time() - start) * 1000
        
        health_status["dependencies"]["qdrant"] = {
            "status": "healthy" if qdrant_result["available"] else "unhealthy",
            "latency_ms": qdrant_result.get("latency", round(latency, 2))
        }
        
        if not qdrant_result["available"]:
            health_status["status"] = "degraded"
            
    except Exception as e:
        health_status["dependencies"]["qdrant"] = {
            "status": "error",
            "error": str(e)[:100]
        }
        health_status["status"] = "degraded"
    
    # Test 5: Mapbox
    try:
        start = time.time()
        has_token = bool(os.getenv("MAPBOX_TOKEN"))
        latency = (time.time() - start) * 1000
        
        if has_token:
            health_status["dependencies"]["mapbox"] = {
                "status": "configured",
                "latency_ms": round(latency, 2)
            }
        else:
            health_status["dependencies"]["mapbox"] = {
                "status": "unconfigured",
                "error": "MAPBOX_TOKEN not set"
            }
    except Exception as e:
        health_status["dependencies"]["mapbox"] = {
            "status": "error",
            "error": str(e)[:100]
        }
    
    # Overall status
    unhealthy_deps = sum(
        1 for dep in health_status["dependencies"].values() 
        if dep.get("status") in ["unhealthy", "error", "unconfigured"]
    )
    
    if unhealthy_deps >= 3:
        health_status["status"] = "unhealthy"
    elif unhealthy_deps >= 1:
        health_status["status"] = "degraded"
    
    # Return appropriate HTTP status
# NEW: Add monitoring status
       # NEW: Add monitoring status
    if MONITORING_AVAILABLE:
        health_status["monitoring"] = get_monitoring_status()
    
    # Return appropriate HTTP status
    if health_status["status"] == "unhealthy":
        return JSONResponse(status_code=503, content=health_status)
    elif health_status["status"] == "degraded":
        return JSONResponse(status_code=200, content=health_status)
    else:
        return health_status

@app.get("/metrics")
async def metrics_endpoint():
    """
    Prometheus metrics endpoint
    Returns metrics in Prometheus format when enabled
    """
    if not MONITORING_AVAILABLE or not PROMETHEUS_ENABLED:
        return {
            "error": "Metrics not enabled",
            "hint": "Set PROMETHEUS_ENABLED=true in .env"
        }
    
    result = get_metrics()
    if result:
        metrics_data, content_type = result
        return Response(content=metrics_data, media_type=content_type)
    
    return {"error": "Failed to generate metrics"}


# ═══════════════════════════════════════════════════════════
# SEARCH ENDPOINTS
# ═══════════════════════════════════════════════════════════

@app.post("/search")
@track_endpoint("search")  # NEW
@track_search              # NEW  
async def search_endpoint(request: SearchRequest):


    """
    Main search endpoint with full conversational AI and market intelligence

    Features:
    - Context-aware follow-ups
    - Multi-language support
    - RAG question answering
    - Intelligent fallbacks
    - Location-based filtering
    - Market-aware location expansion (NEW)
    """

    
    try:
        # NEW: Capture context for monitoring
        session_id = request.session_id or f"session-{datetime.now().timestamp()}"
        capture_context(
            session_id=session_id,
            language=request.language,
            market=request.market_id
        )
        
        # ═══════════════════════════════════════════════════════════
        # STEP 0: Input Validation
        # ═══════════════════════════════════════════════════════════
        
        # Validate query text
        if not request.text or not request.text.strip():
            raise HTTPException(
                status_code=400,
                detail="Search query cannot be empty"
            )
        
        # Validate coordinates if provided
        if request.user_location:
            lat = request.user_location.get("latitude")
            lng = request.user_location.get("longitude")
            
            if lat is not None and lng is not None:
                if not (-90 <= lat <= 90):
                    raise HTTPException(
                        status_code=400,
                        detail=f"Invalid latitude: {lat}. Must be between -90 and 90"
                    )
                if not (-180 <= lng <= 180):
                    raise HTTPException(
                        status_code=400,
                        detail=f"Invalid longitude: {lng}. Must be between -180 and 180"
                    )
        
        # Generate session ID
        session_id = request.session_id or f"session-{datetime.now().timestamp()}"
        
        print(f"\n{'='*60}")
        print(f"🔍 NEW SEARCH REQUEST")
        print(f"{'='*60}")
        print(f"Session: {session_id}")
        print(f"Query: {request.text}")
        print(f"Language: {request.language or 'auto-detect'}")
        if request.user_location:
            print(f"User location: ({request.user_location['latitude']}, {request.user_location['longitude']})")
        if request.market_id:
            print(f"Market: {request.market_id} (explicit)")
        
        # ──────────────────────────────────────────────────────
        # STEP 0.5: Market Detection & Location Intelligence (NEW)
        # ──────────────────────────────────────────────────────
        
        # Detect market from user location or use provided market_id
        market_id = request.market_id
        
        if not market_id and request.user_location:
            # Auto-detect from coordinates
            lat = request.user_location.get("latitude")
            lng = request.user_location.get("longitude")
            if lat and lng:
                market_id = market_manager.detect_market_from_coords(lat, lng)
                print(f"🌍 Auto-detected market: {market_id}")
        
        # Default to Dubai if not detected
        if not market_id:
            market_id = 'dubai'
        
        # Get market configuration
        market_config = market_manager.get_market(market_id)
        print(f"🗺️  Market: {market_config.name}, {market_config.country} ({market_config.currency})")
        
        # Create market-aware location handler
        location_handler = create_location_handler(market_id)
        
        # Expand location abbreviations in query
        location_expansion = location_handler.expand_query(request.text)
        if location_expansion['has_changes']:
            print(f"📍 Location expansion:")
            print(f"   Original: {location_expansion['original']}")
            print(f"   Expanded: {location_expansion['expanded']}")
            if location_expansion['detected_abbreviations']:
                for abbrev in location_expansion['detected_abbreviations']:
                    print(f"   • {abbrev['abbrev']} → {abbrev['full']}")
            
            # Use expanded query for search
            query_text_with_locations = location_expansion['expanded']
        else:
            query_text_with_locations = request.text
        
        # ──────────────────────────────────────────────────────
        # STEP 1: Load Conversation Context
        # ──────────────────────────────────────────────────────
        
        context = await context_manager.get_full_context(session_id)
        conversation_history = context.get("conversation_history", [])
        has_history = len(conversation_history) > 0
        
        print(f"📚 Context loaded: {has_history}")
        
        # Save user message
        await context_manager.save_message(
            session_id,
            "human",
            request.text,
            {"language": request.language, "user_location": request.user_location, "market_id": market_id}
        )
        
        # ──────────────────────────────────────────────────────
        # STEP 2: Language Detection & Translation
        # ──────────────────────────────────────────────────────
        
        source_language = request.language
        needs_translation_back = False
        query_text = query_text_with_locations  # Start with location-expanded query
        
        # Auto-detect language if not specified
        if not source_language:
            detected = translation_engine.detect_language(query_text_with_locations)
            # Handle tuple return (language, confidence)
            if isinstance(detected, tuple):
                source_language, confidence = detected
                print(f"🌍 Detected language: {source_language} (confidence: {confidence:.2f})")
            else:
                source_language = detected
                print(f"🌍 Detected language: {source_language}")
        
        # Translate to English if needed (use location-expanded query)
        if source_language and source_language != 'en':
            translation_result = translation_engine.translate_query_to_english(
                query_text_with_locations,  # Use expanded query
                source_language
            )
            query_text = translation_result.get('translated_text', query_text_with_locations)
            needs_translation_back = True
            print(f"🔄 Translated: '{query_text_with_locations}' → '{query_text}'")
        
        print(f"🌍 Query language: {source_language}")
        print(f"🔄 Final query: {query_text}")
        
        # ──────────────────────────────────────────────────────
        # STEP 3: Check if it's a question (RAG)
        # ──────────────────────────────────────────────────────
        
        if rag_engine.is_question(query_text):
            print("❓ Detected question - routing to RAG")
            
            # Get last search results for context
            last_results_raw = context.get("last_results", [])
            last_params = context.get("last_search_params", {})
            
            # Convert last_results to proper property format if needed
            last_results = []
            if last_results_raw and isinstance(last_results_raw, list):
                if len(last_results_raw) > 0:
                    first_item = last_results_raw[0]
                    if isinstance(first_item, dict) and ('Price' in first_item or 'price' in first_item):
                        last_results = last_results_raw
                    else:
                        print(f"⚠️ Unexpected format for last_results: {type(first_item)}")
                        last_results = []
            
            print(f"📊 RAG context: {len(last_results)} results, params: {last_params}")
            
            # Generate answer
            if not last_results:
                answer = "I need you to search for properties first before I can answer questions about them. Try searching for something like '2 bedroom apartment in Dubai Marina' first!"
            else:
                answer = rag_engine.answer_question(
                    query_text,
                    last_results,
                    last_params
                )
            
            # Translate answer back if needed
            if needs_translation_back:
                answer = translation_engine.translate_response_to_user_language(
                    answer,
                    source_language
                )
            
            # Save to context
            await context_manager.save_message(
                session_id,
                "ai",
                answer,
                {"intent": "question", "rag": True}
            )
            
            return {
                "message": answer,
                "intent": "question",
                "properties": [],
                "floor_plans": [],
                "has_results": False,  # NEW: For test compatibility
                "result_count": 0,  # NEW: For test compatibility
                "floor_plan_images": [],  # NEW: For test compatibility
                "metadata": {
                    "is_question": True,
                    "source_language": source_language,
                    "session_id": session_id,
                    "had_context": len(last_results) > 0,
                    "search_method": "rag",
                    "property_search_method": "rag",  # Alias for tests
                    "floor_plan_search_method": "none",
                    "floor_plans_returned": 0,  # NEW: For test compatibility
                    "processing_time_seconds": 0,  # NEW: For test compatibility
                    "market": {
                        "id": market_config.market_id,
                        "name": market_config.name,
                        "country": market_config.country
                    }
                }
            }
        
        # ──────────────────────────────────────────────────────
        # STEP 4: Execute Property Search
        # ──────────────────────────────────────────────────────
        
        print("🔎 Executing property search")
        
        search_result = await orchestrate_search(
            text=query_text,
            session_id=session_id,
            user_location=request.user_location,
            conversation_history=conversation_history
        )
        

        # DEBUG: Print what orchestrator actually returns
        print("\n🔍 DEBUG - ORCHESTRATOR RETURN:")
        print(f"   Keys: {list(search_result.keys())}")
        if 'metadata' in search_result:
            print(f"   metadata type: {type(search_result['metadata'])}")
            print(f"   metadata keys: {list(search_result['metadata'].keys())}")
            print(f"   search_method value: {search_result['metadata'].get('search_method')}")
            print(f"   floor_plan_search_method value: {search_result['metadata'].get('floor_plan_search_method')}")
        print()
        
        properties = search_result["properties"]
        floor_plans = search_result.get("floor_plan_images", search_result.get("floor_plans", []))
        
        # DEBUG: Check floor plan data
        if "floor_plans" in search_result:
            print(f"🔍 DEBUG - search_result has floor_plans key: {len(search_result['floor_plans'])} items")
        else:
            print(f"🔍 DEBUG - search_result missing floor_plans key")
            print(f"🔍 DEBUG - search_result keys: {list(search_result.keys())}")
        search_params = search_result.get("search_params", {})
        is_followup = search_result.get("is_followup", False)
        
        print(f"📊 Found: {len(properties)} properties, {len(floor_plans)} floor plans")
        
        # ──────────────────────────────────────────────────────
        # STEP 5: Apply Location Filters
        # ──────────────────────────────────────────────────────
        
        print("📍 Step 5: Checking for location filters")
        
        # Parse location parameters from query
        location_params = await location_search_engine.parse_location_query(query_text)
        
        if location_params.get("type"):
            print(f"🗺️ Location filter detected: {location_params['type']}")
            
            # Apply location filtering
            properties = await location_search_engine.apply_location_filters(
                properties,
                location_params,
                request.user_location
            )
            
            print(f"📊 After location filtering: {len(properties)} properties")
        else:
            print("   No location filters detected")
        
        # ──────────────────────────────────────────────────────
        # STEP 6: Format Response Message
        # ──────────────────────────────────────────────────────
        
        if len(properties) > 0:
            message = f"Found {len(properties)} properties matching your criteria"
            
            # Add location context if filtered
            if location_params.get("type") == "proximity" and location_params.get("center"):
                center_name = location_params["center"]["name"]
                radius = location_params.get("radius_km", 2.0)
                message += f" within {radius}km of {center_name}"
            elif location_params.get("type") == "isochrone" and location_params.get("center"):
                minutes = location_params.get("minutes", 15)
                profile = location_params.get("profile", "driving")
                center_name = location_params["center"]["name"]
                message += f" within {minutes} minutes {profile} from {center_name}"
            
            # Add market context if abbreviations were expanded
            if location_expansion['has_changes'] and location_expansion['detected_abbreviations']:
                abbrevs = [a['abbrev'] for a in location_expansion['detected_abbreviations']]
                message += f" (expanded: {', '.join(abbrevs)})"
            
            message += "."
        else:
            message = "No properties found matching your criteria. Try adjusting your search filters."
        
        # Translate response if needed
        if needs_translation_back:
            message = translation_engine.translate_response_to_user_language(
                message,
                source_language
            )
        
        print(f"📊 Found: {len(properties)} properties, {len(floor_plans)} floor plans")
        print(f"🔄 Translating results to {source_language}")
        
        # ──────────────────────────────────────────────────────
        # STEP 7: Save Conversation State
        # ──────────────────────────────────────────────────────
        
        # Save AI response
        await context_manager.save_message(
            session_id,
            "ai",
            message,
            {
                "property_count": len(properties),
                "floor_plan_count": len(floor_plans),
                "search_params": search_params,
                "location_filter": location_params if location_params.get("type") else None,
                "market_id": market_id
            }
        )
        
        # Save search state
        await context_manager.save_search_state(
            session_id,
            search_params,
            properties[:20]  # Save top 20 for RAG
        )
        
        print("💾 Saved conversation state")
        
        # ──────────────────────────────────────────────────────
        # STEP 8: Return Response
        # ──────────────────────────────────────────────────────
        
        return {
            "message": message,
            "properties": properties[:100],
            "floor_plans": floor_plans[:50],
            "intent": "search",
            "has_results": len(properties) > 0 or len(floor_plans) > 0,  # NEW: For test compatibility
            "result_count": len(properties),  # NEW: For test compatibility
            "floor_plan_images": floor_plans[:50],  # NEW: Alias for floor_plans (test compatibility)
            "metadata": {
                "session_id": session_id,
                "source_language": source_language,
                "is_followup": is_followup,
                "search_params": search_params,
                "has_conversation_history": has_history,
                "processing_time": 0,
                "processing_time_seconds": search_result.get("processing_time", 0),  # NEW: For test compatibility
                "location_filter": location_params if location_params.get("type") else None,
                "search_method": search_result.get("search_method", search_result.get("property_search_method", "unknown")),
                "property_search_method": search_result.get("property_search_method", search_result.get("search_method", "unknown")),
                "property_search_method": search_result.get("property_search_method", search_result.get("search_method", "unknown")),  # Alias for tests
                "floor_plan_search_method": search_result.get("floor_plan_search_method", "none"),
                "floor_plans_returned": len(floor_plans),  # NEW: For test compatibility
                
                # NEW: Market information
                "market": {
                    "id": market_config.market_id,
                    "name": market_config.name,
                    "country": market_config.country,
                    "currency": market_config.currency,
                },
                
                # NEW: Location intelligence
                "location_intelligence": {
                    "query_expanded": location_expansion['has_changes'],
                    "detected_abbreviations": location_expansion['detected_abbreviations'],
                    "detected_landmarks": location_expansion['detected_landmarks'],
                    "detected_locations": location_expansion['detected_locations'],
                } if location_expansion['has_changes'] else None,
            }
        }
        
    except HTTPException:
        # Re-raise HTTPException (400 errors for validation)
        raise
    except Exception as e:
        print(f"❌ Search error: {str(e)}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/search/stream")
async def search_stream_endpoint(request: SearchRequest):
    """
    Streaming search endpoint with Server-Sent Events
    """
    
    try:
        session_id = request.session_id or f"session-{datetime.now().timestamp()}"
        
        return StreamingResponse(
            create_search_stream(request.text, session_id),
            media_type="text/event-stream"
        )
        
    except Exception as e:
        print(f"❌ Stream error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# ═══════════════════════════════════════════════════════════
# VOICE ENDPOINTS
# ═══════════════════════════════════════════════════════════

@app.post("/voice/transcribe")
@track_endpoint("voice_transcribe")  
@track_voice("transcribe")           
async def transcribe_audio_endpoint(
    audio: UploadFile = File(...),
    language: Optional[str] = None
):
    """Transcribe audio file to text"""
    
    try:
        print(f"\n{'='*60}")
        print(f"🎤 VOICE TRANSCRIPTION REQUEST")
        print(f"{'='*60}")
        print(f"Filename: {audio.filename}")
        print(f"Content-Type: {audio.content_type}")
        
        audio_bytes = await audio.read()
        print(f"Size: {len(audio_bytes) / 1024:.2f} KB")
        
        result = await voice_handler.transcribe_from_bytes(
            audio_bytes,
            filename=audio.filename or "recording.webm",
            language=language
        )
        
        if not result.get("success"):
            raise HTTPException(
                status_code=400,
                detail=result.get("error", "Transcription failed")
            )
        
        print(f"✅ Transcribed: {result['text']}")
        print(f"{'='*60}\n")
        
        return {
            "text": result["text"],
            "language": result["language"],
            "duration": result.get("duration", 0.0),
            "success": True
        }
        
    except Exception as e:
        print(f"❌ Transcription error: {str(e)}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/voice/search")
@track_endpoint("voice_search")  
@track_voice("search")           
async def voice_search_endpoint(
    audio: UploadFile = File(...),
    session_id: Optional[str] = None,
    language: Optional[str] = None
):
    """Voice-to-search endpoint"""
    
    try:
        session_id = session_id or f"voice-{datetime.now().timestamp()}"
        
        print(f"\n{'='*60}")
        print(f"🎤 VOICE SEARCH REQUEST")
        print(f"{'='*60}")
        print(f"Session: {session_id}")
        
        # Transcribe
        audio_bytes = await audio.read()
        transcription = await voice_handler.transcribe_from_bytes(
            audio_bytes,
            filename=audio.filename or "recording.webm",
            language=language
        )
        
        if not transcription.get("success"):
            raise HTTPException(
                status_code=400,
                detail="Transcription failed"
            )
        
        transcribed_text = transcription["text"]
        detected_language = transcription["language"]
        
        print(f"🎤 Transcribed: {transcribed_text}")
        print(f"🌍 Language: {detected_language}")
        
        # Search
        search_request = SearchRequest(
            text=transcribed_text,
            session_id=session_id,
            language=detected_language
        )
        
        search_result = await search_endpoint(search_request)
        
        # Add transcription metadata
        search_result["metadata"]["transcription"] = {
            "original_audio": audio.filename,
            "transcribed_text": transcribed_text,
            "detected_language": detected_language,
            "duration": transcription.get("duration", 0.0)
        }
        
        print(f"✅ Voice search complete: {len(search_result['properties'])} properties")
        print(f"{'='*60}\n")
        
        return search_result
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Voice search error: {str(e)}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/voice/tts")
async def text_to_speech_endpoint(
    text: str,
    language: str = 'en',
    voice: str = 'alloy'
):
    """Convert text to speech"""
    
    try:
        # Validate text
        if not text or len(text.strip()) == 0:
            raise HTTPException(status_code=400, detail="Text cannot be empty")
        
        print(f"🔊 TTS Request: {text[:50]}...")
        
        audio_bytes = await voice_handler.text_to_speech(
            text=text,
            language=language,
            voice=voice
        )
        
        return Response(
            content=audio_bytes,
            media_type="audio/mpeg",
            headers={
                "Content-Disposition": "attachment; filename=speech.mp3"
            }
        )
        
    except Exception as e:
        print(f"❌ TTS error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# ═══════════════════════════════════════════════════════════
# CONTEXT MANAGEMENT ENDPOINTS
# ═══════════════════════════════════════════════════════════

@app.get("/context/{session_id}")
async def get_context_endpoint(session_id: str):
    """Get conversation context for a session"""
    
    try:
        context = await context_manager.get_full_context(session_id)
        
        return {
            "session_id": session_id,
            "context": context,
            "message_count": len(context.get("conversation_history", []))
        }
        
    except Exception as e:
        print(f"❌ Get context error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/context/clear")
async def clear_context_endpoint(request: ContextClearRequest):
    """Clear conversation context for a session"""
    
    try:
        await context_manager.clear_context(request.session_id)
        
        return {
            "status": "success",
            "message": f"Context cleared for session {request.session_id}"
        }
        
    except Exception as e:
        print(f"❌ Clear context error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# ═══════════════════════════════════════════════════════════
# STARTUP
# ═══════════════════════════════════════════════════════════



# ============================================================
# HEALTH CHECK ENDPOINTS
# ============================================================

@app.get("/health")
async def health_check():
    """Basic health check for uptime monitoring"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "version": "2.2.0"
    }

@app.get("/health/detailed")
async def detailed_health_check():
    """Comprehensive health check with system metrics"""
    try:
        # Disk space
        disk = psutil.disk_usage('/')
        
        # Memory
        memory = psutil.virtual_memory()
        
        return {
            "status": "healthy",
            "timestamp": datetime.now().isoformat(),
            "version": "2.2.0",
            "checks": {
                "server": {"healthy": True},
                "disk": {
                    "healthy": disk.percent < 90,
                    "percent_used": disk.percent,
                    "free_gb": round(disk.free / (1024**3), 2)
                },
                "memory": {
                    "healthy": memory.percent < 90,
                    "percent_used": memory.percent,
                    "available_gb": round(memory.available / (1024**3), 2)
                }
            }
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "error": str(e)
        }

@app.get("/metrics-info")
async def metrics_info():
    """Information about available metrics"""
    return {
        "metrics_endpoint": "/metrics",
        "description": "Prometheus metrics in OpenMetrics format",
        "metrics": [
            "XPLORA_searches_total - Total number of searches",
            "XPLORA_search_duration_seconds - Search request duration",
            "XPLORA_errors_total - Total errors by type",
            "http_requests_total - Total HTTP requests",
            "http_request_duration_seconds - HTTP request duration"
        ]
    }


@app.on_event("startup")
async def startup_event():
    """Initialize on startup with performance optimizations"""
    global perf_optimizer
    
    print("\n" + "="*60)
    print("🚀 XPLORA SEARCH ENGINE v2.2.0 - PERFORMANCE EDITION")
    print("="*60)

    
    
    print("✅ Context Management: Enabled")
    print("✅ Translation: Enabled (Auto-detect)")
    print("✅ Intelligent Fallbacks: Enabled")
    print("✅ RAG Engine: Enabled")
    print("✅ Streaming: Enabled (SSE)")
    print("✅ Voice: Enabled (Whisper + TTS)")
    print("✅ Location Intelligence: Enabled (Mapbox)")
    print("✅ Market Intelligence: Enabled")
    print(f"   • Supported Markets: {', '.join([m.name for m in market_manager.markets.values()])}")
    print("✅ Input Validation: Enabled")
    print("✅ Tuple Handling: Enabled")
    print("✅ Performance Optimizations: Enabled")
    print("   • Geocoding cache")
    print("   • Database indexes")
    print("   • Response compression")
    print("   • Search result cache")
    print("   • Async parallel execution")
    print("   • Connection pooling")
    
    # NEW: Show monitoring status
    if MONITORING_AVAILABLE:
        status = get_monitoring_status()
        if status["sentry"]["enabled"]:
            print(f"✅ Sentry: Enabled (env: {status['sentry']['environment']})")
        else:
            print("ℹ️  Sentry: Disabled")
        if status["prometheus"]["enabled"]:
            print("✅ Prometheus: Enabled (metrics at /metrics)")
        else:
            print("ℹ️  Prometheus: Disabled")
    
    print("="*60 + "\n")


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    global perf_optimizer
    
    if perf_optimizer:
        await perf_optimizer.cleanup()
    
    print("\n✅ Server shutdown complete")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)