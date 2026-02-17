"""
Comprehensive End-to-End Testing
Tests the complete search flow via FastAPI endpoints
"""

import httpx
import asyncio
import json
from typing import Dict, Any, List


BASE_URL = "http://localhost:8000"


async def test_endpoint(client: httpx.AsyncClient, test_case: Dict[str, Any]) -> Dict[str, Any]:
    """Test a single search query"""
    
    print(f"\n{'='*60}")
    print(f"TEST: {test_case['name']}")
    print(f"{'='*60}")
    print(f"Query: '{test_case['text']}'")
    
    payload = {
        "text": test_case["text"],
        "session_id": test_case.get("session_id", "test-session"),
        "user_location": test_case.get("user_location"),
        "conversation_history": test_case.get("conversation_history", [])
    }
    
    try:
        response = await client.post(f"{BASE_URL}/search", json=payload, timeout=60.0)
        response.raise_for_status()
        result = response.json()
        
        # Validate response structure
        assert "message" in result, "Missing 'message' field"
        assert "intent" in result, "Missing 'intent' field"
        assert "has_results" in result, "Missing 'has_results' field"
        assert "result_count" in result, "Missing 'result_count' field"
        assert "properties" in result, "Missing 'properties' field"
        assert "floor_plan_images" in result, "Missing 'floor_plan_images' field"
        assert "metadata" in result, "Missing 'metadata' field"
        
        # Extract key metrics
        properties_count = result["result_count"]
        floor_plans_count = result["metadata"].get("floor_plans_returned", 0)
        search_method = result["metadata"].get("search_method")
        floor_plan_method = result["metadata"].get("floor_plan_search_method")
        processing_time = result["metadata"].get("processing_time_seconds")
        
        print(f"\n✅ RESPONSE RECEIVED")
        print(f"   Intent: {result['intent']}")
        print(f"   Properties: {properties_count}")
        print(f"   Floor plans: {floor_plans_count}")
        print(f"   Property search: {search_method}")
        print(f"   Floor plan search: {floor_plan_method}")
        print(f"   Processing time: {processing_time}s")
        
        # Validate expectations
        if "expected" in test_case:
            exp = test_case["expected"]
            
            if "min_properties" in exp:
                assert properties_count >= exp["min_properties"], \
                    f"Expected at least {exp['min_properties']} properties, got {properties_count}"
                print(f"   ✅ Properties >= {exp['min_properties']}")
            
            if "min_floor_plans" in exp:
                assert floor_plans_count >= exp["min_floor_plans"], \
                    f"Expected at least {exp['min_floor_plans']} floor plans, got {floor_plans_count}"
                print(f"   ✅ Floor plans >= {exp['min_floor_plans']}")
            
            if "max_floor_plans" in exp:
                assert floor_plans_count <= exp["max_floor_plans"], \
                    f"Expected at most {exp['max_floor_plans']} floor plans, got {floor_plans_count}"
                print(f"   ✅ Floor plans <= {exp['max_floor_plans']}")
            
            if "search_method" in exp:
                assert search_method == exp["search_method"], \
                    f"Expected search method '{exp['search_method']}', got '{search_method}'"
                print(f"   ✅ Search method: {search_method}")
            
            if "floor_plan_method" in exp:
                assert floor_plan_method == exp["floor_plan_method"], \
                    f"Expected floor plan method '{exp['floor_plan_method']}', got '{floor_plan_method}'"
                print(f"   ✅ Floor plan method: {floor_plan_method}")
            
            if "intent" in exp:
                assert result["intent"] == exp["intent"], \
                    f"Expected intent '{exp['intent']}', got '{result['intent']}'"
                print(f"   ✅ Intent: {result['intent']}")
        
        # Validate data quality for properties
        if properties_count > 0:
            first_prop = result["properties"][0]
            required_fields = ["Property_ID", "Building_Name", "Bedrooms", "Price", "latitude", "longitude"]
            
            for field in required_fields:
                assert field in first_prop, f"Missing required field '{field}' in property"
            
            print(f"\n   Sample property:")
            print(f"      {first_prop['Building_Name']}")
            print(f"      {first_prop['Bedrooms']}BR - AED {first_prop['Price']:,}")
            print(f"      Location: ({first_prop['latitude']}, {first_prop['longitude']})")
        
        # Validate data quality for floor plans
        if floor_plans_count > 0:
            first_fp = result["floor_plan_images"][0]
            required_fp_fields = ["id", "project_slug", "bedrooms", "imageUrl"]
            
            for field in required_fp_fields:
                assert field in first_fp, f"Missing required field '{field}' in floor plan"
            
            print(f"\n   Sample floor plan:")
            print(f"      Project: {first_fp['project_slug']}")
            print(f"      {first_fp['bedrooms']}BR - {first_fp.get('sqft')} sqft")
            print(f"      Open Kitchen: {first_fp.get('hasOpenKitchen')}")
            print(f"      Balcony: {first_fp.get('hasBalcony')}")
            print(f"      Image: {first_fp['imageUrl'][:60]}...")
        
        print(f"\n✅ TEST PASSED: {test_case['name']}")
        
        return {
            "test_name": test_case["name"],
            "status": "PASSED",
            "properties": properties_count,
            "floor_plans": floor_plans_count,
            "processing_time": processing_time
        }
        
    except AssertionError as e:
        print(f"\n❌ TEST FAILED: {test_case['name']}")
        print(f"   Error: {e}")
        return {
            "test_name": test_case["name"],
            "status": "FAILED",
            "error": str(e)
        }
    
    except Exception as e:
        print(f"\n❌ TEST ERROR: {test_case['name']}")
        print(f"   Error: {e}")
        import traceback
        traceback.print_exc()
        return {
            "test_name": test_case["name"],
            "status": "ERROR",
            "error": str(e)
        }


