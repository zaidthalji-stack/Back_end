"""
Location-Based Search Integration
Adds proximity, isochrone, and POI filtering to property search
"""

from typing import Dict, Any, List, Optional
import re
import asyncio
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

from mapbox_handler import mapbox_handler


class LocationSearchEngine:
    """
    Enhances property search with location intelligence
    - Filter by proximity to point
    - Filter by isochrone (travel time)
    - Filter by nearby POIs
    """
    
    def __init__(self):
        self.mapbox = mapbox_handler
    
    async def parse_location_query(self, query: str) -> Dict[str, Any]:
        """
        Extract location-based search parameters from query
        
        Examples:
        - "properties near me" → user_location required
        - "within 2km of Dubai Mall" → proximity search
        - "15 minutes from DIFC" → isochrone search
        - "near metro station" → POI proximity
        """
        
        query_lower = query.lower()
        location_params = {
            "type": None,
            "center": None,
            "radius_km": None,
            "minutes": None,
            "profile": "driving",
            "poi_type": None,
        }
        
        # Detect "near me" queries
        if "near me" in query_lower or "nearby" in query_lower or "around me" in query_lower:
            location_params["type"] = "proximity"
            location_params["radius_km"] = 2.0  # Default 2km
            print(f"🎯 Detected 'near me' query")
            return location_params
        
        # Detect proximity queries ("within X km of Y")
        if "within" in query_lower and ("km" in query_lower or "kilometer" in query_lower):
            # Extract radius
            radius_match = re.search(r'(\d+\.?\d*)\s*k', query_lower)
            if radius_match:
                location_params["radius_km"] = float(radius_match.group(1))
                print(f"🎯 Detected proximity search: {location_params['radius_km']} km")
            
            # Extract location
            location_match = re.search(r'of\s+(.+?)(?:\s+in|\s+dubai|\s*$)', query, re.IGNORECASE)
            if location_match:
                location_name = location_match.group(1).strip()
                
                print(f"📍 Geocoding: {location_name}")
                # Geocode the location
                locations = await self.mapbox.geocode(location_name)
                if locations:
                    location_params["center"] = {
                        "latitude": locations[0]["latitude"],
                        "longitude": locations[0]["longitude"],
                        "name": locations[0]["place_name"]
                    }
                    location_params["type"] = "proximity"
                    print(f"✅ Found: {location_params['center']['name']}")
        
        # Detect isochrone queries ("X minutes from Y")
        if "minute" in query_lower and "from" in query_lower:
            # Extract minutes
            minutes_match = re.search(r'(\d+)\s*minute', query_lower)
            if minutes_match:
                location_params["minutes"] = int(minutes_match.group(1))
                print(f"🎯 Detected isochrone search: {location_params['minutes']} minutes")
            
            # Extract location
            location_match = re.search(r'from\s+(.+?)(?:\s+in|\s+by|\s+dubai|\s*$)', query, re.IGNORECASE)
            if location_match:
                location_name = location_match.group(1).strip()
                
                print(f"📍 Geocoding: {location_name}")
                # Geocode the location
                locations = await self.mapbox.geocode(location_name)
                if locations:
                    location_params["center"] = {
                        "latitude": locations[0]["latitude"],
                        "longitude": locations[0]["longitude"],
                        "name": locations[0]["place_name"]
                    }
                    location_params["type"] = "isochrone"
                    print(f"✅ Found: {location_params['center']['name']}")
            
            # Detect travel mode
            if "walk" in query_lower or "walking" in query_lower:
                location_params["profile"] = "walking"
                print(f"🚶 Travel mode: walking")
            elif "drive" in query_lower or "driving" in query_lower or "car" in query_lower:
                location_params["profile"] = "driving"
                print(f"🚗 Travel mode: driving")
        
        # Detect POI queries ("near metro", "close to school")
        poi_keywords = {
            "metro": "metro station",
            "subway": "metro station",
            "school": "school",
            "hospital": "hospital",
            "clinic": "hospital",
            "mall": "shopping mall",
            "shopping": "shopping mall",
            "beach": "beach",
            "park": "park",
            "mosque": "mosque",
            "gym": "gym",
        }
        
        for keyword, poi_type in poi_keywords.items():
            if keyword in query_lower and ("near" in query_lower or "close" in query_lower):
                location_params["type"] = "poi"
                location_params["poi_type"] = poi_type
                location_params["radius_km"] = 1.0  # Default 1km for POIs
                print(f"🎯 Detected POI search: {poi_type}")
                break
        
        return location_params
    
    def filter_by_proximity(
        self,
        properties: List[Dict[str, Any]],
        center_lat: float,
        center_lon: float,
        radius_km: float
    ) -> List[Dict[str, Any]]:
        """
        Filter properties within radius of center point
        
        Args:
            properties: List of property dictionaries
            center_lat: Center latitude
            center_lon: Center longitude
            radius_km: Radius in kilometers
        
        Returns:
            Filtered and sorted properties with distance
        """
        
        print(f"📍 Filtering {len(properties)} properties within {radius_km}km of ({center_lat:.4f}, {center_lon:.4f})")
        
        filtered = []
        
        for prop in properties:
            # Try different property formats
            prop_lat = prop.get("latitude") or prop.get("Latitude")
            prop_lon = prop.get("longitude") or prop.get("Longitude")
            
            if not prop_lat or not prop_lon:
                continue
            
            distance = self.mapbox.haversine_distance(
                center_lat, center_lon,
                prop_lat, prop_lon
            )
            
            if distance <= radius_km:
                prop["distance_km"] = round(distance, 2)
                prop["distance_meters"] = round(distance * 1000, 0)
                filtered.append(prop)
        
        # Sort by distance (closest first)
        filtered.sort(key=lambda x: x.get("distance_km", 999))
        
        print(f"✅ Found {len(filtered)} properties within radius")
        
        return filtered
    
    async def filter_by_isochrone(
        self,
        properties: List[Dict[str, Any]],
        center_lat: float,
        center_lon: float,
        minutes: int,
        profile: str = "driving"
    ) -> List[Dict[str, Any]]:
        """
        Filter properties within travel time isochrone
        
        Args:
            properties: List of property dictionaries
            center_lat: Center latitude
            center_lon: Center longitude
            minutes: Travel time in minutes
            profile: Travel mode (driving, walking, cycling)
        
        Returns:
            Filtered properties within travel time
        """
        
        print(f"🚗 Filtering properties within {minutes} min {profile} from ({center_lat:.4f}, {center_lon:.4f})")
        
        # Get isochrone polygon
        isochrone = await self.mapbox.get_isochrone(
            center_lat, center_lon,
            minutes, profile
        )
        
        if not isochrone:
            print("⚠️ Could not generate isochrone, falling back to proximity estimate")
            # Estimate: 15 min drive ≈ 10 km, 15 min walk ≈ 1.5 km
            radius = 10 if profile == "driving" else 1.5
            radius = radius * (minutes / 15)
            return self.filter_by_proximity(properties, center_lat, center_lon, radius)
        
        # For MVP: Use estimated radius based on travel time
        # Full implementation would use point-in-polygon check with shapely
        if profile == "driving":
            # Approximate: 40 km/h average in Dubai traffic
            estimated_radius = (40 / 60) * minutes
        elif profile == "walking":
            # Approximate: 5 km/h walking speed
            estimated_radius = (5 / 60) * minutes
        else:  # cycling
            # Approximate: 15 km/h cycling speed
            estimated_radius = (15 / 60) * minutes
        
        print(f"📏 Estimated radius: {estimated_radius:.2f} km")
        
        filtered = self.filter_by_proximity(properties, center_lat, center_lon, estimated_radius)
        
        # Add isochrone metadata
        for prop in filtered:
            prop["within_isochrone"] = True
            prop["travel_minutes"] = minutes
            prop["travel_profile"] = profile
        
        return filtered
    
    async def apply_location_filters(
        self,
        properties: List[Dict[str, Any]],
        location_params: Dict[str, Any],
        user_location: Optional[Dict[str, float]] = None
    ) -> List[Dict[str, Any]]:
        """
        Apply location filters to properties
        
        Args:
            properties: List of properties to filter
            location_params: Parsed location parameters
            user_location: User's GPS location {"latitude": X, "longitude": Y}
        
        Returns:
            Filtered properties
        """
        
        if not location_params.get("type"):
            # No location filtering
            return properties
        
        location_type = location_params["type"]
        
        # Handle "near me" queries
        if location_type == "proximity" and not location_params.get("center"):
            if not user_location:
                print("⚠️ 'Near me' query but no user location provided")
                return properties
            
            location_params["center"] = {
                "latitude": user_location["latitude"],
                "longitude": user_location["longitude"],
                "name": "Your Location"
            }
        
        # Apply proximity filter
        if location_type == "proximity":
            center = location_params["center"]
            radius = location_params.get("radius_km", 2.0)
            
            return self.filter_by_proximity(
                properties,
                center["latitude"],
                center["longitude"],
                radius
            )
        
        # Apply isochrone filter
        elif location_type == "isochrone":
            center = location_params["center"]
            minutes = location_params.get("minutes", 15)
            profile = location_params.get("profile", "driving")
            
            return await self.filter_by_isochrone(
                properties,
                center["latitude"],
                center["longitude"],
                minutes,
                profile
            )
        
        # Apply POI filter
        elif location_type == "poi":
            # This would require POI database or additional Mapbox calls
            # For MVP, return unfiltered (implement in Phase 4)
            print("⚠️ POI filtering not yet implemented")
            return properties
        
        return properties


