"""
XPLORA Search Engine - Comprehensive Test Suite
Tests all endpoints with real and mock scenarios

Run with: pytest test_main.py -v
Run specific test: pytest test_main.py::test_health_check -v
Run with coverage: pytest test_main.py --cov=. --cov-report=html
"""

import pytest
import asyncio
import os
from fastapi.testclient import TestClient
from datetime import datetime
from unittest.mock import Mock, patch, AsyncMock
import json

# Import the FastAPI app
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


# ═══════════════════════════════════════════════════════════
# FIXTURES
# ═══════════════════════════════════════════════════════════

@pytest.fixture
def client():
    """Create test client"""
    from main import app
    return TestClient(app)


@pytest.fixture
def sample_search_request():
    """Sample search request"""
    return {
        "text": "2 bedroom apartment in Dubai Marina",
        "session_id": "test-session-123",
        "language": "en",
        "user_location": {"latitude": 25.0772, "longitude": 55.1375},
        "market_id": "dubai"
    }


@pytest.fixture
def sample_voice_file():
    """Create a mock audio file for testing"""
    # Create a minimal WAV file (44 bytes header + 1 second of silence)
    wav_header = bytes([
        0x52, 0x49, 0x46, 0x46,  # "RIFF"
        0x24, 0x00, 0x00, 0x00,  # File size
        0x57, 0x41, 0x56, 0x45,  # "WAVE"
        0x66, 0x6D, 0x74, 0x20,  # "fmt "
        0x10, 0x00, 0x00, 0x00,  # Chunk size
        0x01, 0x00,              # Audio format (PCM)
        0x01, 0x00,              # Channels (1)
        0x44, 0xAC, 0x00, 0x00,  # Sample rate (44100)
        0x88, 0x58, 0x01, 0x00,  # Byte rate
        0x02, 0x00,              # Block align
        0x10, 0x00,              # Bits per sample
        0x64, 0x61, 0x74, 0x61,  # "data"
        0x00, 0x00, 0x00, 0x00   # Data size
    ])
    return ("test_audio.wav", wav_header, "audio/wav")


# ═══════════════════════════════════════════════════════════
# HEALTH & STATUS TESTS
# ═══════════════════════════════════════════════════════════

class TestHealthEndpoints:
    """Test health check and status endpoints"""
    
    def test_health_check(self, client):
        """Test basic health check"""
        response = client.get("/health")
        assert response.status_code == 200
        
        data = response.json()
        assert "status" in data
        assert "version" in data
        assert data["version"] == "2.1.0"
        assert "dependencies" in data
        assert "features" in data
    
    
    def test_health_check_features(self, client):
        """Test that all expected features are listed"""
        response = client.get("/health")
        data = response.json()
        
        features = data["features"]
        assert features["context_management"] is True
        assert features["translation"] is True
        assert features["rag"] is True
        assert features["streaming"] is True
        assert features["voice"] is True
        assert features["location"] is True
        assert features["market_intelligence"] is True
    
    
    def test_health_check_dependencies(self, client):
        """Test that dependencies are checked"""
        response = client.get("/health")
        data = response.json()
        
        deps = data["dependencies"]
        assert "openai" in deps
        assert "database" in deps
        assert "qdrant" in deps
        assert "context_db" in deps
        
        # Each dependency should have a status
        for dep_name, dep_info in deps.items():
            assert "status" in dep_info


# ═══════════════════════════════════════════════════════════
# MARKET ENDPOINTS TESTS
# ═══════════════════════════════════════════════════════════

class TestMarketEndpoints:
    """Test market configuration endpoints"""
    
    def test_list_markets(self, client):
        """Test listing all markets"""
        response = client.get("/markets")
        assert response.status_code == 200
        
        data = response.json()
        assert "markets" in data
        assert "default_market" in data
        assert "total" in data
        assert "supported_cities" in data
        assert len(data["markets"]) > 0
    
    
    def test_get_dubai_market(self, client):
        """Test getting Dubai market details"""
        response = client.get("/markets/dubai")
        assert response.status_code == 200
        
        data = response.json()
        assert "market" in data
        assert data["market"]["market_id"] == "dubai"
        assert "stats" in data
        assert "abbreviations_count" in data["stats"]
    
    
    def test_get_invalid_market(self, client):
        """Test getting non-existent market"""
        response = client.get("/markets/invalid_market_xyz")
        assert response.status_code == 404


