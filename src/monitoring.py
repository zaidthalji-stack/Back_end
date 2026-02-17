"""
XPLORA Search Engine - Monitoring Module
Sentry error tracking and Prometheus metrics (optional, non-invasive)

This module can be imported and enabled without breaking existing functionality.
All monitoring is controlled via environment variables.
"""

import os
import time
import functools
from typing import Optional, Dict, Any, Callable
from contextlib import asynccontextmanager

# ═══════════════════════════════════════════════════════════
# CONFIGURATION
# ═══════════════════════════════════════════════════════════

SENTRY_ENABLED = os.getenv("SENTRY_ENABLED", "false").lower() == "true"
SENTRY_DSN = os.getenv("SENTRY_DSN", "")
PROMETHEUS_ENABLED = os.getenv("PROMETHEUS_ENABLED", "false").lower() == "true"
ENVIRONMENT = os.getenv("ENVIRONMENT", "production")

# ═══════════════════════════════════════════════════════════
# SENTRY SETUP
# ═══════════════════════════════════════════════════════════

sentry_sdk = None
if SENTRY_ENABLED and SENTRY_DSN:
    try:
        import sentry_sdk
        from sentry_sdk.integrations.fastapi import FastApiIntegration
        from sentry_sdk.integrations.starlette import StarletteIntegration
        
        sentry_sdk.init(
            dsn=SENTRY_DSN,
            environment=ENVIRONMENT,
            traces_sample_rate=0.1,  # 10% of transactions for performance monitoring
            profiles_sample_rate=0.1,  # 10% for profiling
            integrations=[
                StarletteIntegration(),
                FastApiIntegration(),
            ],
            # Custom error filtering
            before_send=lambda event, hint: event if event.get("level") != "info" else None,
        )
        print(f"✅ Sentry initialized (environment: {ENVIRONMENT})")
    except ImportError:
        print("⚠️  Sentry SDK not installed. Run: pip install sentry-sdk")
        SENTRY_ENABLED = False
    except Exception as e:
        print(f"⚠️  Sentry initialization failed: {str(e)}")
        SENTRY_ENABLED = False
else:
    print("ℹ️  Sentry monitoring disabled (set SENTRY_ENABLED=true to enable)")


# ═══════════════════════════════════════════════════════════
# PROMETHEUS SETUP
# ═══════════════════════════════════════════════════════════

if PROMETHEUS_ENABLED:
    try:
        from prometheus_client import Counter, Histogram, Gauge, generate_latest, CONTENT_TYPE_LATEST
        
        # Request metrics
        request_count = Counter(
            'XPLORA_requests_total',
            'Total request count',
            ['method', 'endpoint', 'status']
        )
        
        request_duration = Histogram(
            'XPLORA_request_duration_seconds',
            'Request duration in seconds',
            ['method', 'endpoint']
        )
        
        # Search metrics
        search_count = Counter(
            'XPLORA_searches_total',
            'Total search count',
            ['language', 'has_location', 'market']
        )
        
        search_results = Histogram(
            'XPLORA_search_results',
            'Number of results per search',
            buckets=[0, 1, 5, 10, 20, 50, 100]
        )
        
        search_duration = Histogram(
            'XPLORA_search_duration_seconds',
            'Search execution time',
            buckets=[0.1, 0.5, 1.0, 2.0, 5.0, 10.0]
        )
        
        # Voice metrics
        voice_transcriptions = Counter(
            'XPLORA_voice_transcriptions_total',
            'Total voice transcriptions',
            ['language', 'status']
        )
        
        voice_duration = Histogram(
            'XPLORA_voice_duration_seconds',
            'Voice transcription duration'
        )
        
        # Database metrics
        db_query_count = Counter(
            'XPLORA_db_queries_total',
            'Total database queries',
            ['operation', 'status']
        )
        
        db_query_duration = Histogram(
            'XPLORA_db_query_duration_seconds',
            'Database query duration'
        )
        
        # Active sessions
        active_sessions = Gauge(
            'XPLORA_active_sessions',
            'Number of active sessions'
        )
        
        # Error metrics
        error_count = Counter(
            'XPLORA_errors_total',
            'Total errors',
            ['endpoint', 'error_type']
        )
        
        print("✅ Prometheus metrics initialized")
        
    except ImportError:
        print("⚠️  Prometheus client not installed. Run: pip install prometheus-client")
        PROMETHEUS_ENABLED = False
    except Exception as e:
        print(f"⚠️  Prometheus initialization failed: {str(e)}")
        PROMETHEUS_ENABLED = False
else:
    print("ℹ️  Prometheus monitoring disabled (set PROMETHEUS_ENABLED=true to enable)")


# ═══════════════════════════════════════════════════════════
# MONITORING DECORATORS
# ═══════════════════════════════════════════════════════════

