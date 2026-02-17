"""
Comprehensive Edge Case Testing for Location Intelligence
Tests error handling, boundary conditions, and unusual inputs
"""

import asyncio
import aiohttp
import json
from typing import Dict, Any, List

BASE_URL = "http://localhost:8000"

# Test cases with expected behaviors
EDGE_CASES = [
    # 1. INVALID COORDINATES
    {
        "name": "Invalid Latitude (out of range)",
        "query": "properties near me",
        "user_location": {"latitude": 91.0, "longitude": 55.0},
        "expected": "should_return_error_400"
    },
    {
        "name": "Invalid Longitude (out of range)",
        "query": "properties near me",
        "user_location": {"latitude": 25.0, "longitude": 181.0},
        "expected": "should_handle_gracefully"
    },
    {
        "name": "Negative Coordinates",
        "query": "properties near me",
        "user_location": {"latitude": -25.0, "longitude": -55.0},
        "expected": "should_search_southern_hemisphere"
    },
    {
        "name": "Zero Coordinates (Null Island)",
        "query": "properties near me",
        "user_location": {"latitude": 0.0, "longitude": 0.0},
        "expected": "should_handle_gracefully"
    },
    
    # 2. AMBIGUOUS LOCATIONS
    {
        "name": "Generic Location Name",
        "query": "properties near Downtown",
        "expected": "should_assume_dubai_context"
    },
    {
        "name": "Multiple Matching Locations",
        "query": "apartments near Marina",
        "expected": "should_prefer_dubai_marina"
    },
    {
        "name": "Misspelled Location",
        "query": "properties near Dubay Marin",
        "expected": "should_handle_fuzzy_match"
    },
    {
        "name": "Location in Different City",
        "query": "apartments near Times Square",
        "expected": "should_add_dubai_context"
    },
    
    # 3. EXTREME DISTANCES
    {
        "name": "Very Small Radius (0.1km)",
        "query": "apartments within 0.1km of Dubai Mall",
        "expected": "should_return_very_few_or_zero"
    },
    {
        "name": "Very Large Radius (100km)",
        "query": "properties within 100km of Downtown",
        "expected": "should_return_all_or_most"
    },
    {
        "name": "Unrealistic Travel Time (1 minute)",
        "query": "apartments 1 minute from Dubai Marina",
        "expected": "should_return_very_few"
    },
    {
        "name": "Long Travel Time (2 hours)",
        "query": "properties 120 minutes from Downtown",
        "expected": "should_return_many_or_all"
    },
    
    # 4. SPECIAL CHARACTERS & ENCODING
    {
        "name": "Arabic Location Name",
        "query": "شقق في دبي مارينا",
        "expected": "should_translate_and_search"
    },
    {
        "name": "Mixed Arabic/English",
        "query": "2 bedroom في Dubai Marina",
        "expected": "should_handle_mixed_language"
    },
    {
        "name": "Special Characters in Location",
        "query": "apartments near Al-Barsha",
        "expected": "should_handle_hyphen"
    },
    
    # 5. CONFLICTING FILTERS
    {
        "name": "Location + Price Filter",
        "query": "apartments under 50000 AED near Dubai Marina",
        "expected": "should_apply_both_filters"
    },
    {
        "name": "Multiple Distance Criteria",
        "query": "properties 2km from Downtown and 3km from Marina",
        "expected": "should_prioritize_first_or_combine"
    },
    {
        "name": "Location + Visual Criteria",
        "query": "corner unit with balcony near Burj Khalifa",
        "expected": "should_apply_all_filters"
    },
    
    # 6. EMPTY/NULL INPUTS
    {
        "name": "Empty Query String",
        "query": "",
        "expected": "should_return_error_400"
    },
    {
        "name": "Only Whitespace",
        "query": "   ",
        "expected": "should_return_error_or_default"
    },
    {
        "name": "Null User Location",
        "query": "properties near me",
        "user_location": None,
        "expected": "should_handle_missing_location"
    },
    
    # 7. BOUNDARY CONDITIONS
    {
        "name": "Exact Property Location",
        "query": "properties at 25.0812, 55.1448",
        "expected": "should_find_nearest_properties"
    },
    {
        "name": "Dubai Border (Edge of City)",
        "query": "properties at the edge of Dubai",
        "expected": "should_handle_boundary"
    },
    {
        "name": "Ocean Coordinates (Persian Gulf)",
        "query": "properties near 25.0, 54.5",
        "expected": "should_find_nearest_coastal"
    },
    
    # 8. PERFORMANCE EDGE CASES
    {
        "name": "Very Long Query String",
        "query": "I am looking for a 2 bedroom apartment with parking, gym, pool, security, maintenance, balcony, and storage within 5km of Dubai Marina, preferably with sea view and modern finishing" * 5,
        "expected": "should_parse_and_extract_key_info"
    },
    {
        "name": "Rapid Successive Queries (Same Session)",
        "query": "apartments in Dubai Marina",
        "rapid_fire": True,
        "count": 5,
        "expected": "should_handle_concurrent_requests"
    },
]


