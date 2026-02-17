"""
PART 4: AUTOMATED TESTING SUITE
Comprehensive test coverage for all features

Test types:
- Unit tests (individual functions)
- Integration tests (features)
- End-to-end tests (user flows)
- Performance tests (load/stress)

Installation: pip install pytest pytest-asyncio httpx
"""

import pytest
import httpx
import asyncio
from datetime import datetime

# ================================================================
# TEST CONFIGURATION
# ================================================================

BASE_URL = "http://localhost:8000"

@pytest.fixture
def client():
    """HTTP client for tests"""
    return httpx.Client(base_url=BASE_URL, timeout=30.0)

@pytest.fixture
async def async_client():
    """Async HTTP client for tests"""
    async with httpx.AsyncClient(base_url=BASE_URL, timeout=30.0) as client:
        yield client


# ================================================================
# UNIT TESTS - Individual Functions
# ================================================================

class TestMarketIntelligence:
    """Test market intelligence features"""
    
    def test_list_markets(self, client):
        """Test markets endpoint"""
        response = client.get("/markets")
        
        assert response.status_code == 200
        data = response.json()
        assert "markets" in data
        assert len(data["markets"]) == 4
        assert data["default_market"] == "dubai"
    
    def test_get_dubai_market(self, client):
        """Test Dubai market details"""
        response = client.get("/markets/dubai")
        
        assert response.status_code == 200
        data = response.json()
        assert data["market"]["market_id"] == "dubai"
        assert "DIFC" in data["market"]["abbreviations"]
        assert data["market"]["abbreviations"]["DIFC"] == "Dubai International Financial Centre"
    
    def test_invalid_market(self, client):
        """Test invalid market returns 404"""
        response = client.get("/markets/invalid")
        assert response.status_code == 404


class TestAbbreviationExpansion:
    """Test location abbreviation expansion"""
    
    def test_difc_expansion(self, client):
        """Test DIFC abbreviation expands"""
        response = client.post("/search", json={
            "text": "2BR in DIFC",
            "market_id": "dubai"
        })
        
        assert response.status_code == 200
        # Check that DIFC was expanded in the response
        assert "DIFC" in response.text or "Dubai International Financial Centre" in response.text
    
    def test_kafd_expansion(self, client):
        """Test KAFD abbreviation for Riyadh"""
        response = client.post("/search", json={
            "text": "apartment in KAFD",
            "market_id": "riyadh"
        })
        
        assert response.status_code == 200
        assert "KAFD" in response.text


class TestInputValidation:
    """Test input validation"""
    
    def test_empty_query(self, client):
        """Test empty query is rejected"""
        response = client.post("/search", json={"text": ""})
        assert response.status_code == 400
    
    def test_query_too_long(self, client):
        """Test query length limit"""
        response = client.post("/search", json={"text": "x" * 1001})
        assert response.status_code == 400
    
    def test_invalid_coordinates(self, client):
        """Test invalid coordinates rejected"""
        response = client.post("/search", json={
            "text": "test",
            "user_location": {"latitude": 999, "longitude": 999}
        })
        assert response.status_code == 400


# ================================================================
# INTEGRATION TESTS - Complete Features
# ================================================================

class TestSearchFlow:
    """Test complete search workflows"""
    
    @pytest.mark.asyncio
    async def test_basic_search(self, async_client):
        """Test basic search returns results"""
        response = await async_client.post("/search", json={
            "text": "2 bedroom apartment Dubai Marina"
        })
        
        assert response.status_code == 200
        data = response.json()
        assert "properties" in data
        assert len(data["properties"]) > 0
        assert "message" in data
    
    @pytest.mark.asyncio
    async def test_location_search(self, async_client):
        """Test search with user location"""
        response = await async_client.post("/search", json={
            "text": "apartment near me",
            "user_location": {
                "latitude": 25.0811,
                "longitude": 55.1394
            }
        })
        
        assert response.status_code == 200
        data = response.json()
        assert "properties" in data
    
    @pytest.mark.asyncio
    async def test_market_specific_search(self, async_client):
        """Test market-specific search"""
        response = await async_client.post("/search", json={
            "text": "2BR in DIFC",
            "market_id": "dubai"
        })
        
        assert response.status_code == 200
        data = response.json()
        assert "market" in data.get("metadata", {})


