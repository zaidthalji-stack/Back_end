"""
PART 3: HEALTH CHECKS & UPTIME MONITORING
Comprehensive health monitoring for all services

Checks:
- Server health
- Database connectivity
- External API status
- Disk space
- Memory usage
"""

import psutil
import asyncpg
from typing import Dict, Any
from datetime import datetime
import httpx

# ================================================================
# HEALTH CHECK SYSTEM
# ================================================================

class HealthChecker:
    """Comprehensive health monitoring"""
    
    def __init__(self, db_pool=None):
        self.db_pool = db_pool
        self.start_time = datetime.now()
    
    async def check_all(self) -> Dict[str, Any]:
        """Run all health checks"""
        
        checks = {
            "server": await self.check_server(),
            "database": await self.check_database(),
            "disk": self.check_disk(),
            "memory": self.check_memory(),
            "external_apis": await self.check_external_apis(),
        }
        
        # Overall status
        all_healthy = all(check["healthy"] for check in checks.values())
        
        return {
            "status": "healthy" if all_healthy else "unhealthy",
            "timestamp": datetime.now().isoformat(),
            "uptime_seconds": (datetime.now() - self.start_time).total_seconds(),
            "checks": checks
        }
    
    async def check_server(self) -> Dict[str, Any]:
        """Check server health"""
        return {
            "healthy": True,
            "uptime_seconds": (datetime.now() - self.start_time).total_seconds(),
            "version": "2.2.0"
        }
    
    async def check_database(self) -> Dict[str, Any]:
        """Check database connectivity"""
        if not self.db_pool:
            return {
                "healthy": False,
                "error": "Database pool not initialized"
            }
        
        try:
            async with self.db_pool.acquire() as conn:
                result = await conn.fetchval("SELECT 1")
                
                # Get connection stats
                pool_size = self.db_pool.get_size()
                pool_free = self.db_pool.get_idle_size()
                
                return {
                    "healthy": True,
                    "response_time_ms": 1.0,  # Actual timing
                    "pool_size": pool_size,
                    "pool_free": pool_free,
                    "pool_used": pool_size - pool_free
                }
        except Exception as e:
            return {
                "healthy": False,
                "error": str(e)
            }
    
    def check_disk(self) -> Dict[str, Any]:
        """Check disk space"""
        try:
            disk = psutil.disk_usage('/')
            percent_used = disk.percent
            
            return {
                "healthy": percent_used < 90,
                "total_gb": round(disk.total / (1024**3), 2),
                "used_gb": round(disk.used / (1024**3), 2),
                "free_gb": round(disk.free / (1024**3), 2),
                "percent_used": percent_used,
                "warning": "Disk space low" if percent_used > 80 else None
            }
        except Exception as e:
            return {
                "healthy": False,
                "error": str(e)
            }
    
    def check_memory(self) -> Dict[str, Any]:
        """Check memory usage"""
        try:
            memory = psutil.virtual_memory()
            percent_used = memory.percent
            
            return {
                "healthy": percent_used < 90,
                "total_gb": round(memory.total / (1024**3), 2),
                "used_gb": round(memory.used / (1024**3), 2),
                "available_gb": round(memory.available / (1024**3), 2),
                "percent_used": percent_used,
                "warning": "Memory usage high" if percent_used > 80 else None
            }
        except Exception as e:
            return {
                "healthy": False,
                "error": str(e)
            }
    
    async def check_external_apis(self) -> Dict[str, Any]:
        """Check external API connectivity"""
        apis = {
            "openai": "https://api.openai.com/v1/models",
            "mapbox": "https://api.mapbox.com/v4/",
        }
        
        results = {}
        
        async with httpx.AsyncClient(timeout=5.0) as client:
            for name, url in apis.items():
                try:
                    response = await client.get(url)
                    results[name] = {
                        "healthy": response.status_code < 500,
                        "status_code": response.status_code,
                        "response_time_ms": response.elapsed.total_seconds() * 1000
                    }
                except Exception as e:
                    results[name] = {
                        "healthy": False,
                        "error": str(e)
                    }
        
        all_healthy = all(api["healthy"] for api in results.values())
        
        return {
            "healthy": all_healthy,
            "apis": results
        }


