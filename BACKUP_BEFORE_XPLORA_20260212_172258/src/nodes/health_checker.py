"""
Service Health Checker Node
Tests all external APIs and determines available capabilities
"""

import asyncio
import time
from typing import Dict, Any
import httpx
from openai import AsyncOpenAI
import sys
import os

# Add parent to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from config.settings import settings


class ServiceHealthChecker:
    """Tests all external APIs before workflow execution"""
    
    def __init__(self):
        self.openai_client = AsyncOpenAI(api_key=settings.openai_api_key)
    
    async def check_openai(self) -> Dict[str, Any]:
        """Check OpenAI embeddings API"""
        start = time.time()
        try:
            response = await self.openai_client.embeddings.create(
                model="text-embedding-3-small",
                input="health check test",
                timeout=5.0
            )
            
            latency = int((time.time() - start) * 1000)
            return {
                "available": True,
                "latency": latency,
                "error": None
            }
        except Exception as e:
            return {
                "available": False,
                "latency": None,
                "error": str(e)
            }
    
    async def check_qdrant(self) -> Dict[str, Any]:
        """Check Qdrant vector DB"""
        start = time.time()
        try:
            from qdrant_client import QdrantClient
            
            client = QdrantClient(
                url=settings.qdrant_url,
                api_key=settings.qdrant_api_key,  # ← FIXED: Added API key
                timeout=5.0
            )
            
            # Try to list collections
            collections = client.get_collections()
            
            latency = int((time.time() - start) * 1000)
            return {
                "available": True,
                "latency": latency,
                "error": None
            }
        except Exception as e:
            return {
                "available": False,
                "latency": None,
                "error": str(e)
            }
    
    async def check_mapbox(self) -> Dict[str, Any]:
        """Check Mapbox API"""
        start = time.time()
        try:
            async with httpx.AsyncClient() as client:
                # Simple geocoding test
                response = await client.get(
                    f"https://api.mapbox.com/geocoding/v5/mapbox.places/dubai.json",
                    params={"access_token": settings.mapbox_token},
                    timeout=5.0
                )
                
                if response.status_code == 200:
                    latency = int((time.time() - start) * 1000)
                    return {
                        "available": True,
                        "latency": latency,
                        "error": None
                    }
                else:
                    return {
                        "available": False,
                        "latency": None,
                        "error": f"HTTP {response.status_code}"
                    }
        except Exception as e:
            return {
                "available": False,
                "latency": None,
                "error": str(e)
            }
    
    async def check_postgres(self) -> Dict[str, Any]:
        """Check Postgres database"""
        start = time.time()
        try:
            import asyncpg
            
            conn = await asyncpg.connect(
                host=settings.postgres_host,
                port=settings.postgres_port,
                database=settings.postgres_db,
                user=settings.postgres_user,
                password=settings.postgres_password,
                timeout=5.0
            )
            
            # Simple query
            await conn.fetchval('SELECT 1')
            await conn.close()
            
            latency = int((time.time() - start) * 1000)
            return {
                "available": True,
                "latency": latency,
                "error": None
            }
        except Exception as e:
            return {
                "available": False,
                "latency": None,
                "error": str(e)
            }
    
    async def check_all(self) -> Dict[str, Dict[str, Any]]:
        """Run all health checks in parallel"""
        services = await asyncio.gather(
            self.check_openai(),
            self.check_qdrant(),
            self.check_mapbox(),
            self.check_postgres()
        )
        
        return {
            "openai": services[0],
            "qdrant": services[1],
            "mapbox": services[2],
            "postgres": services[3]
        }


async def check_qdrant_health() -> bool:
    """
    Quick Qdrant health check (standalone function for main.py)
    Returns True if healthy, False otherwise
    """
    try:
        from qdrant_client import QdrantClient
        
        client = QdrantClient(
            url=settings.qdrant_url,
            api_key=settings.qdrant_api_key,  # ← FIXED: Added API key
            timeout=5.0
        )
        
        # Try to list collections (lightweight operation)
        collections = client.get_collections()
        
        return True
    except Exception as e:
        print(f"⚠️ Qdrant health check failed: {e}")
        return False


async def run_health_check() -> Dict[str, Any]:
    """
    Main function to run health check and return capabilities
    """
    print("\n🏥 SERVICE HEALTH CHECK\n")
    
    checker = ServiceHealthChecker()
    service_health = await checker.check_all()
    
    # Determine capabilities
    capabilities = {
        "semantic_search": service_health["openai"]["available"] and service_health["qdrant"]["available"],
        "visual_search": service_health["openai"]["available"] and service_health["postgres"]["available"],
        "geospatial_search": service_health["mapbox"]["available"] and service_health["postgres"]["available"],
        "basic_search": service_health["postgres"]["available"],
        "translation": service_health["openai"]["available"]
    }
    
    # Determine operation mode
    if not capabilities["semantic_search"] and not capabilities["visual_search"]:
        operation_mode = "minimal"
        print("⚠️ MINIMAL MODE: Only basic SQL search available")
    elif not capabilities["semantic_search"] or not capabilities["visual_search"]:
        operation_mode = "degraded"
        print("⚠️ DEGRADED MODE: Some features unavailable")
    else:
        operation_mode = "full"
        print("✅ FULL MODE: All features available")
    
    # Log health status
    for service, health in service_health.items():
        status = "✅" if health["available"] else "❌"
        latency = f"{health['latency']}ms" if health["latency"] else "DOWN"
        print(f"   {status} {service}: {latency}")
    
    print()
    
    return {
        "service_health": service_health,
        "capabilities": capabilities,
        "operation_mode": operation_mode
    }


# For testing this module directly
if __name__ == "__main__":
    result = asyncio.run(run_health_check())
    print("\n📊 Results:")
    print(f"   Operation Mode: {result['operation_mode']}")
    print(f"   Capabilities: {result['capabilities']}")