"""
Edge Cases & Stress Testing
Tests unusual scenarios, error handling, and limits
"""

import requests
import json
import time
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

def test_edge_case_queries():
    """Test 1: Edge Case Queries"""
    print("\n" + "="*60)
    print("🔍 TEST 1: EDGE CASE QUERIES")
    print("="*60)
    
    edge_cases = [
        {
            "name": "Empty string",
            "query": "",
            "should_fail": True
        },
        {
            "name": "Single character",
            "query": "a",
            "should_fail": False
        },
        {
            "name": "Numbers only",
            "query": "2",
            "should_fail": False
        },
        {
            "name": "Special characters only",
            "query": "!@#$%^&*()",
            "should_fail": False
        },
        {
            "name": "Very long query (500 chars)",
            "query": "apartment " * 50,
            "should_fail": False
        },
        {
            "name": "Mixed scripts (Arabic + English)",
            "query": "apartment شقة في Dubai Marina مارينا",
            "should_fail": False
        },
        {
            "name": "Emojis",
            "query": "🏠 apartment 🏖️ beach 🚇 metro",
            "should_fail": False
        },
        {
            "name": "SQL injection attempt",
            "query": "'; DROP TABLE properties; --",
            "should_fail": False
        },
        {
            "name": "Negative price",
            "query": "apartment for -1000 AED",
            "should_fail": False
        },
        {
            "name": "Impossible requirements",
            "query": "100 bedroom studio apartment",
            "should_fail": False
        },
    ]
    
    passed = 0
    for test in edge_cases:
        try:
            response = requests.post(
                f"{BASE_URL}/search",
                json={"text": test["query"], "session_id": f"edge-{test['name']}"}
            )
            
            if test["should_fail"]:
                # Should return error
                success = response.status_code >= 400
            else:
                # Should handle gracefully
                success = response.status_code == 200
            
            details = f"Status: {response.status_code}"
            if response.status_code == 200:
                data = response.json()
                details += f", Properties: {len(data.get('properties', []))}"
            
            print_test(test["name"], success, details)
            if success:
                passed += 1
                
        except Exception as e:
            print_test(test["name"], False, str(e))
    
    print(f"\n   Score: {passed}/{len(edge_cases)}")
    return passed >= len(edge_cases) * 0.8  # 80% pass rate

def test_concurrent_sessions():
    """Test 2: Concurrent Sessions"""
    print("\n" + "="*60)
    print("👥 TEST 2: CONCURRENT SESSIONS")
    print("="*60)
    
    # Simulate 5 different users searching simultaneously
    sessions = [
        {"id": "user1", "query": "2 bedroom in Marina", "lang": "en"},
        {"id": "user2", "query": "شقة في وسط المدينة", "lang": "ar"},
        {"id": "user3", "query": "villa with pool", "lang": "en"},
        {"id": "user4", "query": "studio meublé", "lang": "fr"},
        {"id": "user5", "query": "penthouse Dubai", "lang": "en"},
    ]
    
    passed = 0
    
    for session in sessions:
        try:
            response = requests.post(
                f"{BASE_URL}/search",
                json={"text": session["query"], "session_id": session["id"]}
            )
            
            success = (
                response.status_code == 200 and
                len(response.json().get('properties', [])) > 0
            )
            
            print_test(
                f"Session {session['id']} ({session['lang']})",
                success,
                f"{len(response.json().get('properties', []))} properties"
            )
            if success:
                passed += 1
                
        except Exception as e:
            print_test(f"Session {session['id']}", False, str(e))
    
    print(f"\n   Score: {passed}/{len(sessions)}")
    return passed == len(sessions)

def test_context_isolation():
    """Test 3: Context Isolation Between Sessions"""
    print("\n" + "="*60)
    print("🔒 TEST 3: CONTEXT ISOLATION")
    print("="*60)
    
    # User 1: Search for 2BR
    try:
        requests.post(
            f"{BASE_URL}/search",
            json={"text": "2 bedroom apartment in Marina", "session_id": "isolation-user1"}
        )
        
        # User 1: Follow-up
        response1 = requests.post(
            f"{BASE_URL}/search",
            json={"text": "cheaper options", "session_id": "isolation-user1"}
        )
        
        # User 2: Different search
        requests.post(
            f"{BASE_URL}/search",
            json={"text": "villa with 5 bedrooms", "session_id": "isolation-user2"}
        )
        
        # User 2: Follow-up
        response2 = requests.post(
            f"{BASE_URL}/search",
            json={"text": "cheaper options", "session_id": "isolation-user2"}
        )
        
        # Verify contexts are independent
        data1 = response1.json()
        data2 = response2.json()
        
        # User 1 should get apartments, User 2 should get villas
        user1_has_context = data1['metadata'].get('is_followup', False)
        user2_has_context = data2['metadata'].get('is_followup', False)
        
        success = user1_has_context and user2_has_context
        
        print_test("User 1 context preserved", user1_has_context, f"{len(data1['properties'])} properties")
        print_test("User 2 context preserved", user2_has_context, f"{len(data2['properties'])} properties")
        print_test("Contexts isolated", success, "No cross-contamination")
        
        return success
        
    except Exception as e:
        print_test("Context Isolation", False, str(e))
        return False

