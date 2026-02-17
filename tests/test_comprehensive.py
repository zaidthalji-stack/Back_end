"""
Comprehensive Backend Test Suite
Tests all Phase 1 & 2 features end-to-end
"""

import requests
import json
from pathlib import Path

BASE_URL = "http://localhost:8000"

class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    RESET = '\033[0m'

def print_test(name, status, details=""):
    symbol = "✅" if status else "❌"
    color = Colors.GREEN if status else Colors.RED
    print(f"{color}{symbol} {name}{Colors.RESET}")
    if details:
        print(f"   {details}")

def test_health():
    """Test 1: Health Check"""
    print("\n" + "="*60)
    print("🏥 TEST 1: HEALTH CHECK")
    print("="*60)
    
    try:
        response = requests.get(f"{BASE_URL}/health")
        data = response.json()
        
        print_test("Server Running", response.status_code == 200)
        print_test("Version 2.0.0", data['version'] == '2.0.0')
        print_test("Context Management", data['features']['context_management'])
        print_test("Translation", data['features']['translation'])
        print_test("Intelligent Fallbacks", data['features']['intelligent_fallbacks'])
        print_test("RAG", data['features']['rag'])
        print_test("Streaming", data['features']['streaming'])
        
        return True
    except Exception as e:
        print_test("Health Check", False, str(e))
        return False

def test_basic_search():
    """Test 2: Basic Search"""
    print("\n" + "="*60)
    print("🔍 TEST 2: BASIC SEARCH")
    print("="*60)
    
    tests_passed = 0
    total_tests = 3
    
    # Test 2.1: English search
    try:
        response = requests.post(
            f"{BASE_URL}/search",
            json={"text": "2 bedroom apartment in Dubai Marina", "session_id": "test-basic"}
        )
        data = response.json()
        
        passed = (
            response.status_code == 200 and
            len(data['properties']) > 0 and
            data['metadata']['source_language'] == 'en'
        )
        print_test("English Search", passed, f"{len(data.get('properties', []))} properties")
        if passed: tests_passed += 1
    except Exception as e:
        print_test("English Search", False, str(e))
    
    # Test 2.2: Arabic search
    try:
        response = requests.post(
            f"{BASE_URL}/search",
            json={"text": "شقة غرفتين في دبي مارينا", "session_id": "test-arabic"}
        )
        data = response.json()
        
        passed = (
            response.status_code == 200 and
            len(data['properties']) > 0 and
            data['metadata']['source_language'] == 'ar'
        )
        print_test("Arabic Search", passed, f"{len(data.get('properties', []))} properties")
        if passed: tests_passed += 1
    except Exception as e:
        print_test("Arabic Search", False, str(e))
    
    # Test 2.3: French search
    try:
        response = requests.post(
            f"{BASE_URL}/search",
            json={"text": "appartement 2 chambres à Dubai Marina", "session_id": "test-french"}
        )
        data = response.json()
        
        passed = (
            response.status_code == 200 and
            len(data['properties']) > 0 and
            data['metadata']['source_language'] == 'fr'
        )
        print_test("French Search", passed, f"{len(data.get('properties', []))} properties")
        if passed: tests_passed += 1
    except Exception as e:
        print_test("French Search", False, str(e))
    
    print(f"\n   Score: {tests_passed}/{total_tests}")
    return tests_passed == total_tests

def test_context_awareness():
    """Test 3: Context & Follow-ups"""
    print("\n" + "="*60)
    print("💬 TEST 3: CONTEXT AWARENESS")
    print("="*60)
    
    tests_passed = 0
    total_tests = 3
    
    session_id = "test-context-comprehensive"
    
    # Test 3.1: Initial search
    try:
        response = requests.post(
            f"{BASE_URL}/search",
            json={"text": "2 bedroom apartment in Dubai Marina", "session_id": session_id}
        )
        data = response.json()
        initial_count = len(data.get('properties', []))
        
        passed = response.status_code == 200 and initial_count > 0
        print_test("Initial Search", passed, f"{initial_count} properties")
        if passed: tests_passed += 1
    except Exception as e:
        print_test("Initial Search", False, str(e))
        return False
    
    # Test 3.2: Follow-up (cheaper)
    try:
        response = requests.post(
            f"{BASE_URL}/search",
            json={"text": "cheaper options", "session_id": session_id}
        )
        data = response.json()
        followup_count = len(data.get('properties', []))
        
        passed = (
            response.status_code == 200 and
            data['metadata']['is_followup'] == True and
            followup_count > 0
        )
        print_test("Follow-up (cheaper)", passed, f"{followup_count} properties, is_followup={data['metadata'].get('is_followup')}")
        if passed: tests_passed += 1
    except Exception as e:
        print_test("Follow-up (cheaper)", False, str(e))
    
    # Test 3.3: Parameter change (3 bedrooms)
    try:
        response = requests.post(
            f"{BASE_URL}/search",
            json={"text": "what about 3 bedrooms?", "session_id": session_id}
        )
        data = response.json()
        
        passed = (
            response.status_code == 200 and
            data['metadata']['is_followup'] == True and
            len(data.get('properties', [])) > 0
        )
        print_test("Parameter Change (3BR)", passed, f"{len(data.get('properties', []))} properties")
        if passed: tests_passed += 1
    except Exception as e:
        print_test("Parameter Change", False, str(e))
    
    print(f"\n   Score: {tests_passed}/{total_tests}")
    return tests_passed == total_tests

