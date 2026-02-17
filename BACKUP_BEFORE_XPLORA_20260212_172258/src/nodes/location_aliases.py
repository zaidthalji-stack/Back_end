"""
Location Alias Handler - Market-Aware Version
Expands abbreviations and location names dynamically across markets
Integrates with MarketConfig for scalability
"""

from typing import Dict, List, Optional
import re

class MarketAwareLocationHandler:
    """
    Market-aware location intelligence
    Uses MarketConfig to adapt to different cities
    """
    
    def __init__(self, market_config):
        """Initialize with market configuration"""
        self.market = market_config
        self.abbreviations = market_config.abbreviations
        self.aliases = market_config.aliases  
        self.landmarks = market_config.landmarks
        self.metro_stations = market_config.metro_stations
    
    def expand_query(self, query: str) -> Dict:
        """
        Expand abbreviations and aliases in query
        
        Returns:
            {
                "original": original query,
                "expanded": expanded query,
                "market": market info,
                "detected_locations": [...],
                "detected_landmarks": [...],
                "detected_abbreviations": [...]
            }
        """
        
        expanded = query
        detected_abbrevs = []
        detected_locations = []
        detected_landmarks = []
        
        # 1. Expand market-specific abbreviations
        for abbrev, full_name in self.abbreviations.items():
            pattern = r'\b' + re.escape(abbrev) + r'\b'
            if re.search(pattern, expanded, re.IGNORECASE):
                detected_abbrevs.append({'abbrev': abbrev, 'full': full_name})
                expanded = re.sub(pattern, full_name, expanded, flags=re.IGNORECASE)
        
        # 2. Detect landmarks
        for landmark, info in self.landmarks.items():
            if landmark.lower() in expanded.lower():
                detected_landmarks.append({
                    'name': landmark,
                    'lat': info['lat'],
                    'lng': info['lng']
                })
        
        # 3. Detect known locations (from aliases)
        for location, alias_list in self.aliases.items():
            if location.lower() in expanded.lower():
                detected_locations.append(location)
            for alias in alias_list:
                if alias.lower() in expanded.lower():
                    detected_locations.append(location)
                    break
        
        return {
            "original": query,
            "expanded": expanded,
            "market": {
                "id": self.market.market_id,
                "name": self.market.name,
                "country": self.market.country
            },
            "detected_abbreviations": detected_abbrevs,
            "detected_locations": list(set(detected_locations)),
            "detected_landmarks": detected_landmarks,
            "has_changes": expanded != query
        }
    
    def suggest_alternatives(self, location: str) -> List[str]:
        """Suggest alternative location names"""
        location_lower = location.lower()
        suggestions = []
        
        # Check abbreviations
        for abbrev, full_name in self.abbreviations.items():
            if abbrev.lower() == location_lower:
                suggestions.append(full_name)
        
        # Check aliases
        for main_loc, alias_list in self.aliases.items():
            if main_loc.lower() == location_lower:
                suggestions.extend(alias_list)
            elif location_lower in [a.lower() for a in alias_list]:
                suggestions.append(main_loc)
        
        return list(set(suggestions))[:5]
    
    def get_nearby_metro_stations(self, lat: float, lng: float, max_distance_km: float = 2.0) -> List[Dict]:
        """Find metro stations within distance"""
        from math import radians, sin, cos, sqrt, atan2
        
        def distance(lat1, lon1, lat2, lon2):
            R = 6371
            lat1, lon1, lat2, lon2 = map(radians, [lat1, lon1, lat2, lon2])
            dlat = lat2 - lat1
            dlon = lon2 - lon1
            a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
            c = 2 * atan2(sqrt(a), sqrt(1-a))
            return R * c
        
        nearby = []
        for name, info in self.metro_stations.items():
            dist = distance(lat, lng, info['lat'], info['lng'])
            if dist <= max_distance_km:
                nearby.append({
                    'name': name,
                    'line': info.get('line', 'N/A'),
                    'distance_km': round(dist, 2),
                    'walk_time_min': round(dist * 12, 0)
                })
        
        return sorted(nearby, key=lambda x: x['distance_km'])


# Factory function
def create_location_handler(market_id: Optional[str] = None):
    """
    Create market-aware location handler
    
    Args:
        market_id: Market identifier (dubai, riyadh, etc.)
                   If None, uses default (Dubai)
    """
    from market_config import market_manager
    
    market_config = market_manager.get_market(market_id)
    return MarketAwareLocationHandler(market_config)


# Test function
def test_market_aware_handler():
    """Test market-aware location handler"""
    from market_config import market_manager
    
    print("\n" + "="*60)
    print("🧪 TESTING MARKET-AWARE LOCATION HANDLER")
    print("="*60)
    
    # Test Dubai
    print("\n📍 DUBAI MARKET")
    dubai_handler = create_location_handler('dubai')
    
    dubai_queries = [
        "2BR in DIFC",
        "villa near Dubai Mall",
        "apartment on SZR",
    ]
    
    for query in dubai_queries:
        result = dubai_handler.expand_query(query)
        print(f"\n   Query: '{query}'")
        print(f"   Expanded: '{result['expanded']}'")
        if result['detected_abbreviations']:
            print(f"   Abbrevs: {[a['abbrev'] for a in result['detected_abbreviations']]}")
    
    # Test Riyadh
    print("\n📍 RIYADH MARKET")
    riyadh_handler = create_location_handler('riyadh')
    
    riyadh_queries = [
        "apartment in KAFD",
        "villa in Olaya",
        "property near Kingdom Centre",
    ]
    
    for query in riyadh_queries:
        result = riyadh_handler.expand_query(query)
        print(f"\n   Query: '{query}'")
        print(f"   Expanded: '{result['expanded']}'")
        print(f"   Market: {result['market']['name']}, {result['market']['country']}")
        if result['detected_abbreviations']:
            print(f"   Abbrevs: {[a['abbrev'] for a in result['detected_abbreviations']]}")
    
    # Test metro detection
    print("\n📍 METRO DETECTION (Dubai Marina)")
    dubai_marina_coords = (25.0811, 55.1394)
    nearby = dubai_handler.get_nearby_metro_stations(*dubai_marina_coords, max_distance_km=2.0)
    for station in nearby:
        print(f"   • {station['name']}: {station['distance_km']}km ({station['walk_time_min']}min walk)")
    
    print("\n" + "="*60)
    print("✅ MARKET-AWARE HANDLER TESTS COMPLETE")
    print("="*60 + "\n")


if __name__ == "__main__":
    test_market_aware_handler()