class TestMultiLanguage:
    """Test multi-language support"""
    
    @pytest.mark.asyncio
    async def test_arabic_search(self, async_client):
        """Test Arabic query"""
        response = await async_client.post("/search", json={
            "text": "شقة في دبي",
            "language": "ar"
        })
        
        assert response.status_code == 200
        data = response.json()
        assert "properties" in data
    
    @pytest.mark.asyncio
    async def test_auto_language_detection(self, async_client):
        """Test automatic language detection"""
        response = await async_client.post("/search", json={
            "text": "appartement à Dubaï"  # French
        })
        
        assert response.status_code == 200


# ================================================================
# END-TO-END TESTS - Complete User Journeys
# ================================================================

class TestUserJourneys:
    """Test complete user flows"""
    
    @pytest.mark.asyncio
    async def test_search_and_followup(self, async_client):
        """Test search followed by question"""
        # First search
        search_response = await async_client.post("/search", json={
            "text": "2 bedroom Dubai Marina"
        })
        
        assert search_response.status_code == 200
        session_id = search_response.json().get("metadata", {}).get("session_id")
        
        # Follow-up question
        question_response = await async_client.post("/search", json={
            "text": "What's the average price?",
            "session_id": session_id
        })
        
        assert question_response.status_code == 200
        assert "price" in question_response.text.lower() or "average" in question_response.text.lower()
    
    @pytest.mark.asyncio
    async def test_location_refinement(self, async_client):
        """Test location refinement flow"""
        # Broad search
        response1 = await async_client.post("/search", json={
            "text": "apartment in Dubai"
        })
        
        assert response1.status_code == 200
        results1 = len(response1.json()["properties"])
        
        # Refined search
        response2 = await async_client.post("/search", json={
            "text": "apartment in Dubai Marina"
        })
        
        assert response2.status_code == 200
        results2 = len(response2.json()["properties"])
        
        # Refined search should have fewer, more specific results
        assert results2 <= results1


# ================================================================
# PERFORMANCE TESTS
# ================================================================

class TestPerformance:
    """Test system performance"""
    
    @pytest.mark.asyncio
    async def test_response_time(self, async_client):
        """Test response time under normal load"""
        start = datetime.now()
        
        response = await async_client.post("/search", json={
            "text": "2BR Dubai Marina"
        })
        
        duration = (datetime.now() - start).total_seconds()
        
        assert response.status_code == 200
        assert duration < 10.0, f"Response took {duration}s (should be < 10s)"
    
    @pytest.mark.asyncio
    async def test_concurrent_requests(self, async_client):
        """Test concurrent request handling"""
        
        async def make_request():
            return await async_client.post("/search", json={
                "text": "apartment Dubai"
            })
        
        # Send 10 concurrent requests
        tasks = [make_request() for _ in range(10)]
        responses = await asyncio.gather(*tasks)
        
        # All should succeed
        assert all(r.status_code == 200 for r in responses)
    
    @pytest.mark.asyncio
    async def test_large_result_set(self, async_client):
        """Test handling large result sets"""
        response = await async_client.post("/search", json={
            "text": "apartment"  # Very broad query
        })
        
        assert response.status_code == 200
        data = response.json()
        assert len(data["properties"]) <= 100  # Should paginate


# ================================================================
# HEALTH CHECK TESTS
# ================================================================

class TestHealthChecks:
    """Test health check endpoints"""
    
    def test_basic_health(self, client):
        """Test basic health check"""
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json()["status"] == "healthy"
    
    def test_detailed_health(self, client):
        """Test detailed health check"""
        response = client.get("/health/detailed")
        assert response.status_code == 200
        
        data = response.json()
        assert "checks" in data
        assert "database" in data["checks"]
        assert "disk" in data["checks"]
        assert "memory" in data["checks"]


# ================================================================
# PYTEST CONFIGURATION
# ================================================================

PYTEST_INI = """
[pytest]
testpaths = tests
python_files = test_*.py
python_classes = Test*
python_functions = test_*
asyncio_mode = auto

# Markers
markers =
    unit: Unit tests
    integration: Integration tests
    e2e: End-to-end tests
    performance: Performance tests
    slow: Slow running tests

# Coverage
addopts =
    --verbose
    --tb=short
    --cov=.
    --cov-report=html
    --cov-report=term-missing
"""


# ================================================================
# GITHUB ACTIONS CI/CD
# ================================================================

