"""
Quick test for coordinate validation
"""
import requests

BASE_URL = "http://localhost:8000"

print("Testing coordinate validation...")

# Test 1: Invalid latitude
print("\n1. Invalid latitude (91.0):")
response = requests.post(
    f"{BASE_URL}/search",
    json={
        "text": "properties near me",
        "user_location": {"latitude": 91.0, "longitude": 55.0}
    }
)
print(f"   Status: {response.status_code}")
print(f"   Expected: 400")
print(f"   Response: {response.text[:200]}")

# Test 2: Invalid longitude
print("\n2. Invalid longitude (181.0):")
response = requests.post(
    f"{BASE_URL}/search",
    json={
        "text": "properties near me",
        "user_location": {"latitude": 25.0, "longitude": 181.0}
    }
)
print(f"   Status: {response.status_code}")
print(f"   Expected: 400")
print(f"   Response: {response.text[:200]}")

# Test 3: Empty query
print("\n3. Empty query:")
response = requests.post(
    f"{BASE_URL}/search",
    json={
        "text": ""
    }
)
print(f"   Status: {response.status_code}")
print(f"   Expected: 400")
print(f"   Response: {response.text[:200]}")

# Test 4: Valid query
print("\n4. Valid query:")
response = requests.post(
    f"{BASE_URL}/search",
    json={
        "text": "2 bedroom apartment"
    }
)
print(f"   Status: {response.status_code}")
print(f"   Expected: 200")
print(f"   Properties: {len(response.json().get('properties', []))}")