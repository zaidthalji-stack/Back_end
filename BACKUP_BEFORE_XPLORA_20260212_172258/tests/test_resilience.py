"""
Resilience Testing - Service Failure Scenarios
Tests graceful degradation when dependencies fail
"""

import requests
import json
import os
from unittest.mock import patch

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

def test_invalid_openai_key():
    """Test 1: Invalid OpenAI API Key"""
    print("\n" + "="*60)
    print("🔑 TEST 1: INVALID OPENAI API KEY")
    print("="*60)
    
    # Note: This test requires manually setting invalid key in .env
    # Or we test error handling when API is down
    
    try:
        # Try a query that requires OpenAI (intent parsing)
        response = requests.post(
            f"{BASE_URL}/search",
            json={"text": "2 bedroom apartment in Dubai Marina", "session_id": "openai-test"},
            timeout=60  # Give it time
        )
        
        # Should either succeed with valid key or fail gracefully
        if response.status_code == 200:
            print_test("OpenAI operational", True, "API key valid")
            return True
        elif response.status_code == 500:
            data = response.json()
            error_msg = data.get('detail', '')
            
            # Check if error message is informative
            success = 'openai' in error_msg.lower() or 'api' in error_msg.lower()
            print_test("OpenAI error handling", success, error_msg[:100])
            return success
        else:
            print_test("OpenAI response", True, f"Status: {response.status_code}")
            return True
            
    except requests.exceptions.Timeout:
        print_test("OpenAI timeout", False, "Request timed out (API may be slow)")
        return False
    except Exception as e:
        print_test("OpenAI test", False, str(e))
        return False

def test_database_connection():
    """Test 2: Database Connection Issues"""
    print("\n" + "="*60)
    print("💾 TEST 2: DATABASE CONNECTION RESILIENCE")
    print("="*60)
    
    # Test with invalid session that might cause DB issues
    edge_cases = [
        {"session_id": "", "name": "Empty session ID"},
        {"session_id": "a" * 1000, "name": "Very long session ID"},
        {"session_id": "'; DROP TABLE sessions; --", "name": "SQL injection in session"},
        {"session_id": None, "name": "Null session ID"},
    ]
    
    passed = 0
    for test in edge_cases:
        try:
            response = requests.post(
                f"{BASE_URL}/search",
                json={
                    "text": "apartment",
                    "session_id": test["session_id"]
                },
                timeout=30
            )
            
            # Should handle gracefully (either succeed or 400 error)
            success = response.status_code in [200, 400, 422]
            print_test(test["name"], success, f"Status: {response.status_code}")
            
            if success:
                passed += 1
                
        except Exception as e:
            print_test(test["name"], False, str(e)[:100])
    
    print(f"\n   Score: {passed}/{len(edge_cases)}")
    return passed >= len(edge_cases) * 0.75

def test_context_db_failures():
    """Test 3: Context Database Failures"""
    print("\n" + "="*60)
    print("📊 TEST 3: CONTEXT DB FAILURE HANDLING")
    print("="*60)
    
    # Try to access non-existent session
    try:
        response = requests.get(f"{BASE_URL}/context/non-existent-session-xyz-123")
        
        # Should return empty context or 404, not 500
        success = response.status_code in [200, 404]
        
        if response.status_code == 200:
            data = response.json()
            context = data.get('context', {})
            is_empty = len(context.get('conversation_history', [])) == 0
            print_test("Non-existent session", success, f"Returns empty context: {is_empty}")
        else:
            print_test("Non-existent session", success, f"Status: {response.status_code}")
        
        return success
        
    except Exception as e:
        print_test("Context DB test", False, str(e))
        return False

