"""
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
