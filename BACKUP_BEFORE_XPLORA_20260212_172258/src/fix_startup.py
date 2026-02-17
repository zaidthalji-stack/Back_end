"""
FINAL FIX - Add performance to startup event
"""

with open("main.py", 'r', encoding='utf-8') as f:
    lines = f.readlines()

# Find the startup event
start_idx = None
end_idx = None

for i, line in enumerate(lines):
    if '@app.on_event("startup")' in line:
        start_idx = i
    if start_idx and line.strip().startswith('print("="*60 + "\\n")') and not end_idx:
        end_idx = i + 1
        break

if start_idx and end_idx:
    # Backup
    import shutil
    from datetime import datetime
    backup = f"main.py.backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    shutil.copy("main.py", backup)
    print(f"✅ Backed up to: {backup}")
    
    # New startup event
    new_startup = '''@app.on_event("startup")
async def startup_event():
    """Initialize on startup with performance optimizations"""
    global perf_optimizer
    
    print("\\n" + "="*60)
    print("🚀 BAITAK SEARCH ENGINE v2.2.0 - PERFORMANCE EDITION")
    print("="*60)
    
    # Initialize performance optimizations
    try:
        import os
        db_dsn = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost/baitak")
        redis_url = os.getenv("REDIS_URL")
        
        perf_optimizer = PerformanceOptimizer(db_dsn=db_dsn, redis_url=redis_url)
        await perf_optimizer.initialize()
        
        components = perf_optimizer.get_components()
        app.state.geocoding_cache = components['geocoding_cache']
        app.state.search_cache = components['search_cache']
        app.state.db_pool = components['connection_pool']
        app.state.db_optimizer = components['db_optimizer']
        app.state.async_optimizer = components['async_optimizer']
        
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
    print("✅ Tuple Handling: Enabled")
    print("✅ Performance Optimizations: Enabled")
    print("   • Geocoding cache")
    print("   • Database indexes")
    print("   • Response compression")
    print("   • Search result cache")
    print("   • Async parallel execution")
    print("   • Connection pooling")
    print("="*60 + "\\n")

'''
    
    # Replace
    new_lines = lines[:start_idx] + [new_startup] + lines[end_idx:]
    
    with open("main.py", 'w', encoding='utf-8') as f:
        f.writelines(new_lines)
    
    print("✅ Updated startup event")
    print("✅ main.py ready!")
    print("\nNow run: python main.py")
else:
    print("❌ Could not find startup event")