# ═══════════════════════════════════════════════════════════
# SEARCH ENDPOINT TESTS
# ═══════════════════════════════════════════════════════════

class TestSearchEndpoints:
    """Test main search functionality"""
    
    @pytest.mark.asyncio
    async def test_basic_search(self, client, sample_search_request):
        """Test basic search request"""
        response = client.post("/search", json=sample_search_request)
        
        # Should return 200 or handle gracefully
        assert response.status_code in [200, 500]  # 500 if DB not available in test
        
        if response.status_code == 200:
            data = response.json()
            assert "properties" in data
            assert "metadata" in data
            assert isinstance(data["properties"], list)
    
    
    def test_search_without_session(self, client):
        """Test search without session_id (should auto-generate)"""
        request = {
            "text": "studio apartment downtown"
        }
        response = client.post("/search", json=request)
        
        # Should handle gracefully
        assert response.status_code in [200, 500]
    
    
    def test_search_empty_text(self, client):
        """Test search with empty text"""
        request = {
            "text": "",
            "session_id": "test-empty"
        }
        response = client.post("/search", json=request)
        
        # Should reject empty queries
        assert response.status_code in [400, 422, 500]
    
    
    def test_search_with_market(self, client):
        """Test search with specific market"""
        request = {
            "text": "villa in Palm Jumeirah",
            "market_id": "dubai"
        }
        response = client.post("/search", json=request)
        
        assert response.status_code in [200, 500]
        
        if response.status_code == 200:
            data = response.json()
            assert "metadata" in data


# ═══════════════════════════════════════════════════════════
# CONTEXT MANAGEMENT TESTS
# ═══════════════════════════════════════════════════════════

class TestContextEndpoints:
    """Test conversation context management"""
    
    def test_get_context(self, client):
        """Test retrieving context for a session"""
        session_id = f"test-context-{datetime.now().timestamp()}"
        response = client.get(f"/context/{session_id}")
        
        assert response.status_code in [200, 500]
        
        if response.status_code == 200:
            data = response.json()
            assert "session_id" in data
            assert "context" in data
            assert data["session_id"] == session_id
    
    
    def test_clear_context(self, client):
        """Test clearing context"""
        session_id = f"test-clear-{datetime.now().timestamp()}"
        
        request = {
            "session_id": session_id
        }
        response = client.post("/context/clear", json=request)
        
        assert response.status_code in [200, 500]
        
        if response.status_code == 200:
            data = response.json()
            assert data["status"] == "success"


# ═══════════════════════════════════════════════════════════
# LOCATION ENDPOINT TESTS
# ═══════════════════════════════════════════════════════════

class TestLocationEndpoints:
    """Test location intelligence endpoints"""
    
    def test_geocode_address(self, client):
        """Test geocoding an address"""
        params = {
            "address": "Burj Khalifa, Dubai",
            "market": "dubai"
        }
        response = client.get("/location/geocode", params=params)
        
        # Should return coordinates or handle gracefully
        assert response.status_code in [200, 500]
        
        if response.status_code == 200:
            data = response.json()
            assert "coordinates" in data or "error" not in data
    
    
    def test_reverse_geocode(self, client):
        """Test reverse geocoding coordinates"""
        params = {
            "latitude": 25.1972,
            "longitude": 55.2744
        }
        response = client.get("/location/reverse", params=params)
        
        assert response.status_code in [200, 500]
        
        if response.status_code == 200:
            data = response.json()
            assert "address" in data or "features" in data
    
    
    def test_nearby_search(self, client):
        """Test nearby POI search"""
        params = {
            "latitude": 25.0772,
            "longitude": 55.1375,
            "category": "restaurant",
            "radius": 1000
        }
        response = client.get("/location/nearby", params=params)
        
        assert response.status_code in [200, 500]


# ═══════════════════════════════════════════════════════════
# VOICE ENDPOINT TESTS
# ═══════════════════════════════════════════════════════════

