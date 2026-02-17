"""
Mapbox Location Intelligence Handler
Provides geocoding, proximity search, isochrones, and spatial queries
"""

from typing import Dict, Any, List, Optional, Tuple
import httpx
import os
from math import radians, cos, sin, asin, sqrt
import asyncio
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class MapboxHandler:
    """
    Handles all Mapbox API interactions for location intelligence
    - Geocoding (address → coordinates)
    - Reverse geocoding (coordinates → address)
    - Distance calculations
    - Isochrone generation (travel time areas)
    - POI search
    """
    
    def __init__(self):
        self.api_key = os.getenv("MAPBOX_TOKEN")
        if not self.api_key:
            raise ValueError("MAPBOX_TOKEN not set in environment")
        
        self.base_url = "https://api.mapbox.com"
        
        # Dubai bounds for validation
        self.dubai_bounds = {
            "min_lat": 24.7,
            "max_lat": 25.5,
            "min_lon": 54.9,
            "max_lon": 55.6
        }
    
    def is_in_dubai(self, lat: float, lon: float) -> bool:
        """Check if coordinates are within Dubai bounds"""
        return (
            self.dubai_bounds["min_lat"] <= lat <= self.dubai_bounds["max_lat"] and
            self.dubai_bounds["min_lon"] <= lon <= self.dubai_bounds["max_lon"]
        )
    
    def haversine_distance(
        self,
        lat1: float, lon1: float,
        lat2: float, lon2: float
    ) -> float:
        """
        Calculate distance between two points using Haversine formula
        Returns distance in kilometers
        """
        # Convert to radians
        lat1, lon1, lat2, lon2 = map(radians, [lat1, lon1, lat2, lon2])
        
        # Haversine formula
        dlat = lat2 - lat1
        dlon = lon2 - lon1
        a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
        c = 2 * asin(sqrt(a))
        
        # Earth radius in kilometers
        r = 6371
        
        return c * r
    
    async def geocode(
        self,
        query: str,
        limit: int = 5,
        bbox: Optional[List[float]] = None
    ) -> List[Dict[str, Any]]:
        """
        Geocode an address/place to coordinates
        
        Args:
            query: Address or place name (e.g., "Dubai Marina", "Burj Khalifa")
            limit: Max number of results
            bbox: Bounding box [min_lon, min_lat, max_lon, max_lat]
        
        Returns:
            List of locations with coordinates and metadata
        """
        
        # Default to Dubai bounds if not specified
        if bbox is None:
            bbox = [
                self.dubai_bounds["min_lon"],
                self.dubai_bounds["min_lat"],
                self.dubai_bounds["max_lon"],
                self.dubai_bounds["max_lat"]
            ]
        
        query_enhanced = query
        if "dubai" not in query.lower():
            query_enhanced = f"{query} Dubai"  
        print(f"🗺️ Geocoding: {query_enhanced}")

        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.base_url}/geocoding/v5/mapbox.places/{query}.json",
                    params={
                        "access_token": self.api_key,
                        "limit": limit,
                        "bbox": ",".join(map(str, bbox)),
                        "types": "place,locality,neighborhood,address,poi"
                    },
                    timeout=10.0
                )
                
                if response.status_code != 200:
                    print(f"❌ Geocoding failed: {response.status_code}")
                    return []
                
                data = response.json()
                features = data.get("features", [])
                
                results = []
                for feature in features:
                    coords = feature["geometry"]["coordinates"]
                    
                    results.append({
                        "name": feature.get("text", ""),
                        "place_name": feature.get("place_name", ""),
                        "longitude": coords[0],
                        "latitude": coords[1],
                        "type": feature.get("place_type", ["unknown"])[0],
                        "relevance": feature.get("relevance", 0),
                        "bbox": feature.get("bbox"),
                    })
                
                print(f"✅ Found {len(results)} locations")
                return results
                
        except Exception as e:
            print(f"❌ Geocoding error: {e}")
            return []
    
    async def reverse_geocode(
        self,
        latitude: float,
        longitude: float
    ) -> Optional[Dict[str, Any]]:
        """
        Reverse geocode coordinates to address/place
        
        Args:
            latitude: Latitude
            longitude: Longitude
        
        Returns:
            Location info with address
        """
        
        print(f"🗺️ Reverse geocoding: ({latitude}, {longitude})")
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.base_url}/geocoding/v5/mapbox.places/{longitude},{latitude}.json",
                    params={
                        "access_token": self.api_key,
                        "types": "place,locality,neighborhood,address"
                    },
                    timeout=10.0
                )
                
                if response.status_code != 200:
                    print(f"❌ Reverse geocoding failed: {response.status_code}")
                    return None
                
                data = response.json()
                features = data.get("features", [])
                
                if not features:
                    return None
                
                feature = features[0]
                
                result = {
                    "place_name": feature.get("place_name", ""),
                    "text": feature.get("text", ""),
                    "type": feature.get("place_type", ["unknown"])[0],
                    "latitude": latitude,
                    "longitude": longitude,
                }
                
                print(f"✅ Location: {result['place_name']}")
                return result
                
        except Exception as e:
            print(f"❌ Reverse geocoding error: {e}")
            return None
    
    async def get_isochrone(
        self,
        latitude: float,
        longitude: float,
        minutes: int = 15,
        profile: str = "driving"
    ) -> Optional[Dict[str, Any]]:
        """
        Get isochrone (reachable area within time)
        
        Args:
            latitude: Starting latitude
            longitude: Starting longitude
            minutes: Travel time in minutes (max 60)
            profile: Travel mode (driving, walking, cycling)
        
        Returns:
            GeoJSON polygon of reachable area
        """
        
        print(f"🗺️ Generating {minutes}-min {profile} isochrone from ({latitude}, {longitude})")
        
        # Validate profile
        if profile not in ["driving", "walking", "cycling"]:
            profile = "driving"
        
        # Mapbox uses seconds
        seconds = minutes * 60
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.base_url}/isochrone/v1/mapbox/{profile}/{longitude},{latitude}",
                    params={
                        "access_token": self.api_key,
                        "contours_minutes": minutes,
                        "polygons": "true"
                    },
                    timeout=15.0
                )
                
                if response.status_code != 200:
                    print(f"❌ Isochrone failed: {response.status_code}")
                    return None
                
                data = response.json()
                features = data.get("features", [])
                
                if not features:
                    return None
                
                print(f"✅ Isochrone generated")
                
                return {
                    "type": "Feature",
                    "geometry": features[0]["geometry"],
                    "properties": {
                        "minutes": minutes,
                        "profile": profile,
                        "center": [longitude, latitude]
                    }
                }
                
        except Exception as e:
            print(f"❌ Isochrone error: {e}")
            return None
    
    async def find_nearby_pois(
        self,
        latitude: float,
        longitude: float,
        poi_type: str,
        radius_km: float = 2.0,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Find nearby Points of Interest (POIs)
        
        Args:
            latitude: Center latitude
            longitude: Center longitude
            poi_type: Type of POI (metro, school, hospital, mall, etc.)
            radius_km: Search radius in kilometers
            limit: Max results
        
        Returns:
            List of nearby POIs with distances
        """
        
        print(f"🗺️ Finding {poi_type} within {radius_km}km of ({latitude}, {longitude})")
        
        # Build search query
        search_query = f"{poi_type} Dubai"
        
        try:
            # Use geocoding to find POIs
            pois = await self.geocode(search_query, limit=limit * 2)
            
            # Filter by distance and add distance info
            nearby = []
            for poi in pois:
                distance = self.haversine_distance(
                    latitude, longitude,
                    poi["latitude"], poi["longitude"]
                )
                
                if distance <= radius_km:
                    poi["distance_km"] = round(distance, 2)
                    nearby.append(poi)
            
            # Sort by distance
            nearby.sort(key=lambda x: x["distance_km"])
            
            # Limit results
            nearby = nearby[:limit]
            
            print(f"✅ Found {len(nearby)} {poi_type} nearby")
            return nearby
            
        except Exception as e:
            print(f"❌ POI search error: {e}")
            return []


# Singleton instance
mapbox_handler = MapboxHandler()


# Test function
async def test_mapbox_handler():
    """Test Mapbox handler"""
    
    print("\n" + "="*60)
    print("🧪 TESTING MAPBOX HANDLER")
    print("="*60)
    
    # Test 1: Geocode
    print("\n📊 Test 1: Geocode 'Dubai Marina'")
    locations = await mapbox_handler.geocode("Dubai Marina")
    if locations:
        loc = locations[0]
        print(f"   ✅ {loc['place_name']}")
        print(f"   📍 ({loc['latitude']}, {loc['longitude']})")
    
    # Test 2: Reverse geocode
    print("\n📊 Test 2: Reverse Geocode")
    location = await mapbox_handler.reverse_geocode(25.0812, 55.1448)
    if location:
        print(f"   ✅ {location['place_name']}")
    
    # Test 3: Distance calculation
    print("\n📊 Test 3: Distance Calculation")
    distance = mapbox_handler.haversine_distance(
        25.0812, 55.1448,  # Dubai Marina
        25.1972, 55.2744   # Burj Khalifa
    )
    print(f"   ✅ Dubai Marina to Burj Khalifa: {distance:.2f} km")
    
    # Test 4: Isochrone
    print("\n📊 Test 4: 15-min Driving Isochrone")
    isochrone = await mapbox_handler.get_isochrone(
        25.0812, 55.1448,
        minutes=15,
        profile="driving"
    )
    if isochrone:
        print(f"   ✅ Isochrone generated")
    
    # Test 5: Nearby POIs
    print("\n📊 Test 5: Find Nearby Metro Stations")
    metros = await mapbox_handler.find_nearby_pois(
        25.0812, 55.1448,
        "metro station",
        radius_km=3.0,
        limit=5
    )
    for i, metro in enumerate(metros, 1):
        print(f"   {i}. {metro['name']} - {metro['distance_km']} km")
    
    print("\n" + "="*60)
    print("✅ MAPBOX TESTS COMPLETE")
    print("="*60 + "\n")


if __name__ == "__main__":
    asyncio.run(test_mapbox_handler())