# Singleton
location_search_engine = LocationSearchEngine()


# Test
async def test_location_search():
    """Test location search parsing"""
    
    print("\n" + "="*60)
    print("🧪 TESTING LOCATION SEARCH ENGINE")
    print("="*60)
    
    # Test 1: Parse queries
    queries = [
        "properties near me",
        "apartments within 2km of Dubai Mall",
        "15 minutes from DIFC",
        "properties near metro station",
        "villas within 5km of Downtown Dubai",
        "20 minutes walking from Dubai Marina",
    ]
    
    print("\n📊 Test 1: Query Parsing")
    print("-" * 60)
    
    for query in queries:
        print(f"\n🔍 Query: '{query}'")
        params = await location_search_engine.parse_location_query(query)
        print(f"   Type: {params['type']}")
        if params.get('center'):
            print(f"   Center: {params['center']['name']}")
            print(f"   Coords: ({params['center']['latitude']:.4f}, {params['center']['longitude']:.4f})")
        if params.get('radius_km'):
            print(f"   Radius: {params['radius_km']} km")
        if params.get('minutes'):
            print(f"   Time: {params['minutes']} min ({params['profile']})")
        if params.get('poi_type'):
            print(f"   POI: {params['poi_type']}")
    
    # Test 2: Distance filtering
    print("\n" + "-" * 60)
    print("📊 Test 2: Proximity Filtering")
    print("-" * 60)
    
    # Mock properties
    mock_properties = [
        {"id": "1", "name": "Property A", "latitude": 25.0812, "longitude": 55.1448},  # Dubai Marina
        {"id": "2", "name": "Property B", "latitude": 25.1972, "longitude": 55.2744},  # Downtown
        {"id": "3", "name": "Property C", "latitude": 25.0657, "longitude": 55.1393},  # JBR
    ]
    
    # Filter within 2km of Dubai Marina
    filtered = location_search_engine.filter_by_proximity(
        mock_properties,
        25.0812, 55.1448,
        2.0
    )
    
    print(f"\n✅ Filtered results:")
    for prop in filtered:
        print(f"   {prop['name']}: {prop['distance_km']} km")
    
    print("\n" + "="*60)
    print("✅ LOCATION SEARCH TESTS COMPLETE")
    print("="*60 + "\n")


if __name__ == "__main__":
    asyncio.run(test_location_search())