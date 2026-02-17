"""
SIMPLE SAFE PATCHER
Only adds critical performance code without touching startup event
"""

import os
from datetime import datetime

def backup_file(filepath):
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = f"{filepath}.backup_{timestamp}"
    
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    with open(backup_path, 'w', encoding='utf-8') as f:
        f.write(content)
    
    print(f"✅ Backed up: {backup_path}")

def apply_safe_changes():
    filepath = "main.py"
    
    backup_file(filepath)
    
    with open(filepath, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    
    # Find where to insert imports (after existing imports, before app = FastAPI)
    import_insert_idx = None
    for i, line in enumerate(lines):
        if 'app = FastAPI(' in line:
            import_insert_idx = i
            break
    
    if import_insert_idx:
        # Add imports
        new_imports = [
            "\n# Performance optimization imports\n",
            "from fastapi.middleware.gzip import GZipMiddleware\n",
            "from nodes.performance_optimization import PerformanceOptimizer\n",
            "\n# Global performance optimizer\n",
            "perf_optimizer = None\n",
            "\n"
        ]
        
        for imp in reversed(new_imports):
            lines.insert(import_insert_idx, imp)
        
        print("✅ Added imports")
    
    # Find CORS middleware and add gzip after it
    cors_end_idx = None
    for i, line in enumerate(lines):
        if 'allow_headers=["*"],' in line:
            cors_end_idx = i + 2  # After the closing )
            break
    
    if cors_end_idx and 'GZipMiddleware' not in ''.join(lines):
        gzip_lines = [
            "\n# Step 3: Response Compression\n",
            "app.add_middleware(GZipMiddleware, minimum_size=1000)\n",
            "\n"
        ]
        
        for gz in reversed(gzip_lines):
            lines.insert(cors_end_idx, gz)
        
        print("✅ Added gzip compression")
    
    # Add shutdown event before if __name__
    main_idx = None
    for i, line in enumerate(lines):
        if 'if __name__ == "__main__":' in line:
            main_idx = i
            break
    
    if main_idx and '@app.on_event("shutdown")' not in ''.join(lines):
        shutdown_lines = [
            "\n@app.on_event(\"shutdown\")\n",
            "async def shutdown_event():\n",
            "    \"\"\"Cleanup on shutdown\"\"\"\n",
            "    global perf_optimizer\n",
            "    \n",
            "    if perf_optimizer:\n",
            "        await perf_optimizer.cleanup()\n",
            "    \n",
            "    print(\"\\n✅ Server shutdown complete\")\n",
            "\n\n"
        ]
        
        for sd in reversed(shutdown_lines):
            lines.insert(main_idx, sd)
        
        print("✅ Added shutdown event")
    
    # Save
    with open(filepath, 'w', encoding='utf-8') as f:
        f.writelines(lines)
    
    print("✅ main.py updated")
    print("\n📝 MANUAL STEP NEEDED:")
    print("Add this to your startup event (around line 893):\n")
    print("""
    # Initialize performance optimizations
    try:
        import os
        db_dsn = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost/XPLORA")
        redis_url = os.getenv("REDIS_URL")
        
        perf_optimizer = PerformanceOptimizer(db_dsn=db_dsn, redis_url=redis_url)
        await perf_optimizer.initialize()
        
        components = perf_optimizer.get_components()
        app.state.geocoding_cache = components['geocoding_cache']
        app.state.search_cache = components['search_cache']
        app.state.db_pool = components['connection_pool']
        app.state.db_optimizer = components['db_optimizer']
        app.state.async_optimizer = components['async_optimizer']
        
        print("✅ Performance optimizations active")
    except Exception as e:
        print(f"⚠️  Performance optimizations failed: {e}")
    """)

print("\n" + "="*60)
print("SIMPLE SAFE PATCHER")
print("="*60 + "\n")

apply_safe_changes()

print("\n" + "="*60)
print("DONE! Now add the manual step above to startup_event()")
print("="*60 + "\n")