"""
DIAGNOSTIC TEST - Response Format Verification
Tests the complete flow and examines actual vs expected response structure
"""

import requests
import json
from datetime import datetime

BASE_URL = "http://localhost:8000"

def print_section(title):
    print("\n" + "="*60)
    print(f"🔍 {title}")
    print("="*60)

def test_response_structure():
    """Test 1: Check complete response structure"""
    
    print_section("TEST 1: Response Structure Analysis")
    
    response = requests.post(
        f"{BASE_URL}/search",
        json={
            "text": "2 bedroom apartment in Dubai Marina",
            "session_id": "diagnostic-test-001"
        },
        timeout=60
    )
    
    print(f"\n📊 HTTP Status: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        
        print("\n🔑 Top-level keys in response:")
        for key in data.keys():
            print(f"   • {key}")
        
        print("\n📋 Response structure:")
        print(json.dumps({
            k: f"<{type(v).__name__}>" if not isinstance(v, (dict, list)) else 
               f"<{type(v).__name__} with {len(v)} items>" if isinstance(v, list) else
               f"<dict with keys: {list(v.keys())}>"
            for k, v in data.items()
        }, indent=2))
        
        # Check metadata
        if 'metadata' in data:
            print("\n🏷️  Metadata contents:")
            print(json.dumps(data['metadata'], indent=2))
        else:
            print("\n⚠️  NO METADATA in response")
        
        # Check properties
        if 'properties' in data:
            print(f"\n🏠 Properties: {len(data['properties'])} found")
            if data['properties']:
                print("\n   First property structure:")
                first_prop = data['properties'][0]
                for key in first_prop.keys():
                    print(f"      • {key}: {type(first_prop[key]).__name__}")
        else:
            print("\n⚠️  NO PROPERTIES in response")
        
        # Check floor plans
        if 'floor_plans' in data:
            print(f"\n🏗️  Floor plans: {len(data['floor_plans'])} found")
        else:
            print("\n⚠️  NO FLOOR_PLANS key in response")
        
        return data
    else:
        print(f"\n❌ Request failed: {response.status_code}")
        print(f"   Error: {response.text}")
        return None


def test_visual_search():
    """Test 2: Visual search with floor plans"""
    
    print_section("TEST 2: Visual Search (Floor Plans)")
    
    response = requests.post(
        f"{BASE_URL}/search",
        json={
            "text": "2 bedroom with open kitchen and balcony",
            "session_id": "diagnostic-test-002"
        },
        timeout=60
    )
    
    if response.status_code == 200:
        data = response.json()
        
        print(f"\n✅ Response received")
        print(f"   Properties: {len(data.get('properties', []))}")
        print(f"   Floor plans: {len(data.get('floor_plans', []))}")
        
        if 'metadata' in data:
            print(f"\n📊 Metadata:")
            meta = data['metadata']
            print(f"   Intent: {meta.get('intent', 'MISSING')}")
            print(f"   Property search: {meta.get('property_search_method', 'MISSING')}")
            print(f"   Floor plan search: {meta.get('floor_plan_search_method', 'MISSING')}")
        
        # Check if floor plans exist but aren't returned
        if data.get('properties', []) and not data.get('floor_plans', []):
            print("\n⚠️  ISSUE DETECTED:")
            print("   Properties found but NO floor plans in response")
            print("   This suggests floor plans are being filtered out")
        
        return data
    else:
        print(f"\n❌ Request failed: {response.status_code}")
        return None


def test_metadata_presence():
    """Test 3: Check if search method metadata is present"""
    
    print_section("TEST 3: Metadata Fields Check")
    
    test_cases = [
        ("Semantic search", "luxury apartment Dubai Marina"),
        ("Direct SQL", "properties under 1M AED"),
        ("Visual search", "corner unit with balcony"),
    ]
    
    results = []
    
    for name, query in test_cases:
        print(f"\n🧪 Testing: {name}")
        print(f"   Query: '{query}'")
        
        response = requests.post(
            f"{BASE_URL}/search",
            json={
                "text": query,
                "session_id": f"diagnostic-{name.lower().replace(' ', '-')}"
            },
            timeout=60
        )
        
        if response.status_code == 200:
            data = response.json()
            
            has_metadata = 'metadata' in data
            has_search_method = data.get('metadata', {}).get('property_search_method') is not None
            search_method = data.get('metadata', {}).get('property_search_method', 'MISSING')
            
            print(f"   ✓ Has metadata: {has_metadata}")
            print(f"   ✓ Has search_method: {has_search_method}")
            print(f"   ✓ Search method: {search_method}")
            
            results.append({
                'name': name,
                'has_metadata': has_metadata,
                'search_method': search_method
            })
        else:
            print(f"   ❌ Failed: {response.status_code}")
    
    return results


def main():
    """Run all diagnostic tests"""
    
    print("\n" + "="*60)
    print("🏥 DIAGNOSTIC TEST SUITE")
    print("="*60)
    print(f"Testing endpoint: {BASE_URL}/search")
    print(f"Time: {datetime.now().isoformat()}")
    
    try:
        # Test 1: Response structure
        response1 = test_response_structure()
        
        # Test 2: Visual search
        response2 = test_visual_search()
        
        # Test 3: Metadata
        metadata_results = test_metadata_presence()
        
        # Summary
        print_section("DIAGNOSTIC SUMMARY")
        
        print("\n📋 Key Findings:")
        
        if response1:
            has_metadata = 'metadata' in response1
            has_floor_plans_key = 'floor_plans' in response1
            has_search_method = response1.get('metadata', {}).get('property_search_method') is not None
            
            print(f"\n1. Response includes 'metadata': {'✅ YES' if has_metadata else '❌ NO'}")
            print(f"2. Response includes 'floor_plans': {'✅ YES' if has_floor_plans_key else '❌ NO'}")
            print(f"3. Metadata includes 'property_search_method': {'✅ YES' if has_search_method else '❌ NO'}")
            
            if not has_metadata:
                print("\n🔴 ISSUE: Metadata is missing from response")
                print("   Fix: Check response formatting in search_endpoint()")
            
            if not has_floor_plans_key:
                print("\n🔴 ISSUE: Floor plans key is missing")
                print("   Fix: Check if floor_plans are being included in return statement")
            
            if has_metadata and not has_search_method:
                print("\n🔴 ISSUE: Metadata exists but missing search_method field")
                print("   Fix: Check metadata construction in orchestrator")
        
        print("\n" + "="*60)
        print("✅ DIAGNOSTIC COMPLETE")
        print("="*60)
        
    except Exception as e:
        print(f"\n❌ Diagnostic failed: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()