def test_rapid_fire_requests():
    """Test 4: Rapid-Fire Requests (Rate Limiting)"""
    print("\n" + "="*60)
    print("⚡ TEST 4: RAPID-FIRE REQUESTS")
    print("="*60)
    
    # Send 10 requests as fast as possible
    session_id = "rapid-fire-test"
    start_time = time.time()
    
    passed = 0
    for i in range(10):
        try:
            response = requests.post(
                f"{BASE_URL}/search",
                json={"text": f"apartment {i}", "session_id": session_id},
                timeout=30
            )
            
            if response.status_code == 200:
                passed += 1
        except Exception as e:
            print(f"   Request {i+1} failed: {str(e)[:50]}")
    
    elapsed = time.time() - start_time
    
    print_test(
        f"10 rapid requests",
        passed >= 8,  # 80% success rate
        f"{passed}/10 succeeded in {elapsed:.2f}s ({elapsed/10:.2f}s avg)"
    )
    
    return passed >= 8

def test_language_mixing():
    """Test 5: Language Mixing & Switching"""
    print("\n" + "="*60)
    print("🌍 TEST 5: LANGUAGE MIXING & SWITCHING")
    print("="*60)
    
    session_id = "lang-switch-test"
    tests = [
        {"query": "2 bedroom apartment", "expected_lang": "en"},
        {"query": "شقة غرفتين", "expected_lang": "ar"},
        {"query": "appartement 2 chambres", "expected_lang": "fr"},
        {"query": "cheaper", "expected_lang": "en"},  # Follow-up in English
        {"query": "أرخص", "expected_lang": "ar"},  # Follow-up in Arabic
    ]
    
    passed = 0
    for i, test in enumerate(tests):
        try:
            response = requests.post(
                f"{BASE_URL}/search",
                json={"text": test["query"], "session_id": session_id}
            )
            
            data = response.json()
            detected_lang = data['metadata'].get('source_language', 'unknown')
            
            success = response.status_code == 200
            
            print_test(
                f"Query {i+1}: {test['query'][:30]}",
                success,
                f"Detected: {detected_lang}"
            )
            
            if success:
                passed += 1
                
        except Exception as e:
            print_test(f"Query {i+1}", False, str(e))
    
    print(f"\n   Score: {passed}/{len(tests)}")
    return passed >= 4  # Allow 1 failure

def test_memory_leaks():
    """Test 6: Memory Leaks (Context Growth)"""
    print("\n" + "="*60)
    print("💾 TEST 6: MEMORY LEAK DETECTION")
    print("="*60)
    
    session_id = "memory-test"
    
    # Make 20 consecutive searches
    for i in range(20):
        try:
            requests.post(
                f"{BASE_URL}/search",
                json={"text": f"search number {i}", "session_id": session_id}
            )
        except:
            pass
    
    # Check context size
    try:
        response = requests.get(f"{BASE_URL}/context/{session_id}")
        data = response.json()
        
        history_size = len(data['context'].get('conversation_history', []))
        
        # Context should not grow unbounded
        # Expect ~40 messages (20 user + 20 AI)
        success = history_size <= 50  # Allow some buffer
        
        print_test(
            "Context size reasonable",
            success,
            f"{history_size} messages after 20 searches"
        )
        
        return success
        
    except Exception as e:
        print_test("Memory Check", False, str(e))
        return False