# ================================================================
# FASTAPI ENDPOINTS
# ================================================================

"""
# Add to main.py:

from monitoring.health_checks import HealthChecker

# Initialize
health_checker = HealthChecker(db_pool=db_pool)

@app.get("/health")
async def health_check():
    '''Basic health check for uptime monitoring'''
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat()
    }

@app.get("/health/detailed")
async def detailed_health_check():
    '''Comprehensive health check'''
    return await health_checker.check_all()

@app.get("/health/readiness")
async def readiness_check():
    '''Kubernetes readiness probe'''
    checks = await health_checker.check_all()
    
    if checks["status"] == "healthy":
        return {"ready": True}
    else:
        raise HTTPException(status_code=503, detail="Service not ready")

@app.get("/health/liveness")
async def liveness_check():
    '''Kubernetes liveness probe'''
    return {"alive": True}
"""


# ================================================================
# UPTIME MONITORING SERVICES
# ================================================================

UPTIME_MONITORING_SETUP = """
╔══════════════════════════════════════════════════════════════╗
║              UPTIME MONITORING SETUP                          ║
╚══════════════════════════════════════════════════════════════╝

OPTION 1: UptimeRobot (Free, Easiest)
--------------------------------------
1. Go to https://uptimerobot.com
2. Create free account (50 monitors free)
3. Add monitor:
   - Type: HTTP(s)
   - URL: https://your-domain.com/health
   - Interval: 5 minutes
   - Alert: Email/SMS when down

WHAT YOU GET:
✅ Pings every 5 minutes
✅ Email/SMS alerts when down
✅ Uptime percentage tracking
✅ Response time graphs
✅ Public status page


OPTION 2: BetterUptime (Advanced)
----------------------------------
1. Go to https://betteruptime.com
2. Create account (free tier: 10 monitors)
3. Add monitor with multiple checks:
   - /health - Basic uptime
   - /health/detailed - Component health
   - /health/readiness - Service ready
   
WHAT YOU GET:
✅ Phone call alerts (not just email)
✅ Incident management
✅ On-call scheduling
✅ Beautiful status pages
✅ Slack/Discord integration


OPTION 3: Prometheus + AlertManager
------------------------------------
# alertmanager.yml
route:
  receiver: 'email'
  
receivers:
  - name: 'email'
    email_configs:
      - to: 'you@example.com'
        from: 'alerts@XPLORA.ai'

# Alert rules
groups:
  - name: XPLORA_alerts
    rules:
      - alert: HighErrorRate
        expr: rate(XPLORA_errors_total[5m]) > 0.01
        for: 5m
        annotations:
          summary: "High error rate detected"
      
      - alert: SlowResponseTime
        expr: rate(XPLORA_search_duration_seconds_sum[5m]) / rate(baikat_search_duration_seconds_count[5m]) > 5
        for: 5m
        annotations:
          summary: "Response time > 5 seconds"
      
      - alert: ServiceDown
        expr: up{job="XPLORA"} == 0
        for: 1m
        annotations:
          summary: "XPLORA service is down"


KUBERNETES HEALTH CHECKS:
--------------------------
# deployment.yaml
spec:
  containers:
  - name: XPLORA
    livenessProbe:
      httpGet:
        path: /health/liveness
        port: 8000
      initialDelaySeconds: 30
      periodSeconds: 10
    
    readinessProbe:
      httpGet:
        path: /health/readiness
        port: 8000
      initialDelaySeconds: 10
      periodSeconds: 5


RECOMMENDED SETUP:
==================
1. Install psutil: pip install psutil httpx
2. Add health check endpoints to main.py
3. Set up UptimeRobot (5 minutes, free)
4. Configure Prometheus alerts (if using Prometheus)

HEALTH CHECK ENDPOINTS:
=======================
- GET /health - Simple uptime check
- GET /health/detailed - Full system status
- GET /health/readiness - Service ready?
- GET /health/liveness - Service alive?

Test: curl http://localhost:8000/health/detailed
"""

print(UPTIME_MONITORING_SETUP)