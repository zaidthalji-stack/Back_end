"""
Location Search Integration Tests
Tests location features with full backend integration
"""

import requests
import json

BASE_URL = "http://localhost:8000"

def test_basic_location_search():
    """Test 1: Basic location search"""
    print("\n" + "="*60)
    print("🧪 TEST 1: BASIC LOCATION SEARCH")
    print("="*60)
    
    queries = [
        "2 bedroom apartment in Dubai Marina",  # Normal search
        "apartments within 2km of Dubai Mall",   # Proximity
        "properties near Downtown Dubai",        # Proximity (near)
    ]
    
    for query in queries:
        print(f"\n🔍 Query: '{query}'")
        
        response = requests.post(
            f"{BASE_URL}/search",
            json={"text": query, "session_id": "loc-test-1"}
        )
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Status: 200")
            print(f"   Properties: {len(data['properties'])}")
            
            # Check for location metadata
            location_filter = data['metadata'].get('location_filter')
            if location_filter:
                print(f"   Location filter: {location_filter.get('type')}")
                if location_filter.get('center'):
                    print(f"   Center: {location_filter['center']['name']}")
                if location_filter.get('radius_km'):
                    print(f"   Radius: {location_filter['radius_km']} km")
            
            # Check if properties have distance
            if data['properties'] and 'distance_km' in data['properties'][0]:
                print(f"   First property distance: {data['properties'][0]['distance_km']} km")
        else:
            print(f"❌ Status: {response.status_code}")
            print(f"   Error: {response.text}")

def test_isochrone_search():
    """Test 2: Isochrone (time-based) search"""
    print("\n" + "="*60)
    print("🧪 TEST 2: ISOCHRONE SEARCH")
    print("="*60)
    
    queries = [
        "apartments 15 minutes from Dubai Marina",
        "properties 20 minutes walking from Downtown",
    ]
    
    for query in queries:
        print(f"\n🔍 Query: '{query}'")
        
        response = requests.post(
            f"{BASE_URL}/search",
            json={"text": query, "session_id": "loc-test-2"}
        )
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Status: 200")
            print(f"   Properties: {len(data['properties'])}")
            
            location_filter = data['metadata'].get('location_filter')
            if location_filter:
                print(f"   Type: {location_filter.get('type')}")
                print(f"   Minutes: {location_filter.get('minutes')}")
                print(f"   Profile: {location_filter.get('profile')}")
        else:
            print(f"❌ Status: {response.status_code}")

def test_near_me_search():
    """Test 3: 'Near me' with user location"""
    print("\n" + "="*60)
    print("🧪 TEST 3: 'NEAR ME' SEARCH")
    print("="*60)
    
    # Simulate user in Dubai Marina
    user_location = {
        "latitude": 25.0812,
        "longitude": 55.1448
    }
    
    queries = [
        "properties near me",
        "apartments nearby",
    ]
    
    for query in queries:
        print(f"\n🔍 Query: '{query}'")
        
        response = requests.post(
            f"{BASE_URL}/search",
            json={
                "text": query,
                "session_id": "loc-test-3",
                "user_location": user_location
            }
        )
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Status: 200")
            print(f"   Properties: {len(data['properties'])}")
            
            # Show closest properties
            if data['properties']:
                print(f"   Closest 3:")
                for i, prop in enumerate(data['properties'][:3], 1):
                    distance = prop.get('distance_km', 'N/A')
                    name = prop.get('Building_Name') or prop.get('name', 'Unknown')
                    print(f"      {i}. {name}: {distance} km")
        else:
            print(f"❌ Status: {response.status_code}")

def test_combined_search():
    """Test 4: Combined filters (bedrooms + location)"""
    print("\n" + "="*60)
    print("🧪 TEST 4: COMBINED FILTERS")
    print("="*60)
    
    queries = [
        "2 bedroom apartment within 3km of Burj Khalifa",
        "3 bedroom villa near Dubai Marina",
    ]
    
    for query in queries:
        print(f"\n🔍 Query: '{query}'")
        
        response = requests.post(
            f"{BASE_URL}/search",
            json={"text": query, "session_id": "loc-test-4"}
        )
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Status: 200")
            print(f"   Properties: {len(data['properties'])}")
            
            search_params = data['metadata'].get('search_params', {})
            location_filter = data['metadata'].get('location_filter')
            
            print(f"   Bedrooms: {search_params.get('bedrooms', 'N/A')}")
            if location_filter:
                print(f"   Location: {location_filter.get('type')}")
                print(f"   Radius: {location_filter.get('radius_km', 'N/A')} km")
        else:
            print(f"❌ Status: {response.status_code}")

def test_location_fallback():
    """Test 5: Location query without results → fallback"""
    print("\n" + "="*60)
    print("🧪 TEST 5: LOCATION FALLBACK")
    print("="*60)
    
    # Query with impossible location
    query = "apartments within 1km of nonexistent place xyz"
    
    print(f"\n🔍 Query: '{query}'")
    
    response = requests.post(
        f"{BASE_URL}/search",
        json={"text": query, "session_id": "loc-test-5"}
    )
    
    if response.status_code == 200:
        data = response.json()
        print(f"✅ Status: 200 (graceful handling)")
        print(f"   Properties: {len(data['properties'])}")
        print(f"   Should return unfiltered results")
    else:
        print(f"❌ Status: {response.status_code}")

def run_all_tests():
    """Run all integration tests"""
    print("\n" + "="*60)
    print("🚀 LOCATION SEARCH - INTEGRATION TESTS")
    print("="*60)
    print(f"Testing: {BASE_URL}")
    print()
    
    test_basic_location_search()
    test_isochrone_search()
    test_near_me_search()
    test_combined_search()
    test_location_fallback()
    
    print("\n" + "="*60)
    print("✅ ALL INTEGRATION TESTS COMPLETE")
    print("="*60)

if __name__ == "__main__":
    run_all_tests()