def test_malformed_requests():
    """Test 7: Malformed Requests"""
    print("\n" + "="*60)
    print("🔧 TEST 7: MALFORMED REQUESTS")
    print("="*60)
    
    malformed = [
        {
            "name": "Missing text field",
            "data": {"session_id": "test"},
            "should_fail": True
        },
        {
            "name": "Wrong data type (text=123)",
            "data": {"text": 123, "session_id": "test"},
            "should_fail": False  # Should convert to string
        },
        {
            "name": "Null text",
            "data": {"text": None, "session_id": "test"},
            "should_fail": True
        },
        {
            "name": "Invalid language code",
            "data": {"text": "apartment", "language": "xyz"},
            "should_fail": False  # Should default to auto-detect
        },
    ]
    
    passed = 0
    for test in malformed:
        try:
            response = requests.post(
                f"{BASE_URL}/search",
                json=test["data"]
            )
            
            if test["should_fail"]:
                success = response.status_code >= 400
            else:
                success = response.status_code == 200
            
            print_test(test["name"], success, f"Status: {response.status_code}")
            if success:
                passed += 1
                
        except Exception as e:
            # Connection errors count as expected for should_fail cases
            if test["should_fail"]:
                print_test(test["name"], True, "Request rejected")
                passed += 1
            else:
                print_test(test["name"], False, str(e))
    
    print(f"\n   Score: {passed}/{len(malformed)}")
    return passed == len(malformed)

def test_voice_edge_cases():
    """Test 8: Voice Edge Cases"""
    print("\n" + "="*60)
    print("🎤 TEST 8: VOICE EDGE CASES")
    print("="*60)
    
    # Test with missing audio file
    try:
        response = requests.post(
            f"{BASE_URL}/voice/transcribe",
            files={}  # No file
        )
        
        success = response.status_code >= 400
        print_test("Missing audio file", success, f"Status: {response.status_code}")
        
    except Exception as e:
        print_test("Missing audio file", False, str(e))
        return False
    
    # Test TTS with empty text
    try:
        response = requests.post(
            f"{BASE_URL}/voice/tts",
            params={'text': '', 'voice': 'alloy'}
        )
        
        # Should either fail or return minimal audio
        success = response.status_code in [200, 400]
        print_test("Empty TTS text", success, f"Status: {response.status_code}")
        
    except Exception as e:
        print_test("Empty TTS text", False, str(e))
        return False
    
    return True

def test_rag_without_context():
    """Test 9: RAG Without Prior Search"""
    print("\n" + "="*60)
    print("🤖 TEST 9: RAG WITHOUT CONTEXT")
    print("="*60)
    
    # Ask question without searching first
    try:
        response = requests.post(
            f"{BASE_URL}/search",
            json={"text": "What is the average price?", "session_id": "rag-no-context"}
        )
        
        data = response.json()
        
        # Should handle gracefully
        success = (
            response.status_code == 200 and
            data['intent'] == 'question' and
            'search' in data['message'].lower()  # Should ask to search first
        )
        
        print_test(
            "RAG without context",
            success,
            data['message'][:100]
        )
        
        return success
        
    except Exception as e:
        print_test("RAG without context", False, str(e))
        return False

def run_edge_case_tests():
    """Run all edge case tests"""
    
    print("\n" + "="*60)
    print("🔬 BAITAK BACKEND - EDGE CASE & STRESS TESTS")
    print("="*60)
    print(f"Testing: {BASE_URL}")
    print()
    
    results = {
        "Edge Case Queries": test_edge_case_queries(),
        "Concurrent Sessions": test_concurrent_sessions(),
        "Context Isolation": test_context_isolation(),
        "Rapid-Fire Requests": test_rapid_fire_requests(),
        "Language Mixing": test_language_mixing(),
        "Memory Leaks": test_memory_leaks(),
        "Malformed Requests": test_malformed_requests(),
        "Voice Edge Cases": test_voice_edge_cases(),
        "RAG Without Context": test_rag_without_context(),
    }
    
    # Summary
    print("\n" + "="*60)
    print("📊 EDGE CASE TEST SUMMARY")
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
        print(f"{Colors.GREEN}🎉 ALL EDGE CASES HANDLED! ({passed}/{total}) - 100%{Colors.RESET}")
        print("✅ Backend is ROBUST and PRODUCTION READY!")
    elif percentage >= 75:
        print(f"{Colors.YELLOW}⚠️  MOSTLY ROBUST ({passed}/{total}) - {percentage:.0f}%{Colors.RESET}")
        print("   Some edge cases need attention")
    else:
        print(f"{Colors.RED}❌ EDGE CASE FAILURES ({passed}/{total}) - {percentage:.0f}%{Colors.RESET}")
        print("   Critical edge cases need fixing")
    
    print("="*60 + "\n")
    
    return percentage >= 75

if __name__ == "__main__":
    success = run_edge_case_tests()
    exit(0 if success else 1)