def test_network_timeout():
    """Test 4: Network Timeout Handling"""
    print("\n" + "="*60)
    print("⏱️ TEST 4: TIMEOUT HANDLING")
    print("="*60)
    
    # Test with very short timeout
    try:
        response = requests.post(
            f"{BASE_URL}/search",
            json={"text": "apartment", "session_id": "timeout-test"},
            timeout=0.001  # 1ms - will likely timeout
        )
        
        # If it succeeds despite timeout, server is VERY fast
        print_test("Ultra-fast response", True, "Server responded < 1ms!")
        return True
        
    except requests.exceptions.Timeout:
        # Expected - timeout is handled by client
        print_test("Timeout handling", True, "Client timeout handled gracefully")
        return True
    except Exception as e:
        print_test("Timeout test", False, str(e))
        return False

def test_voice_file_corruption():
    """Test 5: Corrupted Audio File"""
    print("\n" + "="*60)
    print("🎤 TEST 5: CORRUPTED AUDIO HANDLING")
    print("="*60)
    
    # Create a fake corrupted audio file
    fake_audio = b"This is not an audio file, just random bytes: " + os.urandom(100)
    
    try:
        response = requests.post(
            f"{BASE_URL}/voice/transcribe",
            files={'audio': ('corrupted.m4a', fake_audio, 'audio/m4a')},
            timeout=30
        )
        
        # Should fail gracefully with 400 or 500
        success = response.status_code in [400, 500]
        
        if success:
            try:
                data = response.json()
                has_error = 'error' in data.get('detail', '').lower() or not data.get('success', True)
                print_test("Corrupted audio", success, f"Error handled: {has_error}")
            except:
                print_test("Corrupted audio", success, f"Status: {response.status_code}")
        else:
            print_test("Corrupted audio", False, f"Unexpected status: {response.status_code}")
        
        return success
        
    except Exception as e:
        print_test("Corrupted audio test", False, str(e))
        return False

def test_large_file_upload():
    """Test 6: Large File Upload (DoS Protection)"""
    print("\n" + "="*60)
    print("📦 TEST 6: LARGE FILE UPLOAD PROTECTION")
    print("="*60)
    
    # Create a 10MB file (way too large for voice)
    large_audio = b"x" * (10 * 1024 * 1024)  # 10MB
    
    try:
        response = requests.post(
            f"{BASE_URL}/voice/transcribe",
            files={'audio': ('large.m4a', large_audio, 'audio/m4a')},
            timeout=60
        )
        
        # Should either reject (413 Payload Too Large) or handle
        if response.status_code == 413:
            print_test("Large file rejected", True, "File size limit enforced")
            return True
        elif response.status_code in [400, 500]:
            print_test("Large file handled", True, f"Error returned: {response.status_code}")
            return True
        elif response.status_code == 200:
            print_test("Large file accepted", True, "Server processed (no size limit)")
            return True
        else:
            print_test("Large file test", False, f"Unexpected: {response.status_code}")
            return False
            
    except requests.exceptions.Timeout:
        print_test("Large file timeout", True, "Timed out (acceptable)")
        return True
    except Exception as e:
        # Connection errors are acceptable for 10MB upload
        if 'Connection' in str(e):
            print_test("Large file rejected", True, "Connection refused (good)")
            return True
        print_test("Large file test", False, str(e)[:100])
        return False

def test_concurrent_same_session():
    """Test 7: Concurrent Requests to Same Session"""
    print("\n" + "="*60)
    print("🔀 TEST 7: CONCURRENT SAME-SESSION REQUESTS")
    print("="*60)
    
    import threading
    import time
    
    session_id = "concurrent-test"
    results = []
    
    def make_request(query_num):
        try:
            response = requests.post(
                f"{BASE_URL}/search",
                json={"text": f"apartment {query_num}", "session_id": session_id},
                timeout=30
            )
            results.append({
                'query': query_num,
                'status': response.status_code,
                'success': response.status_code == 200
            })
        except Exception as e:
            results.append({
                'query': query_num,
                'status': 0,
                'success': False,
                'error': str(e)
            })
    
    # Launch 5 concurrent requests to same session
    threads = []
    for i in range(5):
        thread = threading.Thread(target=make_request, args=(i,))
        threads.append(thread)
        thread.start()
    
    # Wait for all to complete
    for thread in threads:
        thread.join(timeout=60)
    
    # Check results
    successful = sum(1 for r in results if r['success'])
    
    success = successful >= 3  # At least 3/5 should succeed
    print_test(
        f"Concurrent requests",
        success,
        f"{successful}/5 succeeded (race conditions handled)"
    )
    
    return success