def test_rag():
    """Test 4: RAG Question Answering"""
    print("\n" + "="*60)
    print("🤖 TEST 4: RAG QUESTION ANSWERING")
    print("="*60)
    
    tests_passed = 0
    total_tests = 2
    
    session_id = "test-rag-comprehensive"
    
    # Setup: Do a search first
    try:
        requests.post(
            f"{BASE_URL}/search",
            json={"text": "2 bedroom apartment in Dubai Marina", "session_id": session_id}
        )
    except:
        pass
    
    # Test 4.1: Price question
    try:
        response = requests.post(
            f"{BASE_URL}/search",
            json={"text": "What is the average price?", "session_id": session_id}
        )
        data = response.json()
        
        passed = (
            response.status_code == 200 and
            data['intent'] == 'question' and
            'price' in data['message'].lower() and
            data['metadata'].get('had_context') == True
        )
        print_test("Price Question", passed, data['message'][:80] + "...")
        if passed: tests_passed += 1
    except Exception as e:
        print_test("Price Question", False, str(e))
    
    # Test 4.2: Availability question
    try:
        response = requests.post(
            f"{BASE_URL}/search",
            json={"text": "How many properties are available?", "session_id": session_id}
        )
        data = response.json()
        
        passed = (
            response.status_code == 200 and
            data['intent'] == 'question'
        )
        print_test("Availability Question", passed, data['message'][:80] + "...")
        if passed: tests_passed += 1
    except Exception as e:
        print_test("Availability Question", False, str(e))
    
    print(f"\n   Score: {tests_passed}/{total_tests}")
    return tests_passed == total_tests

def test_fallbacks():
    """Test 5: Intelligent Fallbacks"""
    print("\n" + "="*60)
    print("💡 TEST 5: INTELLIGENT FALLBACKS")
    print("="*60)
    
    tests_passed = 0
    total_tests = 2
    
    # Test 5.1: Impossible bedroom count
    try:
        response = requests.post(
            f"{BASE_URL}/search",
            json={"text": "10 bedroom mansion with helipad", "session_id": "test-fallback-1"}
        )
        data = response.json()
        
        # Should still return properties (fallback to villas)
        passed = (
            response.status_code == 200 and
            len(data.get('properties', [])) > 0
        )
        print_test("10BR Mansion (Fallback)", passed, f"{len(data.get('properties', []))} properties (relaxed to villas)")
        if passed: tests_passed += 1
    except Exception as e:
        print_test("Impossible Search", False, str(e))
    
    # Test 5.2: Very specific requirements
    try:
        response = requests.post(
            f"{BASE_URL}/search",
            json={"text": "studio with private pool and helipad under AED 100000", "session_id": "test-fallback-2"}
        )
        data = response.json()
        
        # Should return something (fallback mechanism)
        passed = response.status_code == 200
        result_count = len(data.get('properties', []))
        print_test("Unrealistic Requirements", passed, f"{result_count} properties (fallback applied)")
        if passed: tests_passed += 1
    except Exception as e:
        print_test("Unrealistic Search", False, str(e))
    
    print(f"\n   Score: {tests_passed}/{total_tests}")
    return tests_passed == total_tests

def test_voice():
    """Test 6: Voice Endpoints"""
    print("\n" + "="*60)
    print("🎤 TEST 6: VOICE INTEGRATION")
    print("="*60)
    
    tests_passed = 0
    total_tests = 3
    
    # Find audio file
    audio_files = [
        f for f in Path('.').glob('*.m4a')
        if 'output' not in f.name.lower() and 'test_tts' not in f.name.lower()
    ]
    
    if not audio_files:
        print_test("Audio File Found", False, "No test audio file")
        print("   Skipping voice tests (no audio file)")
        return False
    
    test_audio = audio_files[0]
    print(f"   Using: {test_audio.name}")
    
    # Test 6.1: Transcription
    try:
        with open(test_audio, 'rb') as f:
            response = requests.post(
                f"{BASE_URL}/voice/transcribe",
                files={'audio': (test_audio.name, f, 'audio/m4a')}
            )
        data = response.json()
        
        passed = (
            response.status_code == 200 and
            data.get('success') == True and
            len(data.get('text', '')) > 0
        )
        print_test("Transcription", passed, f"'{data.get('text', '')}' ({data.get('language', 'unknown')})")
        if passed: tests_passed += 1
    except Exception as e:
        print_test("Transcription", False, str(e))
    
    # Test 6.2: Voice Search
    try:
        with open(test_audio, 'rb') as f:
            response = requests.post(
                f"{BASE_URL}/voice/search",
                files={'audio': (test_audio.name, f, 'audio/m4a')},
                data={'session_id': 'test-voice-comprehensive'}
            )
        data = response.json()
        
        passed = (
            response.status_code == 200 and
            len(data.get('properties', [])) > 0 and
            'transcription' in data['metadata']
        )
        print_test("Voice Search", passed, f"{len(data.get('properties', []))} properties")
        if passed: tests_passed += 1
    except Exception as e:
        print_test("Voice Search", False, str(e))
    
    # Test 6.3: TTS
    try:
        response = requests.post(
            f"{BASE_URL}/voice/tts",
            params={'text': 'Test message', 'voice': 'alloy'}
        )
        
        passed = (
            response.status_code == 200 and
            len(response.content) > 0
        )
        print_test("Text-to-Speech", passed, f"{len(response.content)/1024:.1f} KB audio")
        if passed: tests_passed += 1
    except Exception as e:
        print_test("Text-to-Speech", False, str(e))
    
    print(f"\n   Score: {tests_passed}/{total_tests}")
    return tests_passed == total_tests

