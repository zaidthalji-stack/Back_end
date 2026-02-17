"""
Streaming Handler for Server-Sent Events (SSE)
Provides real-time progress updates during search
"""

import asyncio
import json
from typing import AsyncGenerator
from datetime import datetime


async def create_search_stream(
    query: str,
    session_id: str
) -> AsyncGenerator[str, None]:
    """
    Generate SSE stream for search progress
    
    Args:
        query: Search query
        session_id: Session ID
    
    Yields:
        SSE formatted messages
    """
    
    try:
        # Event: Search started
        yield f"data: {json.dumps({'status': 'init', 'message': 'Starting search...', 'timestamp': datetime.now().isoformat()})}\n\n"
        await asyncio.sleep(0.1)
        
        # Event: Translation
        yield f"data: {json.dumps({'status': 'translate', 'message': 'Detecting language...', 'timestamp': datetime.now().isoformat()})}\n\n"
        await asyncio.sleep(0.2)
        
        # Event: Intent parsing
        yield f"data: {json.dumps({'status': 'intent', 'message': 'Understanding your query...', 'timestamp': datetime.now().isoformat()})}\n\n"
        await asyncio.sleep(0.3)
        
        # Event: Search start
        yield f"data: {json.dumps({'status': 'search_start', 'message': 'Searching properties...', 'timestamp': datetime.now().isoformat()})}\n\n"
        await asyncio.sleep(0.5)
        
        # Event: Vector search
        yield f"data: {json.dumps({'status': 'vector_search', 'message': 'Finding similar properties...', 'timestamp': datetime.now().isoformat()})}\n\n"
        await asyncio.sleep(1.0)
        
        # Event: Database query
        yield f"data: {json.dumps({'status': 'database_query', 'message': 'Filtering results...', 'timestamp': datetime.now().isoformat()})}\n\n"
        await asyncio.sleep(0.8)
        
        # Event: Ranking
        yield f"data: {json.dumps({'status': 'ranking', 'message': 'Ranking properties...', 'timestamp': datetime.now().isoformat()})}\n\n"
        await asyncio.sleep(0.5)
        
        # Event: Complete
        yield f"data: {json.dumps({'status': 'complete', 'message': 'Search complete!', 'timestamp': datetime.now().isoformat()})}\n\n"
        
    except Exception as e:
        # Event: Error
        yield f"data: {json.dumps({'status': 'error', 'message': str(e), 'timestamp': datetime.now().isoformat()})}\n\n"


async def test_streaming():
    """Test streaming functionality"""
    print("\n" + "="*60)
    print("🧪 TESTING STREAMING HANDLER")
    print("="*60)
    
    print("\nGenerating SSE stream...")
    
    async for event in create_search_stream("test query", "test-session"):
        print(event.strip())
        await asyncio.sleep(0.1)
    
    print("\n" + "="*60)
    print("✅ STREAMING TEST COMPLETE")
    print("="*60 + "\n")


if __name__ == "__main__":
    asyncio.run(test_streaming())