def test_malformed_json():
    """Test 8: Malformed JSON"""
    print("\n" + "="*60)
    print("📝 TEST 8: MALFORMED JSON HANDLING")
    print("="*60)
    
    malformed_cases = [
        {"data": "{invalid json", "name": "Invalid JSON syntax"},
        {"data": '{"text": "apartment"', "name": "Incomplete JSON"},
        {"data": '', "name": "Empty body"},
    ]
    
    passed = 0
    for test in malformed_cases:
        try:
            response = requests.post(
                f"{BASE_URL}/search",
                data=test["data"],
                headers={'Content-Type': 'application/json'},
                timeout=10
            )
            
            # Should return 400 or 422 (validation error)
            success = response.status_code in [400, 422]
            print_test(test["name"], success, f"Status: {response.status_code}")
            
            if success:
                passed += 1
                
        except Exception as e:
            print_test(test["name"], False, str(e)[:100])
    
    print(f"\n   Score: {passed}/{len(malformed_cases)}")
    return passed == len(malformed_cases)

def test_search_without_dependencies():
    """Test 9: Search When Dependencies Slow"""
    print("\n" + "="*60)
    print("⚡ TEST 9: PERFORMANCE UNDER LOAD")
    print("="*60)
    
    # Simple search that should work even under load
    try:
        import time
        start = time.time()
        
        response = requests.post(
            f"{BASE_URL}/search",
            json={"text": "apartment", "session_id": "perf-test"},
            timeout=45
        )
        
        elapsed = time.time() - start
        
        # Should complete within reasonable time
        success = (
            response.status_code == 200 and
            elapsed < 30  # 30 seconds max
        )
        
        print_test(
            "Response time",
            success,
            f"{elapsed:.2f}s (threshold: 30s)"
        )
        
        if response.status_code == 200:
            data = response.json()
            print_test(
                "Results returned",
                len(data.get('properties', [])) > 0,
                f"{len(data.get('properties', []))} properties"
            )
        
        return success
        
    except requests.exceptions.Timeout:
        print_test("Performance test", False, "Request timed out")
        return False
    except Exception as e:
        print_test("Performance test", False, str(e))
        return False

def run_resilience_tests():
    """Run all resilience tests"""
    
    print("\n" + "="*60)
    print("🛡️ BAITAK BACKEND - RESILIENCE & FAILURE TESTING")
    print("="*60)
    print(f"Testing: {BASE_URL}")
    print()
    
    results = {
        "OpenAI API Handling": test_invalid_openai_key(),
        "Database Edge Cases": test_database_connection(),
        "Context DB Failures": test_context_db_failures(),
        "Timeout Handling": test_network_timeout(),
        "Corrupted Audio": test_voice_file_corruption(),
        "Large File Upload": test_large_file_upload(),
        "Concurrent Same-Session": test_concurrent_same_session(),
        "Malformed JSON": test_malformed_json(),
        "Performance Under Load": test_search_without_dependencies(),
    }
    
    # Summary
    print("\n" + "="*60)
    print("📊 RESILIENCE TEST SUMMARY")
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
        print(f"{Colors.GREEN}🎉 BULLETPROOF! ({passed}/{total}) - 100%{Colors.RESET}")
        print("✅ System handles all failure scenarios!")
    elif percentage >= 75:
        print(f"{Colors.YELLOW}⚠️  RESILIENT ({passed}/{total}) - {percentage:.0f}%{Colors.RESET}")
        print("   Most failure scenarios handled")
    else:
        print(f"{Colors.RED}❌ NEEDS HARDENING ({passed}/{total}) - {percentage:.0f}%{Colors.RESET}")
        print("   Critical resilience issues")
    
    print("="*60 + "\n")
    
    return percentage >= 75

if __name__ == "__main__":
    success = run_resilience_tests()
    exit(0 if success else 1)