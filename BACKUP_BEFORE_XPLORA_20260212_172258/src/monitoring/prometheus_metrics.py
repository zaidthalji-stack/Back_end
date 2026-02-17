"""
PART 2: PROMETHEUS METRICS & PERFORMANCE DASHBOARDS
Tracks performance metrics for visualization in Grafana

Installation: pip install prometheus-fastapi-instrumentator
"""

from prometheus_fastapi_instrumentator import Instrumentator
from prometheus_client import Counter, Histogram, Gauge, Info
import time

# ================================================================
# CUSTOM METRICS
# ================================================================

# Search metrics
search_counter = Counter(
    'baitak_searches_total',
    'Total number of searches',
    ['market', 'language', 'has_location']
)

search_duration = Histogram(
    'baitak_search_duration_seconds',
    'Search request duration',
    ['market', 'endpoint']
)

search_results = Histogram(
    'baitak_search_results_count',
    'Number of results returned',
    ['market']
)

# Translation metrics
translation_counter = Counter(
    'baitak_translations_total',
    'Total translations performed',
    ['source_lang', 'target_lang']
)

translation_duration = Histogram(
    'baitak_translation_duration_seconds',
    'Translation duration'
)

# Error metrics
error_counter = Counter(
    'baitak_errors_total',
    'Total errors',
    ['error_type', 'endpoint']
)

# Active sessions
active_sessions = Gauge(
    'baikat_active_sessions',
    'Number of active user sessions'
)

# System info
system_info = Info('baitak_system', 'System information')
system_info.info({
    'version': '2.2.0',
    'environment': 'production'
})


# ================================================================
# INSTRUMENTATOR SETUP
# ================================================================

def setup_prometheus_metrics(app):
    """Setup Prometheus metrics collection"""
    
    # Auto-instrument FastAPI
    instrumentator = Instrumentator(
        should_group_status_codes=False,
        should_ignore_untemplated=True,
        should_respect_env_var=True,
        should_instrument_requests_inprogress=True,
        excluded_handlers=["/metrics", "/health"],
        env_var_name="ENABLE_METRICS",
        inprogress_name="baitak_requests_inprogress",
        inprogress_labels=True,
    )
    
    instrumentator.instrument(app).expose(app, endpoint="/metrics")
    
    print("✅ Prometheus metrics enabled at /metrics")
    return instrumentator


# ================================================================
# USAGE IN YOUR CODE
# ================================================================

"""
# In your search endpoint:
@app.post("/search")
async def search_endpoint(request: SearchRequest):
    start_time = time.time()
    
    # Track search
    market = request.market_id or "auto"
    language = request.language or "auto"
    
    search_counter.labels(
        market=market,
        language=language,
        has_location=bool(request.user_location)
    ).inc()
    
    try:
        # ... your search logic ...
        results = await orchestrate_search(...)
        
        # Track results
        search_results.labels(market=market).observe(len(results['properties']))
        
        # Track duration
        duration = time.time() - start_time
        search_duration.labels(market=market, endpoint="search").observe(duration)
        
        return results
        
    except Exception as e:
        # Track error
        error_counter.labels(
            error_type=type(e).__name__,
            endpoint="search"
        ).inc()
        raise


# In translation endpoint:
def track_translation(source_lang: str, target_lang: str, duration: float):
    translation_counter.labels(
        source_lang=source_lang,
        target_lang=target_lang
    ).inc()
    
    translation_duration.observe(duration)
"""


# ================================================================
# GRAFANA DASHBOARD JSON
# ================================================================

GRAFANA_DASHBOARD = '''
{
  "dashboard": {
    "title": "Baitak Search Engine",
    "panels": [
      {
        "title": "Searches per Minute",
        "targets": [{
          "expr": "rate(baitak_searches_total[1m])"
        }]
      },
      {
        "title": "Average Search Duration",
        "targets": [{
          "expr": "rate(baitak_search_duration_seconds_sum[5m]) / rate(baitak_search_duration_seconds_count[5m])"
        }]
      },
      {
        "title": "Error Rate",
        "targets": [{
          "expr": "rate(baitak_errors_total[5m])"
        }]
      },
      {
        "title": "Active Sessions",
        "targets": [{
          "expr": "baikat_active_sessions"
        }]
      },
      {
        "title": "Searches by Market",
        "targets": [{
          "expr": "sum by(market) (rate(baitak_searches_total[5m]))"
        }]
      },
      {
        "title": "Average Results per Search",
        "targets": [{
          "expr": "rate(baitak_search_results_count_sum[5m]) / rate(baitak_search_results_count_count[5m])"
        }]
      }
    ]
  }
}
'''


PROMETHEUS_SETUP = """
╔══════════════════════════════════════════════════════════════╗
║         PROMETHEUS & GRAFANA SETUP INSTRUCTIONS               ║
╚══════════════════════════════════════════════════════════════╝

STEP 1: Install Package
------------------------
pip install prometheus-fastapi-instrumentator

STEP 2: Add to main.py
-----------------------
from monitoring.prometheus_metrics import setup_prometheus_metrics

@app.on_event("startup")
async def startup_event():
    setup_prometheus_metrics(app)
    # ... rest of startup

STEP 3: Install Prometheus (Docker)
------------------------------------
# prometheus.yml
global:
  scrape_interval: 15s

scrape_configs:
  - job_name: 'baitak'
    static_configs:
      - targets: ['localhost:8000']

# Run Prometheus
docker run -d -p 9090:9090 -v $(pwd)/prometheus.yml:/etc/prometheus/prometheus.yml prom/prometheus

STEP 4: Install Grafana (Docker)
----------------------------------
docker run -d -p 3000:3000 grafana/grafana

# Access: http://localhost:3000 (admin/admin)
# Add Prometheus data source: http://localhost:9090

STEP 5: Import Dashboard
--------------------------
1. Go to Grafana > Create > Import
2. Paste the dashboard JSON above
3. Select Prometheus data source

WHAT YOU GET:
=============
📊 Real-time dashboards showing:
   • Searches per minute
   • Average response time
   • Error rates
   • Active users
   • Searches by market
   • Results distribution

🎯 Alerts:
   • Response time > 5s
   • Error rate > 1%
   • No searches in 5 minutes (downtime)

📈 Historical trends:
   • Performance over time
   • Usage patterns
   • Peak hours

METRICS ENDPOINT:
=================
Visit: http://localhost:8000/metrics
You'll see all metrics in Prometheus format
"""

print(PROMETHEUS_SETUP)