async def run_comprehensive_tests():
    """Run all end-to-end tests"""
    
    print("\n" + "="*60)
    print("🧪 COMPREHENSIVE END-TO-END TESTING")
    print("="*60)
    print(f"Testing endpoint: {BASE_URL}/search")
    
    test_cases = [
        # ═══════════════════════════════════════════════════════════
        # SEMANTIC PROPERTY SEARCH TESTS
        # ═══════════════════════════════════════════════════════════
        {
            "name": "Semantic Search - Natural Language",
            "text": "cozy apartment for a couple in Dubai Marina",
            "session_id": "e2e-semantic-001",
            "expected": {
                "min_properties": 10,
                "search_method": "semantic_qdrant",
                "intent": "search"
            }
        },
        {
            "name": "Semantic Search - Specific 2BR in Marina",
            "text": "2 bedroom apartment in Dubai Marina",
            "session_id": "e2e-semantic-002",
            "expected": {
                "min_properties": 5,
                "search_method": "semantic_qdrant",
                "intent": "search"
            }
        },
        {
            "name": "Semantic Search - Location Query",
            "text": "modern apartment in Marina for young professionals",
            "session_id": "e2e-semantic-003",
            "expected": {
                "min_properties": 10,
                "search_method": "semantic_qdrant"
            }
        },
        
        # ═══════════════════════════════════════════════════════════
        # VISUAL SEARCH TESTS (Property + Floor Plans)
        # ═══════════════════════════════════════════════════════════
        {
            "name": "Visual Search - Open Kitchen",
            "text": "2 bedroom apartment with open kitchen in Dubai Marina",
            "session_id": "e2e-visual-001",
            "expected": {
                "min_properties": 5,
                "min_floor_plans": 5,
                "search_method": "semantic_qdrant",
                "floor_plan_method": "qdrant_semantic"
            }
        },
        {
            "name": "Visual Search - Corner Unit with Balcony",
            "text": "corner unit with balcony",
            "session_id": "e2e-visual-002",
            "expected": {
                "min_properties": 10,
                "min_floor_plans": 5,
                "search_method": "semantic_qdrant",
                "floor_plan_method": "qdrant_semantic"
            }
        },
        {
            "name": "Visual Search - 3BR with Open Kitchen and Balcony",
            "text": "3 bedroom unit with open kitchen and balcony",
            "session_id": "e2e-visual-003",
            "expected": {
                "min_floor_plans": 1,
                "floor_plan_method": "qdrant_semantic"
            }
        },
        
        # ═══════════════════════════════════════════════════════════
        # DIRECT SQL SEARCH TESTS
        # ═══════════════════════════════════════════════════════════
        {
            "name": "Direct SQL - Price Filter Only",
            "text": "properties under 1M AED",
            "session_id": "e2e-sql-001",
            "expected": {
                "min_properties": 10,
                "search_method": "direct_sql",
                "floor_plan_method": "none"
            }
        },
        {
            "name": "Direct SQL - Price Range",
            "text": "luxury property under 2M AED",
            "session_id": "e2e-sql-002",
            "expected": {
                "min_properties": 10,
                "search_method": "direct_sql",
                "max_floor_plans": 0
            }
        },
        
        # ═══════════════════════════════════════════════════════════
        # QUESTION/RAG TESTS
        # ═══════════════════════════════════════════════════════════
        {
            "name": "Question - Average Price",
            "text": "What's the average price in Dubai Marina?",
            "session_id": "e2e-rag-001",
            "expected": {
                "intent": "question",
                "min_properties": 0,
                "max_floor_plans": 0
            }
        },
        {
            "name": "Question - Market Info",
            "text": "Tell me about the real estate market in JBR",
            "session_id": "e2e-rag-002",
            "expected": {
                "intent": "question"
            }
        },
        
        # ═══════════════════════════════════════════════════════════
        # EDGE CASES
        # ═══════════════════════════════════════════════════════════
        {
            "name": "Edge Case - Very Specific (unlikely match)",
            "text": "10 bedroom mansion with helipad",
            "session_id": "e2e-edge-001",
            "expected": {
                "intent": "search"
            }
        },
        {
            "name": "Edge Case - Vague Query",
            "text": "nice place",
            "session_id": "e2e-edge-002",
            "expected": {
                "intent": "search"
            }
        },
        {
            "name": "Edge Case - Mixed Language (if applicable)",
            "text": "شقة في دبي مارينا",  # "Apartment in Dubai Marina" in Arabic
            "session_id": "e2e-edge-003",
            "expected": {
                "intent": "search"
            }
        },
        
        # ═══════════════════════════════════════════════════════════
        # DATA QUALITY TESTS
        # ═══════════════════════════════════════════════════════════
        {
            "name": "Data Quality - Multiple Filters",
            "text": "2 bedroom apartment under 1.5M in Dubai Marina for rent",
            "session_id": "e2e-quality-001",
            "expected": {
                "search_method": "semantic_qdrant"
            }
        }
    ]
    
    # Run all tests
    results = []
    async with httpx.AsyncClient() as client:
        for test_case in test_cases:
            result = await test_endpoint(client, test_case)
            results.append(result)
            await asyncio.sleep(0.5)  # Small delay between tests
    
    # Summary
    print("\n" + "="*60)
    print("📊 TEST SUMMARY")
    print("="*60)
    
    passed = sum(1 for r in results if r["status"] == "PASSED")
    failed = sum(1 for r in results if r["status"] == "FAILED")
    errors = sum(1 for r in results if r["status"] == "ERROR")
    
    print(f"\n   Total tests: {len(results)}")
    print(f"   ✅ Passed: {passed}")
    print(f"   ❌ Failed: {failed}")
    print(f"   ⚠️ Errors: {errors}")
    
    if failed > 0 or errors > 0:
        print(f"\n   Failed/Error tests:")
        for r in results:
            if r["status"] != "PASSED":
                print(f"      - {r['test_name']}: {r.get('error', 'Unknown')}")
    
    # Performance stats
    processing_times = [r.get("processing_time", 0) for r in results if "processing_time" in r]
    if processing_times:
        avg_time = sum(processing_times) / len(processing_times)
        max_time = max(processing_times)
        min_time = min(processing_times)
        
        print(f"\n   Performance:")
        print(f"      Average: {avg_time:.2f}s")
        print(f"      Min: {min_time:.2f}s")
        print(f"      Max: {max_time:.2f}s")
    
    # Final verdict
    print("\n" + "="*60)
    if passed == len(results):
        print("🎉 ALL TESTS PASSED - PRODUCTION READY!")
    elif failed == 0 and errors == 0:
        print("✅ ALL TESTS COMPLETED")
    else:
        print("⚠️ SOME TESTS FAILED - REVIEW REQUIRED")
    print("="*60 + "\n")
    
    return results


if __name__ == "__main__":
    asyncio.run(run_comprehensive_tests())