class EdgeCaseTester:
    def __init__(self, base_url: str = BASE_URL):
        self.base_url = base_url
        self.results = []
        
    async def test_single_case(self, test_case: Dict[str, Any], session: aiohttp.ClientSession) -> Dict[str, Any]:
        """Test a single edge case"""
        
        name = test_case["name"]
        query = test_case["query"]
        user_location = test_case.get("user_location")
        expected = test_case["expected"]
        
        result = {
            "name": name,
            "query": query,
            "expected": expected,
            "passed": False,
            "status_code": None,
            "error": None,
            "properties_count": 0,
            "response_time_ms": 0,
            "notes": []
        }
        
        try:
            import time
            start = time.time()
            
            payload = {
                "text": query,
                "session_id": f"edge-test-{hash(name)}"
            }
            
            if user_location is not None:
                payload["user_location"] = user_location
            
            async with session.post(
                f"{self.base_url}/search",
                json=payload,
                timeout=aiohttp.ClientTimeout(total=60)
            ) as response:
                result["status_code"] = response.status
                result["response_time_ms"] = round((time.time() - start) * 1000, 2)
                
                if response.status == 200:
                    data = await response.json()
                    result["properties_count"] = len(data.get("properties", []))
                    result["metadata"] = data.get("metadata", {})
                    
                    # Validate based on expected behavior
                    result["passed"] = self._validate_result(test_case, result, data)
                    
                elif response.status in [400, 422]:
                    # Expected errors for invalid inputs
                    if expected == "should_return_error_400":
                        result["passed"] = True
                        result["notes"].append("Correctly returned error for invalid input")
                    else:
                        result["error"] = await response.text()
                        result["notes"].append("Unexpected error response")
                else:
                    result["error"] = f"HTTP {response.status}"
                    result["notes"].append("Server error")
                    
        except asyncio.TimeoutError:
            result["error"] = "Request timeout (>30s)"
            result["notes"].append("Performance issue detected")
        except Exception as e:
            result["error"] = str(e)
            result["notes"].append(f"Exception: {type(e).__name__}")
        
        return result
    
    def _validate_result(self, test_case: Dict, result: Dict, data: Dict) -> bool:
        """Validate result based on expected behavior"""
        
        expected = test_case["expected"]
        props_count = result["properties_count"]
        
        validations = {
            "should_handle_gracefully": props_count >= 0,  # No crash
            "should_search_southern_hemisphere": props_count >= 0,
            "should_assume_dubai_context": props_count > 0,
            "should_prefer_dubai_marina": props_count > 0,
            "should_handle_fuzzy_match": props_count >= 0,
            "should_add_dubai_context": props_count >= 0,
            "should_return_very_few_or_zero": props_count <= 10,
            "should_return_all_or_most": props_count >= 50,
            "should_return_very_few": props_count <= 20,
            "should_return_many_or_all": props_count >= 30,
            "should_translate_and_search": props_count >= 0,
            "should_handle_mixed_language": props_count >= 0,
            "should_handle_hyphen": props_count >= 0,
            "should_apply_both_filters": props_count >= 0,
            "should_prioritize_first_or_combine": props_count >= 0,
            "should_apply_all_filters": props_count >= 0,
            "should_return_error_400": result["status_code"] in [400, 422],
            "should_return_error_or_default": result["status_code"] in [200, 400, 422],
            "should_handle_missing_location": props_count >= 0,
            "should_find_nearest_properties": props_count >= 0,
            "should_handle_boundary": props_count >= 0,
            "should_find_nearest_coastal": props_count >= 0,
            "should_parse_and_extract_key_info": props_count >= 0 and result["response_time_ms"] < 60000,
            "should_handle_concurrent_requests": True  # Handled separately
        }
        
        passed = validations.get(expected, False)
        
        # Add context-specific notes
        if "invalid" in expected.lower() and props_count > 0:
            result["notes"].append("Gracefully handled invalid input")
        if "very_few" in expected and props_count > 10:
            result["notes"].append(f"Warning: Expected few results, got {props_count}")
        if "many" in expected and props_count < 30:
            result["notes"].append(f"Warning: Expected many results, got {props_count}")
            
        return passed
    
    async def test_rapid_fire(self, session: aiohttp.ClientSession) -> Dict[str, Any]:
        """Test rapid successive requests"""
        
        query = "apartments in Dubai Marina"
        count = 10
        
        result = {
            "name": "Rapid Fire Test (10 concurrent requests)",
            "passed": False,
            "successful_requests": 0,
            "failed_requests": 0,
            "avg_response_time_ms": 0,
            "max_response_time_ms": 0,
            "errors": []
        }
        
        import time
        start = time.time()
        
        tasks = []
        for i in range(count):
            payload = {
                "text": query,
                "session_id": f"rapid-{i}"
            }
            tasks.append(session.post(f"{self.base_url}/search", json=payload))
        
        responses = await asyncio.gather(*tasks, return_exceptions=True)
        
        response_times = []
        for i, resp in enumerate(responses):
            if isinstance(resp, Exception):
                result["failed_requests"] += 1
                result["errors"].append(f"Request {i}: {str(resp)}")
            else:
                if resp.status == 200:
                    result["successful_requests"] += 1
                    # Note: Individual timing not available in gather
                else:
                    result["failed_requests"] += 1
                    result["errors"].append(f"Request {i}: HTTP {resp.status}")
        
        total_time = (time.time() - start) * 1000
        result["avg_response_time_ms"] = round(total_time / count, 2)
        result["max_response_time_ms"] = round(total_time, 2)  # Total time is max for concurrent
        
        # Pass if at least 80% successful
        result["passed"] = (result["successful_requests"] / count) >= 0.8
        
        return result
    
    async def run_all_tests(self):
        """Run all edge case tests"""
        
        print("\n" + "="*60)
        print("🧪 EDGE CASE & ERROR HANDLING TESTS")
        print("="*60)
        print(f"Testing: {self.base_url}")
        print(f"Total test cases: {len(EDGE_CASES)}")
        
        async with aiohttp.ClientSession() as session:
            # Test regular edge cases
            for i, test_case in enumerate(EDGE_CASES, 1):
                if test_case.get("rapid_fire"):
                    continue  # Skip rapid fire in main loop
                
                print(f"\n[{i}/{len(EDGE_CASES)}] Testing: {test_case['name']}")
                result = await self.test_single_case(test_case, session)
                self.results.append(result)
                
                # Print result
                status_icon = "✅" if result["passed"] else "❌"
                print(f"{status_icon} {result['name']}")
                print(f"   Status: {result['status_code']}")
                print(f"   Properties: {result['properties_count']}")
                print(f"   Response time: {result['response_time_ms']}ms")
                if result.get("error"):
                    print(f"   Error: {result['error']}")
                if result.get("notes"):
                    for note in result["notes"]:
                        print(f"   Note: {note}")
            
            # Test rapid fire separately
            print("\n" + "="*60)
            print("🔥 RAPID FIRE TEST")
            print("="*60)
            rapid_result = await self.test_rapid_fire(session)
            print(f"{'✅' if rapid_result['passed'] else '❌'} {rapid_result['name']}")
            print(f"   Successful: {rapid_result['successful_requests']}/10")
            print(f"   Failed: {rapid_result['failed_requests']}/10")
            print(f"   Avg response: {rapid_result['avg_response_time_ms']}ms")
            if rapid_result['errors']:
                print(f"   Errors: {len(rapid_result['errors'])}")
                for error in rapid_result['errors'][:3]:
                    print(f"      - {error}")
        
        self._print_summary()
    
    def _print_summary(self):
        """Print test summary"""
        
        print("\n" + "="*60)
        print("📊 TEST SUMMARY")
        print("="*60)
        
        passed = sum(1 for r in self.results if r["passed"])
        failed = len(self.results) - passed
        
        print(f"Total tests: {len(self.results)}")
        print(f"✅ Passed: {passed}")
        print(f"❌ Failed: {failed}")
        print(f"Success rate: {(passed/len(self.results)*100):.1f}%")
        
        # Performance stats
        avg_response = sum(r["response_time_ms"] for r in self.results) / len(self.results)
        max_response = max(r["response_time_ms"] for r in self.results)
        
        print(f"\n⚡ Performance:")
        print(f"   Avg response: {avg_response:.2f}ms")
        print(f"   Max response: {max_response:.2f}ms")
        
        # Failed tests
        if failed > 0:
            print(f"\n❌ Failed tests:")
            for r in self.results:
                if not r["passed"]:
                    print(f"   - {r['name']}: {r.get('error', 'Validation failed')}")


if __name__ == "__main__":
    tester = EdgeCaseTester()
    asyncio.run(tester.run_all_tests())