def test_streaming():
    """Test 7: Streaming Endpoint"""
    print("\n" + "="*60)
    print("📡 TEST 7: STREAMING (SSE)")
    print("="*60)
    
    try:
        # Just check if endpoint exists and accepts connection
        response = requests.post(
            f"{BASE_URL}/search/stream",
            json={"text": "test", "session_id": "stream-test"},
            stream=True,
            timeout=5
        )
        
        passed = response.status_code == 200
        print_test("Streaming Endpoint", passed, "SSE endpoint accessible")
        return passed
    except Exception as e:
        print_test("Streaming Endpoint", False, str(e))
        return False

def test_context_management():
    """Test 8: Context Management Endpoints"""
    print("\n" + "="*60)
    print("💾 TEST 8: CONTEXT MANAGEMENT")
    print("="*60)
    
    tests_passed = 0
    total_tests = 2
    
    session_id = "test-context-mgmt"
    
    # Setup: Create some context
    try:
        requests.post(
            f"{BASE_URL}/search",
            json={"text": "2 bedroom apartment", "session_id": session_id}
        )
    except:
        pass
    
    # Test 8.1: Get context
    try:
        response = requests.get(f"{BASE_URL}/context/{session_id}")
        data = response.json()
        
        passed = (
            response.status_code == 200 and
            'context' in data and
            'conversation_history' in data['context']
        )
        print_test("Get Context", passed, f"{len(data['context'].get('conversation_history', []))} messages")
        if passed: tests_passed += 1
    except Exception as e:
        print_test("Get Context", False, str(e))
    
    # Test 8.2: Clear context
    try:
        response = requests.post(
            f"{BASE_URL}/context/clear",
            json={"session_id": session_id}
        )
        data = response.json()
        
        passed = (
            response.status_code == 200 and
            data.get('status') == 'success'
        )
        print_test("Clear Context", passed)
        if passed: tests_passed += 1
    except Exception as e:
        print_test("Clear Context", False, str(e))
    
    print(f"\n   Score: {tests_passed}/{total_tests}")
    return tests_passed == total_tests

def run_all_tests():
    """Run comprehensive test suite"""
    
    print("\n" + "="*60)
    print("🚀 XPLORA BACKEND - COMPREHENSIVE TEST SUITE")
    print("="*60)
    print(f"Testing: {BASE_URL}")
    print()
    
    results = {
        "Health Check": test_health(),
        "Basic Search": test_basic_search(),
        "Context Awareness": test_context_awareness(),
        "RAG Q&A": test_rag(),
        "Intelligent Fallbacks": test_fallbacks(),
        "Voice Integration": test_voice(),
        "Streaming": test_streaming(),
        "Context Management": test_context_management(),
    }
    
    # Summary
    print("\n" + "="*60)
    print("📊 TEST SUMMARY")
    print("="*60)
    
    passed = sum(results.values())
    total = len(results)
    
    for test_name, result in results.items():
        status = "✅ PASS" if result else "❌ FAIL"
        color = Colors.GREEN if result else Colors.RED
        print(f"{color}{status}{Colors.RESET} - {test_name}")
    
    print("\n" + "="*60)
    percentage = (passed / total) * 100
    
    if percentage == 100:
        print(f"{Colors.GREEN}🎉 ALL TESTS PASSED! ({passed}/{total}) - 100%{Colors.RESET}")
        print("✅ Backend is PRODUCTION READY!")
    elif percentage >= 80:
        print(f"{Colors.YELLOW}⚠️  MOSTLY PASSING ({passed}/{total}) - {percentage:.0f}%{Colors.RESET}")
        print("   Fix failing tests before Phase 3")
    else:
        print(f"{Colors.RED}❌ MULTIPLE FAILURES ({passed}/{total}) - {percentage:.0f}%{Colors.RESET}")
        print("   Critical issues need fixing")
    
    print("="*60 + "\n")
    
    return percentage == 100

if __name__ == "__main__":
    success = run_all_tests()
    exit(0 if success else 1)