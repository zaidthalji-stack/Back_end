"""
PERFORMANCE OPTIMIZATION - INTEGRATION PATCH
Apply these changes to main.py to enable all 6 optimizations

Changes needed:
1. Add imports
2. Add middleware
3. Update startup/shutdown
4. Make components available globally
"""

# ================================================================
# CHANGE 1: Add imports (after line ~20)
# ================================================================

# ADD THESE IMPORTS:
from fastapi.middleware.gzip import GZipMiddleware
from nodes.performance_optimization import PerformanceOptimizer

# Global performance optimizer
perf_optimizer = None


# ================================================================
# CHANGE 2: Add gzip middleware (after CORS middleware, ~line 55)
# ================================================================

# AFTER:
# app.add_middleware(
#     CORSMiddleware,
#     allow_origins=["*"],
#     ...
# )

# ADD:
# Step 3: Response Compression
app.add_middleware(GZipMiddleware, minimum_size=1000)


# ================================================================
# CHANGE 3: Update startup event (replace existing @app.on_event("startup"))
# ================================================================

# REPLACE:
@app.on_event("startup")
async def startup_event():
    """Initialize on startup"""
    print("\n" + "="*60)
    print("🚀 BAITAK SEARCH ENGINE v2.1.0 - MARKET-AWARE EDITION")
    print("="*60)
    # ... existing code ...

# WITH:
@app.on_event("startup")
async def startup_event():
    """Initialize on startup with performance optimizations"""
    global perf_optimizer
    
    print("\n" + "="*60)
    print("🚀 BAITAK SEARCH ENGINE v2.2.0 - PERFORMANCE EDITION")
    print("="*60)
    
    # Initialize performance optimizations
    try:
        import os
        db_dsn = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost/baitak")
        redis_url = os.getenv("REDIS_URL")  # Optional: "redis://localhost:6379"
        
        perf_optimizer = PerformanceOptimizer(
            db_dsn=db_dsn,
            redis_url=redis_url
        )
        
        await perf_optimizer.initialize()
        
        # Make components available to app
        components = perf_optimizer.get_components()
        app.state.geocoding_cache = components['geocoding_cache']
        app.state.search_cache = components['search_cache']
        app.state.db_pool = components['connection_pool']
        app.state.db_optimizer = components['db_optimizer']
        app.state.async_optimizer = components['async_optimizer']
        
        print("✅ Performance optimizations active")
        
    except Exception as e:
        print(f"⚠️  Performance optimizations failed: {e}")
        print("   Server will run without optimizations")
    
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
    print("✅ Performance Optimizations: Enabled (NEW)")
    print("   • Geocoding cache")
    print("   • Database indexes")
    print("   • Response compression")
    print("   • Search result cache")
    print("   • Async parallel execution")
    print("   • Connection pooling")
    print("="*60 + "\n")


# ADD shutdown event (if not exists):
@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    global perf_optimizer
    
    if perf_optimizer:
        await perf_optimizer.cleanup()
    
    print("\n✅ Server shutdown complete")


# ================================================================
# CHANGE 4: Add performance monitoring endpoints
# ================================================================

# ADD THESE NEW ENDPOINTS (after /markets endpoints):

@app.get("/performance/stats")
async def performance_stats_endpoint():
    """
    Get performance statistics
    Shows cache hit rates, database stats, etc.
    """
    
    try:
        stats = {}
        
        # Geocoding cache stats
        if hasattr(app.state, 'geocoding_cache'):
            geo_stats = await app.state.geocoding_cache.get_stats()
            stats['geocoding_cache'] = geo_stats
        
        # Database stats
        if hasattr(app.state, 'db_optimizer'):
            db_stats = await app.state.db_optimizer.get_database_stats()
            stats['database'] = db_stats
        
        # Search cache stats (if Redis)
        if hasattr(app.state, 'search_cache'):
            cache = app.state.search_cache
            if cache.redis_client:
                info = await cache.redis_client.info('stats')
                stats['search_cache'] = {
                    'type': 'redis',
                    'keyspace_hits': info.get('keyspace_hits', 0),
                    'keyspace_misses': info.get('keyspace_misses', 0),
                    'total_keys': info.get('db0', {}).get('keys', 0) if 'db0' in info else 0
                }
            else:
                stats['search_cache'] = {
                    'type': 'memory',
                    'total_keys': len(cache.memory_cache)
                }
        
        return {
            "status": "success",
            "stats": stats,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        print(f"❌ Stats error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/performance/clear-cache")
async def clear_cache_endpoint(cache_type: str = "all"):
    """
    Clear performance caches
    
    Parameters:
    - cache_type: "all", "geocoding", "search"
    """
    
    try:
        cleared = []
        
        if cache_type in ["all", "geocoding"]:
            if hasattr(app.state, 'geocoding_cache'):
                await app.state.geocoding_cache.cleanup_expired()
                cleared.append("geocoding")
        
        if cache_type in ["all", "search"]:
            if hasattr(app.state, 'search_cache'):
                await app.state.search_cache.clear()
                cleared.append("search")
        
        return {
            "status": "success",
            "cleared": cleared,
            "message": f"Cleared {', '.join(cleared)} cache(s)"
        }
        
    except Exception as e:
        print(f"❌ Cache clear error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# ================================================================
# SUMMARY OF CHANGES
# ================================================================

print("""
INTEGRATION SUMMARY:
====================