def track_endpoint(endpoint_name: str):
    """
    Decorator to track endpoint performance and errors
    Safe to use even if monitoring is disabled
    """
    def decorator(func: Callable):
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            start_time = time.time()
            status = "success"
            error_type = None
            
            try:
                result = await func(*args, **kwargs)
                return result
                
            except Exception as e:
                status = "error"
                error_type = type(e).__name__
                
                # Log to Sentry if enabled
                if SENTRY_ENABLED and sentry_sdk:
                    sentry_sdk.capture_exception(e)
                
                # Track error in Prometheus if enabled
                if PROMETHEUS_ENABLED:
                    error_count.labels(
                        endpoint=endpoint_name,
                        error_type=error_type
                    ).inc()
                
                raise
                
            finally:
                duration = time.time() - start_time
                
                # Track in Prometheus if enabled
                if PROMETHEUS_ENABLED:
                    request_duration.labels(
                        method="POST",
                        endpoint=endpoint_name
                    ).observe(duration)
                    
                    request_count.labels(
                        method="POST",
                        endpoint=endpoint_name,
                        status=status
                    ).inc()
        
        return wrapper
    return decorator


def track_search(func: Callable):
    """Track search-specific metrics"""
    @functools.wraps(func)
    async def wrapper(*args, **kwargs):
        start_time = time.time()
        
        try:
            result = await func(*args, **kwargs)
            
            # Extract search metadata
            if PROMETHEUS_ENABLED and isinstance(result, dict):
                # Track search metrics
                search_count.labels(
                    language=result.get("metadata", {}).get("language", "unknown"),
                    has_location=str(bool(result.get("metadata", {}).get("location_used"))),
                    market=result.get("metadata", {}).get("market", "unknown")
                ).inc()
                
                # Track result count
                properties = result.get("properties", [])
                search_results.observe(len(properties))
                
                # Track duration
                duration = time.time() - start_time
                search_duration.observe(duration)
            
            return result
            
        except Exception as e:
            if SENTRY_ENABLED and sentry_sdk:
                sentry_sdk.capture_exception(e)
            raise
    
    return wrapper


def track_voice(operation: str):
    """Track voice operation metrics"""
    def decorator(func: Callable):
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            start_time = time.time()
            status = "success"
            language = "unknown"
            
            try:
                result = await func(*args, **kwargs)
                
                # Extract language if available
                if isinstance(result, dict):
                    language = result.get("language", "unknown")
                
                return result
                
            except Exception as e:
                status = "error"
                if SENTRY_ENABLED and sentry_sdk:
                    sentry_sdk.capture_exception(e)
                raise
                
            finally:
                if PROMETHEUS_ENABLED:
                    duration = time.time() - start_time
                    voice_duration.observe(duration)
                    voice_transcriptions.labels(
                        language=language,
                        status=status
                    ).inc()
        
        return wrapper
    return decorator


# ═══════════════════════════════════════════════════════════
# DATABASE MONITORING
# ═══════════════════════════════════════════════════════════

@asynccontextmanager
async def track_db_query(operation: str):
    """Context manager for tracking database queries"""
    start_time = time.time()
    status = "success"
    
    try:
        yield
    except Exception as e:
        status = "error"
        if SENTRY_ENABLED and sentry_sdk:
            sentry_sdk.capture_exception(e)
        raise
    finally:
        if PROMETHEUS_ENABLED:
            duration = time.time() - start_time
            db_query_duration.observe(duration)
            db_query_count.labels(
                operation=operation,
                status=status
            ).inc()


# ═══════════════════════════════════════════════════════════
# CONTEXT CAPTURE
# ═══════════════════════════════════════════════════════════

def capture_context(session_id: Optional[str] = None, **extra_data):
    """
    Capture additional context for error reporting
    Safe to call even if Sentry is disabled
    """
    if SENTRY_ENABLED and sentry_sdk:
        with sentry_sdk.configure_scope() as scope:
            if session_id:
                scope.set_tag("session_id", session_id)
            
            for key, value in extra_data.items():
                scope.set_context(key, value if isinstance(value, dict) else {"value": value})


# ═══════════════════════════════════════════════════════════
# HEALTH STATUS
# ═══════════════════════════════════════════════════════════

def get_monitoring_status() -> Dict[str, Any]:
    """Get current monitoring status"""
    return {
        "sentry": {
            "enabled": SENTRY_ENABLED,
            "configured": bool(SENTRY_DSN),
            "environment": ENVIRONMENT
        },
        "prometheus": {
            "enabled": PROMETHEUS_ENABLED
        }
    }


# ═══════════════════════════════════════════════════════════
# PROMETHEUS METRICS ENDPOINT
# ═══════════════════════════════════════════════════════════

def get_metrics():
    """
    Generate Prometheus metrics
    Returns None if Prometheus is disabled
    """
    if not PROMETHEUS_ENABLED:
        return None
    
    try:
        from prometheus_client import generate_latest, CONTENT_TYPE_LATEST
        return generate_latest(), CONTENT_TYPE_LATEST
    except Exception as e:
        print(f"⚠️  Failed to generate metrics: {str(e)}")
        return None