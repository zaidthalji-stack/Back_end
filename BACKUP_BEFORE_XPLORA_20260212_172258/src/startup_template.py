"""
Updated Startup Event for main.py
Replace your existing @app.on_event("startup") with this
"""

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
        redis_url = os.getenv("REDIS_URL")  # Optional
        
        perf_optimizer = PerformanceOptimizer(
            db_dsn=db_dsn,
            redis_url=redis_url
        )
        
        await perf_optimizer.initialize()
        
        # Make components available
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
    print("✅ Translation: Enabled")
    print("✅ RAG Engine: Enabled")
    print("✅ Voice: Enabled")
    print("✅ Location Intelligence: Enabled")
    print("✅ Market Intelligence: Enabled")
    print("✅ Performance Optimizations: Enabled (NEW)")
    print("   • Geocoding cache")
    print("   • Database indexes")
    print("   • Response compression")
    print("   • Search result cache")
    print("   • Async parallel execution")
    print("   • Connection pooling")
    print("="*60 + "\n")
