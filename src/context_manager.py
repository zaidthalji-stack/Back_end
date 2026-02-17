"""
Context Manager - Uses existing n8n tables for conversation state
Manages conversation history, search parameters, and entity references
"""

import asyncpg
from typing import Dict, Any, List, Optional
from datetime import datetime
import json
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config.settings import settings


class ContextManager:
    """Manages conversation context using n8n_chat_history and memory tables"""
    
    def __init__(self):
        self.pool = None
    
    async def connect(self):
        """Create database connection pool"""
        if self.pool is None:
            self.pool = await asyncpg.create_pool(
                host=settings.postgres_host,
                port=settings.postgres_port,
                database=settings.postgres_db,
                user=settings.postgres_user,
                password=settings.postgres_password,
                min_size=2,
                max_size=10,
                command_timeout=60,
                statement_cache_size=0  # Required for Supabase transaction pooler
            )
            print("✅ Context manager database pool created")
    
    async def disconnect(self):
        """Close connection pool"""
        if self.pool:
            await self.pool.close()
            print("✅ Context manager database pool closed")
    
    # ═══════════════════════════════════════════════════════════
    # CONVERSATION HISTORY (n8n_chat_history table)
    # ═══════════════════════════════════════════════════════════
    
    async def get_conversation_history(
        self,
        session_id: str,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Get conversation history from n8n_chat_history table
        Returns last N messages in chronological order
        """
        
        if not self.pool:
            await self.connect()
        
        query = """
        SELECT 
            id,
            session_id,
            message_type,
            message,
            metadata,
            created_at
        FROM n8n_chat_history
        WHERE session_id = $1
        ORDER BY created_at DESC
        LIMIT $2
        """
        
        try:
            async with self.pool.acquire() as conn:
                rows = await conn.fetch(query, session_id, limit)
            
            # Convert to list of dicts (reverse to chronological order)
            history = []
            for row in reversed(rows):
                metadata = row["metadata"]
                if isinstance(metadata, str):
                    try:
                        metadata = json.loads(metadata)
                    except:
                        metadata = {}
                
                history.append({
                    "id": row["id"],
                    "session_id": row["session_id"],
                    "role": row["message_type"],  # 'human' or 'ai'
                    "content": row["message"],
                    "metadata": metadata,
                    "timestamp": row["created_at"].isoformat() if row["created_at"] else None
                })
            
            print(f"📚 Loaded {len(history)} messages for session {session_id}")
            return history
            
        except Exception as e:
            print(f"❌ Failed to load conversation history: {e}")
            import traceback
            traceback.print_exc()
            return []
    
    async def save_message(
        self,
        session_id: str,
        message_type: str,  # 'human' or 'ai'
        message: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        Save a message to n8n_chat_history table
        """
        
        if not self.pool:
            await self.connect()
        
        query = """
        INSERT INTO n8n_chat_history (session_id, message_type, message, metadata, created_at)
        VALUES ($1, $2, $3, $4, $5)
        RETURNING id
        """
        
        try:
            # Convert metadata to JSONB
            metadata_json = json.dumps(metadata) if metadata else None
            
            async with self.pool.acquire() as conn:
                result = await conn.fetchval(
                    query,
                    session_id,
                    message_type,
                    message,
                    metadata_json,
                    datetime.now()
                )
            
            print(f"💾 Saved {message_type} message (ID: {result}) for session {session_id}")
            return True
            
        except Exception as e:
            print(f"❌ Failed to save message: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    # ═══════════════════════════════════════════════════════════
    # CONTEXT MEMORY (memory table)
    # ═══════════════════════════════════════════════════════════
    
    async def get_context(
        self,
        session_id: str,
        key: str
    ) -> Optional[Any]:
        """
        Get context value from memory table
        Returns the most recent value for the given key
        """
        
        if not self.pool:
            await self.connect()
        
        query = """
        SELECT value
        FROM memory
        WHERE session_id = $1 AND key = $2
        ORDER BY created_at DESC
        LIMIT 1
        """
        
        try:
            async with self.pool.acquire() as conn:
                row = await conn.fetchrow(query, session_id, key)
            
            if row and row["value"]:
                value = row["value"]
                
                # Parse if it's a JSON string
                if isinstance(value, str):
                    try:
                        value = json.loads(value)
                    except:
                        pass
                
                print(f"🔍 Retrieved context '{key}' for session {session_id}")
                return value
            else:
                print(f"⚠️ No context found for key '{key}' in session {session_id}")
                return None
                
        except Exception as e:
            print(f"❌ Failed to get context: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    async def set_context(
        self,
        session_id: str,
        key: str,
        value: Any
    ) -> bool:
        """
        Save context value to memory table
        """
        
        if not self.pool:
            await self.connect()
        
        query = """
        INSERT INTO memory (session_id, key, value, created_at)
        VALUES ($1, $2, $3, $4)
        """
        
        try:
            # Convert value to JSON if needed
            if isinstance(value, (dict, list)):
                value_json = json.dumps(value)
            else:
                value_json = value
            
            async with self.pool.acquire() as conn:
                await conn.execute(
                    query,
                    session_id,
                    key,
                    value_json,
                    datetime.now()
                )
            
            print(f"💾 Saved context '{key}' for session {session_id}")
            return True
            
        except Exception as e:
            print(f"❌ Failed to save context: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    # ═══════════════════════════════════════════════════════════
    # HIGH-LEVEL CONTEXT METHODS
    # ═══════════════════════════════════════════════════════════
    
    async def get_last_search_params(self, session_id: str) -> Dict[str, Any]:
        """Get the last search parameters from context"""
        params = await self.get_context(session_id, "last_search_params")
        return params if params else {}
    
    async def get_last_results(self, session_id: str) -> List[Dict[str, Any]]:
        """Get the last search results summary from context"""
        results = await self.get_context(session_id, "last_results")
        return results if results else []
    
    async def get_price_context(self, session_id: str) -> Dict[str, Any]:
        """Get price statistics from last results"""
        price_ctx = await self.get_context(session_id, "price_context")
        return price_ctx if price_ctx else {}
    
    async def save_search_state(
        self,
        session_id: str,
        search_params: Dict[str, Any],
        results: List[Dict[str, Any]]
    ) -> bool:
        """
        Save complete search state (params + results summary)
        """
        
        # Save search params
        await self.set_context(session_id, "last_search_params", search_params)
        
        # Save results summary (top 20 for reference)
        result_summary = []
        prices = []
        
        for i, prop in enumerate(results[:20]):
            result_summary.append({
                "index": i + 1,  # 1-indexed for user reference
                "id": prop.get("Property_ID"),
                "name": prop.get("Building_Name"),
                "price": prop.get("Price"),
                "bedrooms": prop.get("Bedrooms"),
                "location": prop.get("Community"),
                "property_type": prop.get("Property_Type")
            })
            
            if prop.get("Price"):
                prices.append(prop["Price"])
        
        await self.set_context(session_id, "last_results", result_summary)
        
        # Save price context for intelligent refinement
        if prices:
            price_context = {
                "min": min(prices),
                "max": max(prices),
                "avg": sum(prices) / len(prices),
                "count": len(prices)
            }
            await self.set_context(session_id, "price_context", price_context)
        
        print(f"💾 Saved search state: {len(result_summary)} results, params: {search_params}")
        
        return True
    
    async def get_full_context(self, session_id: str) -> Dict[str, Any]:
        """
        Get complete context for a session
        Useful for passing to AI for context-aware parsing
        """
        
        conversation_history = await self.get_conversation_history(session_id, limit=10)
        last_search_params = await self.get_last_search_params(session_id)
        last_results = await self.get_last_results(session_id)
        price_context = await self.get_price_context(session_id)
        
        return {
            "conversation_history": conversation_history,
            "last_search_params": last_search_params,
            "last_results": last_results,
            "price_context": price_context,
            "has_history": len(conversation_history) > 0,
            "last_result_count": len(last_results)
        }
    
    async def clear_session(self, session_id: str) -> bool:
        """
        Clear all context for a session
        Useful for "start over" functionality
        """
        
        if not self.pool:
            await self.connect()
        
        try:
            async with self.pool.acquire() as conn:
                # Clear memory
                await conn.execute(
                    "DELETE FROM memory WHERE session_id = $1",
                    session_id
                )
                
                # Optionally clear chat history (commented out - usually want to keep)
                # await conn.execute(
                #     "DELETE FROM n8n_chat_history WHERE session_id = $1",
                #     session_id
                # )
            
            print(f"🗑️ Cleared context for session {session_id}")
            return True
            
        except Exception as e:
            print(f"❌ Failed to clear session: {e}")
            return False


# Global context manager instance
context_manager = ContextManager()


# ═══════════════════════════════════════════════════════════
# CONVENIENCE FUNCTIONS
# ═══════════════════════════════════════════════════════════

async def get_conversation_context(session_id: str) -> Dict[str, Any]:
    """Convenience function to get full context"""
    return await context_manager.get_full_context(session_id)


async def save_user_message(session_id: str, message: str, metadata: Dict = None):
    """Convenience function to save user message"""
    return await context_manager.save_message(session_id, "human", message, metadata)


async def save_ai_message(session_id: str, message: str, metadata: Dict = None):
    """Convenience function to save AI message"""
    return await context_manager.save_message(session_id, "ai", message, metadata)


# ═══════════════════════════════════════════════════════════
# TEST FUNCTION
# ═══════════════════════════════════════════════════════════

async def test_context_manager():
    """Test context manager functionality"""
    
    print("\n" + "="*60)
    print("🧪 TESTING CONTEXT MANAGER")
    print("="*60)
    
    test_session = "test-session-" + datetime.now().strftime("%Y%m%d-%H%M%S")
    
    # Test 1: Save and retrieve conversation
    print("\n📊 Test 1: Conversation History")
    await save_user_message(test_session, "2 bedroom apartment in Marina")
    await save_ai_message(test_session, "Found 100 properties", {
        "result_count": 100,
        "search_method": "semantic"
    })
    
    history = await context_manager.get_conversation_history(test_session)
    print(f"   Retrieved {len(history)} messages")
    for msg in history:
        print(f"   - {msg['role']}: {msg['content'][:50]}...")
    
    # Test 2: Save and retrieve search state
    print("\n📊 Test 2: Search State")
    await context_manager.save_search_state(
        session_id=test_session,
        search_params={"bedrooms": 2, "location": "Dubai Marina"},
        results=[
            {"Property_ID": "test-1", "Building_Name": "Test Tower", "Price": 950000, "Bedrooms": 2},
            {"Property_ID": "test-2", "Building_Name": "Test Heights", "Price": 1200000, "Bedrooms": 2}
        ]
    )
    
    params = await context_manager.get_last_search_params(test_session)
    print(f"   Retrieved params: {params}")
    
    results = await context_manager.get_last_results(test_session)
    print(f"   Retrieved {len(results)} result summaries")
    
    price_ctx = await context_manager.get_price_context(test_session)
    print(f"   Price context: {price_ctx}")
    
    # Test 3: Full context
    print("\n📊 Test 3: Full Context")
    full_context = await context_manager.get_full_context(test_session)
    print(f"   Has history: {full_context['has_history']}")
    print(f"   Last result count: {full_context['last_result_count']}")
    print(f"   Conversation turns: {len(full_context['conversation_history'])}")
    
    # Cleanup
    await context_manager.disconnect()
    
    print("\n" + "="*60)
    print("✅ CONTEXT MANAGER TESTS COMPLETE")
    print("="*60 + "\n")


if __name__ == "__main__":
    import asyncio
    asyncio.run(test_context_manager())