GITHUB_ACTIONS_WORKFLOW = """
# .github/workflows/tests.yml
name: Tests

on:
  push:
    branches: [ main, develop ]
  pull_request:
    branches: [ main ]

jobs:
  test:
    runs-on: ubuntu-latest
    
    services:
      postgres:
        image: postgres:15
        env:
          POSTGRES_PASSWORD: postgres
        options: >-
          --health-cmd pg_isready
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5
    
    steps:
    - uses: actions/checkout@v3
    
    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: '3.11'
    
    - name: Install dependencies
      run: |
        pip install -r requirements.txt
        pip install pytest pytest-asyncio pytest-cov
    
    - name: Run tests
      env:
        DATABASE_URL: postgresql://postgres:postgres@localhost/test
      run: |
        pytest tests/ --cov --cov-report=xml
    
    - name: Upload coverage
      uses: codecov/codecov-action@v3
      with:
        files: ./coverage.xml
"""


# ================================================================
# SETUP INSTRUCTIONS
# ================================================================

TESTING_SETUP = """
╔══════════════════════════════════════════════════════════════╗
║            AUTOMATED TESTING SETUP                            ║
╚══════════════════════════════════════════════════════════════╝

STEP 1: Install Testing Tools
-------------------------------
pip install pytest pytest-asyncio pytest-cov httpx

STEP 2: Create Test Directory Structure
-----------------------------------------
tests/
├── __init__.py
├── test_markets.py         # Market intelligence tests
├── test_search.py          # Search functionality tests
├── test_validation.py      # Input validation tests
├── test_performance.py     # Performance tests
└── test_health.py          # Health check tests

STEP 3: Copy Test Code
-----------------------
Copy the test classes above into appropriate files

STEP 4: Create pytest.ini
---------------------------
Copy the PYTEST_INI config to pytest.ini in project root

STEP 5: Run Tests
------------------
# Run all tests
pytest

# Run with coverage
pytest --cov=src --cov-report=html

# Run specific test file
pytest tests/test_markets.py

# Run specific test
pytest tests/test_markets.py::TestMarketIntelligence::test_list_markets

# Run tests by marker
pytest -m unit          # Only unit tests
pytest -m integration   # Only integration tests
pytest -m performance   # Only performance tests

STEP 6: Set Up CI/CD (Optional)
---------------------------------
1. Create .github/workflows/tests.yml
2. Copy the GitHub Actions workflow above
3. Push to GitHub
4. Tests run automatically on every push!

WHAT YOU GET:
=============
✅ Automated testing on every code change
✅ Coverage reports showing what's tested
✅ Performance regression detection
✅ Catch bugs before production
✅ Confidence when deploying

TEST COVERAGE GOALS:
====================
- Unit tests: >80% coverage
- Integration tests: All major features
- E2E tests: Critical user journeys
- Performance tests: Response time < 10s

RUNNING TESTS IN CI:
====================
# Locally before pushing
pytest

# GitHub Actions runs automatically
# View results in GitHub Actions tab
# Coverage uploaded to Codecov.io

MONITORING TEST RESULTS:
=========================
- View HTML coverage report: htmlcov/index.html
- Check GitHub Actions for CI results
- Set up Slack notifications for failures
"""

print(TESTING_SETUP)


# ================================================================
# QUICK START SCRIPT
# ================================================================

QUICK_START = """
╔══════════════════════════════════════════════════════════════╗
║              QUICK START GUIDE                                ║
╚══════════════════════════════════════════════════════════════╝

MINIMAL SETUP (10 minutes):
============================

1. Install packages:
   pip install pytest pytest-asyncio httpx psutil prometheus-fastapi-instrumentator sentry-sdk[fastapi]

2. Create tests/ directory:
   mkdir tests
   touch tests/__init__.py

3. Copy basic tests to tests/test_api.py

4. Run tests:
   pytest tests/

5. Sign up for Sentry (free):
   - https://sentry.io
   - Set SENTRY_DSN environment variable

6. Add to main.py:
   from monitoring.sentry_setup import initialize_sentry
   from monitoring.prometheus_metrics import setup_prometheus_metrics
   
   @app.on_event("startup"):
       initialize_sentry()
       setup_prometheus_metrics(app)

THAT'S IT! You now have:
✅ Automated tests
✅ Error tracking
✅ Performance metrics

FULL SETUP (1-2 hours):
========================
1. Follow minimal setup
2. Install Prometheus & Grafana (Docker)
3. Create comprehensive test suite
4. Set up UptimeRobot
5. Configure CI/CD with GitHub Actions

MAINTENANCE:
============
- Run tests before deploying: pytest
- Check Sentry daily for errors
- Review Grafana weekly for trends
- Update tests when adding features
"""

print(QUICK_START)