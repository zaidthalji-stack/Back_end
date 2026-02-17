"""
SENTRY ERROR TRACKING SETUP
Automatically captures all errors, tracks performance, monitors issues

Installation: pip install sentry-sdk[fastapi]
"""

# ================================================================
# STEP 1: Add to main.py (at the very top, after imports)
# ================================================================

import sentry_sdk
from sentry_sdk.integrations.fastapi import FastApiIntegration
from sentry_sdk.integrations.asyncpg import AsyncPGIntegration

# Initialize Sentry
sentry_sdk.init(
    dsn=os.getenv("SENTRY_DSN", ""),  # Get from sentry.io
    integrations=[
        FastApiIntegration(),
        AsyncPGIntegration(),
    ],
    # Performance monitoring - tracks 10% of requests
    traces_sample_rate=0.1,
    
    # Error tracking
    environment=os.getenv("ENVIRONMENT", "production"),  # or "staging", "development"
    
    # Release tracking (optional)
    release="baitak-search-engine@2.2.0",
    
    # Custom context
    before_send=lambda event, hint: event if sentry_sdk else None,
)

print("✅ Sentry error tracking initialized")


# ================================================================
# STEP 2: Add custom context to errors
# ================================================================

# In your search_endpoint function, add this:
@app.post("/search")
async def search_endpoint(request: SearchRequest):
    # Add user context for error tracking
    with sentry_sdk.push_scope() as scope:
        scope.set_user({
            "id": request.session_id,
            "language": request.language or "auto",
        })
        scope.set_tag("market_id", request.market_id or "auto")
        scope.set_tag("has_location", bool(request.user_location))
        
        try:
            # ... your existing search code ...
            pass
        except Exception as e:
            # Sentry automatically captures this
            sentry_sdk.capture_exception(e)
            raise


# ================================================================
# STEP 3: Track custom events
# ================================================================

# Track important business events
def track_search_event(query: str, results_count: int, response_time: float):
    """Track search metrics"""
    sentry_sdk.set_context("search", {
        "query_length": len(query),
        "results_count": results_count,
        "response_time_ms": response_time * 1000,
    })
    
    # Add breadcrumb
    sentry_sdk.add_breadcrumb(
        category="search",
        message=f"Search returned {results_count} results",
        level="info",
    )


# ================================================================
# SETUP INSTRUCTIONS
# ================================================================

SETUP_GUIDE = """
╔══════════════════════════════════════════════════════════════╗
║              SENTRY ERROR TRACKING SETUP                      ║
╚══════════════════════════════════════════════════════════════╝

STEP 1: Create Sentry Account
-------------------------------
1. Go to https://sentry.io
2. Sign up (free for 5,000 events/month)
3. Create new project: "Baitak Search Engine"
4. Choose platform: Python/FastAPI
5. Copy your DSN (looks like: https://xxx@sentry.io/123456)

STEP 2: Install Package
-------------------------
pip install sentry-sdk[fastapi]

STEP 3: Add to Environment
----------------------------
# Add to your .env file or environment variables:
SENTRY_DSN=https://your-dsn-here@sentry.io/123456
ENVIRONMENT=production  # or staging/development

STEP 4: Add Code to main.py
-----------------------------
Copy the initialization code above to the top of main.py

STEP 5: Test It
----------------
# Trigger a test error:
curl http://localhost:8000/test-error

# Check Sentry dashboard - you'll see:
- Error details
- Stack trace
- User context
- Request details

WHAT YOU GET:
=============
✅ Real-time error alerts (email/Slack/Discord)
✅ Stack traces with exact line numbers
✅ User context (which session/query caused error)
✅ Performance monitoring
✅ Release tracking
✅ Error frequency & trends

DASHBOARD SHOWS:
- "Translation failed 23 times in last hour"
- "Market detection error affecting Dubai users"
- "Slow query: 45s response time for complex searches"
"""

print(SETUP_GUIDE)


# ================================================================
# OPTIONAL: Add test error endpoint
# ================================================================

@app.get("/test-error")
async def test_error_endpoint():
    """Test Sentry error tracking"""
    
    # This will trigger an error that Sentry captures
    try:
        1 / 0
    except Exception as e:
        sentry_sdk.capture_exception(e)
        return {"message": "Error sent to Sentry! Check your dashboard."}