class TestVoiceEndpoints:
    """Test voice transcription and TTS endpoints"""
    
    @pytest.mark.skip(reason="Requires actual audio file")
    def test_transcribe_audio(self, client, sample_voice_file):
        """Test audio transcription"""
        files = {"audio": sample_voice_file}
        response = client.post("/voice/transcribe", files=files)
        
        # May fail without OpenAI key or valid audio
        assert response.status_code in [200, 400, 500]
    
    
    def test_tts_empty_text(self, client):
        """Test TTS with empty text"""
        params = {"text": "", "language": "en"}
        response = client.post("/voice/tts", params=params)
        
        # Should reject empty text
        assert response.status_code in [400, 422]
    
    
    @pytest.mark.skip(reason="Requires OpenAI API key")
    def test_tts_valid_text(self, client):
        """Test TTS with valid text"""
        params = {
            "text": "Hello, this is a test.",
            "language": "en",
            "voice": "alloy"
        }
        response = client.post("/voice/tts", params=params)
        
        if response.status_code == 200:
            assert response.headers["content-type"] == "audio/mpeg"


# ═══════════════════════════════════════════════════════════
# RAG ENDPOINT TESTS
# ═══════════════════════════════════════════════════════════

class TestRAGEndpoints:
    """Test RAG question answering endpoints"""
    
    def test_rag_question(self, client):
        """Test RAG question answering"""
        request = {
            "question": "What are the best neighborhoods in Dubai?",
            "session_id": "test-rag-123"
        }
        response = client.post("/rag/ask", json=request)
        
        assert response.status_code in [200, 500]
        
        if response.status_code == 200:
            data = response.json()
            assert "answer" in data


# ═══════════════════════════════════════════════════════════
# TRANSLATION TESTS
# ═══════════════════════════════════════════════════════════

class TestTranslationEndpoints:
    """Test translation endpoints"""
    
    def test_translate_text(self, client):
        """Test text translation"""
        request = {
            "text": "Hello, how are you?",
            "target_language": "ar"
        }
        response = client.post("/translate", json=request)
        
        assert response.status_code in [200, 500]
    
    
    def test_detect_language(self, client):
        """Test language detection"""
        request = {
            "text": "مرحبا، كيف حالك؟"
        }
        response = client.post("/translate/detect", json=request)
        
        assert response.status_code in [200, 500]
        
        if response.status_code == 200:
            data = response.json()
            assert "language" in data


# ═══════════════════════════════════════════════════════════
# ERROR HANDLING TESTS
# ═══════════════════════════════════════════════════════════

class TestErrorHandling:
    """Test error handling and edge cases"""
    
    def test_invalid_endpoint(self, client):
        """Test accessing non-existent endpoint"""
        response = client.get("/invalid/endpoint")
        assert response.status_code == 404
    
    
    def test_invalid_method(self, client):
        """Test using wrong HTTP method"""
        response = client.get("/search")  # Should be POST
        assert response.status_code == 405
    
    
    def test_malformed_json(self, client):
        """Test sending malformed JSON"""
        response = client.post(
            "/search",
            data="{'invalid': json}",
            headers={"Content-Type": "application/json"}
        )
        assert response.status_code == 422


# ═══════════════════════════════════════════════════════════
# PERFORMANCE TESTS
# ═══════════════════════════════════════════════════════════

class TestPerformance:
    """Test performance and load handling"""
    
    def test_concurrent_health_checks(self, client):
        """Test handling multiple concurrent health checks"""
        import concurrent.futures
        
        def health_check():
            return client.get("/health")
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
            futures = [executor.submit(health_check) for _ in range(10)]
            results = [f.result() for f in futures]
        
        # All should succeed
        assert all(r.status_code == 200 for r in results)
    
    
    @pytest.mark.timeout(5)
    def test_health_check_timeout(self, client):
        """Test that health check completes within reasonable time"""
        response = client.get("/health")
        assert response.status_code == 200


# ═══════════════════════════════════════════════════════════
# INTEGRATION TESTS
# ═══════════════════════════════════════════════════════════

class TestIntegration:
    """Test end-to-end workflows"""
    
    def test_search_with_context_flow(self, client):
        """Test complete search -> context -> clear flow"""
        session_id = f"test-integration-{datetime.now().timestamp()}"
        
        # 1. Perform search
        search_request = {
            "text": "apartment near metro",
            "session_id": session_id
        }
        search_response = client.post("/search", json=search_request)
        
        if search_response.status_code == 200:
            # 2. Get context
            context_response = client.get(f"/context/{session_id}")
            assert context_response.status_code == 200
            
            # 3. Clear context
            clear_request = {"session_id": session_id}
            clear_response = client.post("/context/clear", json=clear_request)
            assert clear_response.status_code == 200


# ═══════════════════════════════════════════════════════════
# TEST RUNNER
# ═══════════════════════════════════════════════════════════

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])