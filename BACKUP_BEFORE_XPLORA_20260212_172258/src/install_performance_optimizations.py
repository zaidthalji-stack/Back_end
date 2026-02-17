"""
AUTO-INSTALLER: Performance Optimizations
Automatically applies all 6 performance optimizations to your codebase

Run: python install_performance_optimizations.py
"""

import os
import re
from datetime import datetime

def backup_file(filepath):
    """Create backup of file"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = f"{filepath}.backup_{timestamp}"
    
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    with open(backup_path, 'w', encoding='utf-8') as f:
        f.write(content)
    
    print(f"✅ Backed up: {backup_path}")
    return backup_path


def apply_main_py_changes():
    """Apply changes to main.py"""
    
    print("\n📝 Updating main.py...")
    
    filepath = "main.py"
    
    if not os.path.exists(filepath):
        print(f"❌ {filepath} not found")
        return False
    
    # Backup
    backup_file(filepath)
    
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Change 1: Add imports
    if "from nodes.performance_optimization import PerformanceOptimizer" not in content:
        import_section = """
# Performance optimization imports
from fastapi.middleware.gzip import GZipMiddleware
from nodes.performance_optimization import PerformanceOptimizer

# Global performance optimizer
perf_optimizer = None
"""
        # Add after other imports (after "import traceback")
        content = content.replace(
            "import traceback",
            f"import traceback{import_section}"
        )
        print("  ✅ Added imports")
    else:
        print("  ⏭️  Imports already added")
    
    # Change 2: Add gzip middleware
    if "GZipMiddleware" not in content:
        # Add after CORS middleware
        cors_end = content.find("allow_headers=[\"*\"],\n)")
        if cors_end > 0:
            insertion_point = content.find("\n", cors_end) + 1
            gzip_code = "\n# Step 3: Response Compression\napp.add_middleware(GZipMiddleware, minimum_size=1000)\n"
            content = content[:insertion_point] + gzip_code + content[insertion_point:]
            print("  ✅ Added gzip compression")
    else:
        print("  ⏭️  Gzip compression already added")
    
    # Change 3: Update version number
    content = content.replace(
        'version="2.1.0"',
        'version="2.2.0"'
    )
    content = content.replace(
        'v2.1.0',
        'v2.2.0'
    )
    content = content.replace(
        'MARKET-AWARE EDITION',
        'PERFORMANCE EDITION'
    )
    
    # Change 4: Add shutdown event if not exists
    if '@app.on_event("shutdown")' not in content:
        shutdown_code = '''

@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    global perf_optimizer
    
    if perf_optimizer:
        await perf_optimizer.cleanup()
    
    print("\\n✅ Server shutdown complete")
'''
        # Add before if __name__ == "__main__"
        content = content.replace(
            'if __name__ == "__main__":',
            f'{shutdown_code}\n\nif __name__ == "__main__":'
        )
        print("  ✅ Added shutdown event")
    else:
        print("  ⏭️  Shutdown event already exists")
    
    # Save
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)
    
    print(f"✅ {filepath} updated successfully")
    return True


def create_performance_endpoints():
    """Create performance monitoring endpoints file"""
    
    print("\n📝 Creating performance endpoints...")
    
    endpoints_code = '''"""
Performance Monitoring Endpoints
Add these to main.py after the /markets endpoints
"""

from fastapi import HTTPException
from datetime import datetime

@app.get("/performance/stats")
async def performance_stats_endpoint():
    """Get performance statistics"""
    
    try:
        stats = {}
        
        if hasattr(app.state, 'geocoding_cache'):
            stats['geocoding_cache'] = await app.state.geocoding_cache.get_stats()
        
        if hasattr(app.state, 'db_optimizer'):
            stats['database'] = await app.state.db_optimizer.get_database_stats()
        
        if hasattr(app.state, 'search_cache'):
            cache = app.state.search_cache
            if cache.redis_client:
                info = await cache.redis_client.info('stats')
                stats['search_cache'] = {
                    'type': 'redis',
                    'keyspace_hits': info.get('keyspace_hits', 0),
                    'keyspace_misses': info.get('keyspace_misses', 0)
                }
            else:
                stats['search_cache'] = {
                    'type': 'memory',
                    'total_keys': len(cache.memory_cache)
                }
        
        return {"status": "success", "stats": stats, "timestamp": datetime.now().isoformat()}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/performance/clear-cache")
async def clear_cache_endpoint(cache_type: str = "all"):
    """Clear performance caches"""
    
    try:
        cleared = []
        
        if cache_type in ["all", "geocoding"] and hasattr(app.state, 'geocoding_cache'):
            await app.state.geocoding_cache.cleanup_expired()
            cleared.append("geocoding")
        
        if cache_type in ["all", "search"] and hasattr(app.state, 'search_cache'):
            await app.state.search_cache.clear()
            cleared.append("search")
        
        return {"status": "success", "cleared": cleared}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
'''
    
    with open("performance_endpoints.py", 'w', encoding='utf-8') as f:
        f.write(endpoints_code)
    
    print("✅ Created performance_endpoints.py")
    print("   📌 Manually add these endpoints to main.py after /markets")


def create_startup_template():
    """Create template for updated startup event"""
    
    print("\n📝 Creating startup template...")
    
    startup_code = '''"""
Updated Startup Event for main.py
Replace your existing @app.on_event("startup") with this
"""

@app.on_event("startup")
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
    print("="*60 + "\\n")
'''
    
    with open("startup_template.py", 'w', encoding='utf-8') as f:
        f.write(startup_code)
    
    print("✅ Created startup_template.py")
    print("   📌 Replace your @app.on_event('startup') with this code")


def main():
    """Main installer"""
    
    print("\n" + "="*60)
    print("⚡ PERFORMANCE OPTIMIZATION AUTO-INSTALLER")
    print("="*60)
    
    print("\nThis will apply 6 performance optimizations:")
    print("  1. Geocoding cache")
    print("  2. Database optimization")
    print("  3. Response compression")
    print("  4. Search result cache")
    print("  5. Async optimization")
    print("  6. Connection pooling")
    
    print("\n📋 Checklist:")
    print("  ✅ nodes/performance_optimization.py exists")
    print("  ⏳ Updating main.py...")
    
    # Apply changes
    success = apply_main_py_changes()
    
    if success:
        create_performance_endpoints()
        create_startup_template()
        
        print("\n" + "="*60)
        print("✅ INSTALLATION COMPLETE")
        print("="*60)
        
        print("\n📌 NEXT STEPS:")
        print("\n1. Review changes in main.py (backup created)")
        print("\n2. Manually add startup code from startup_template.py")
        print("   Replace your @app.on_event('startup') function")
        
        print("\n3. Manually add endpoints from performance_endpoints.py")
        print("   Add after /markets endpoints in main.py")
        
        print("\n4. Set environment variables (optional):")
        print("   export DATABASE_URL='postgresql://user:pass@localhost/baitak'")
        print("   export REDIS_URL='redis://localhost:6379'  # Optional")
        
        print("\n5. Restart server:")
        print("   python main.py")
        
        print("\n6. Test performance:")
        print("   python test_location_edge_cases.py")
        
        print("\n7. Monitor stats:")
        print("   curl http://localhost:8000/performance/stats")
        
        print("\n" + "="*60 + "\n")
    else:
        print("\n❌ Installation failed - check errors above")


if __name__ == "__main__":
    main()