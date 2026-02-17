"""
Market Configuration System
Scalable location intelligence for multiple cities/countries
Easily extensible to new markets
"""

from typing import Dict, List, Optional
import json
import os

class MarketConfig:
    """Configuration for a specific market (city/region)"""
    
    def __init__(self, market_id: str, config: Dict):
        self.market_id = market_id
        self.name = config['name']
        self.country = config['country']
        self.default_coords = config['default_coords']
        self.currency = config['currency']
        self.abbreviations = config.get('abbreviations', {})
        self.aliases = config.get('aliases', {})
        self.landmarks = config.get('landmarks', {})
        self.metro_stations = config.get('metro_stations', {})
        self.poi_categories = config.get('poi_categories', [])
    
    def to_dict(self) -> Dict:
        return {
            'market_id': self.market_id,
            'name': self.name,
            'country': self.country,
            'default_coords': self.default_coords,
            'currency': self.currency,
            'abbreviations': self.abbreviations,
            'aliases': self.aliases,
            'landmarks': self.landmarks,
            'metro_stations': self.metro_stations,
            'poi_categories': self.poi_categories
        }


class MarketManager:
    """
    Manages multiple market configurations
    Dynamically loads and switches between markets
    """
    
    def __init__(self, config_dir: str = 'config/markets'):
        self.config_dir = config_dir
        self.markets: Dict[str, MarketConfig] = {}
        self.default_market = 'dubai'
        self._load_markets()
    
    def _load_markets(self):
        """Load all market configurations"""
        
        markets_data = {
            'dubai': {
                'name': 'Dubai',
                'country': 'UAE',
                'default_coords': {'lat': 25.2048, 'lng': 55.2708},
                'currency': 'AED',
                'abbreviations': {
                    'DIFC': 'Dubai International Financial Centre',
                    'JBR': 'Jumeirah Beach Residence',
                    'JLT': 'Jumeirah Lakes Towers',
                    'DSO': 'Dubai Silicon Oasis',
                    'SZR': 'Sheikh Zayed Road',
                    'DM': 'Dubai Marina',
                    'JVC': 'Jumeirah Village Circle',
                    'DIP': 'Dubai Investment Park',
                    'DIC': 'Dubai Internet City',
                    'DMC': 'Dubai Media City',
                },
                'aliases': {
                    'Downtown': ['Downtown Dubai', 'Burj Khalifa District'],
                    'Marina': ['Dubai Marina', 'The Marina'],
                    'Palm': ['Palm Jumeirah', 'The Palm'],
                    'Business Bay': ['Business Bay Dubai', 'BB'],
                    'Jumeirah': ['Jumeirah Dubai', 'Jumeirah Beach'],
                },
                'landmarks': {
                    'Burj Khalifa': {'lat': 25.1972, 'lng': 55.2744},
                    'Dubai Mall': {'lat': 25.1981, 'lng': 55.2797},
                    'Mall of Emirates': {'lat': 25.1184, 'lng': 55.2008},
                },
                'metro_stations': {
                    'Dubai Marina Metro': {'line': 'Red', 'lat': 25.0811, 'lng': 55.1394},
                    'Business Bay': {'line': 'Red', 'lat': 25.1874, 'lng': 55.2639},
                    'Burj Khalifa': {'line': 'Red', 'lat': 25.1973, 'lng': 55.2746},
                },
                'poi_categories': ['metro', 'mall', 'school', 'hospital', 'beach']
            },
            'abu_dhabi': {
                'name': 'Abu Dhabi',
                'country': 'UAE',
                'default_coords': {'lat': 24.4539, 'lng': 54.3773},
                'currency': 'AED',
                'abbreviations': {
                    'MBZ': 'Mohammed Bin Zayed City',
                    'ADGM': 'Abu Dhabi Global Market',
                },
                'aliases': {
                    'Corniche': ['Abu Dhabi Corniche', 'The Corniche'],
                    'Marina': ['Yas Marina', 'Marina District'],
                },
                'landmarks': {
                    'Sheikh Zayed Mosque': {'lat': 24.4129, 'lng': 54.4751},
                    'Emirates Palace': {'lat': 24.4618, 'lng': 54.3179},
                },
                'metro_stations': {},
                'poi_categories': ['mall', 'school', 'hospital', 'beach']
            },
            'riyadh': {
                'name': 'Riyadh',
                'country': 'Saudi Arabia',
                'default_coords': {'lat': 24.7136, 'lng': 46.6753},
                'currency': 'SAR',
                'abbreviations': {
                    'KAFD': 'King Abdullah Financial District',
                    'KSA': 'Kingdom of Saudi Arabia',
                },
                'aliases': {
                    'Olaya': ['Al Olaya', 'Olaya District'],
                    'Diplomatic Quarter': ['DQ', 'Diplomatic Area'],
                },
                'landmarks': {
                    'Kingdom Centre': {'lat': 24.7119, 'lng': 46.6742},
                    'Al Faisaliah Tower': {'lat': 24.6902, 'lng': 46.6852},
                },
                'metro_stations': {
                    'King Abdullah Financial District': {'line': 'Yellow', 'lat': 24.7713, 'lng': 46.6254},
                    'Olaya': {'line': 'Red', 'lat': 24.6968, 'lng': 46.6859},
                },
                'poi_categories': ['metro', 'mall', 'school', 'hospital', 'mosque']
            },
            'jeddah': {
                'name': 'Jeddah',
                'country': 'Saudi Arabia',
                'default_coords': {'lat': 21.5433, 'lng': 39.1728},
                'currency': 'SAR',
                'abbreviations': {},
                'aliases': {
                    'Corniche': ['Jeddah Corniche', 'Red Sea Corniche'],
                },
                'landmarks': {
                    'King Fahd Fountain': {'lat': 21.5169, 'lng': 39.1375},
                },
                'metro_stations': {},
                'poi_categories': ['mall', 'school', 'hospital', 'beach', 'mosque']
            }
        }
        
        for market_id, config in markets_data.items():
            self.markets[market_id] = MarketConfig(market_id, config)
        
        print(f"✅ Loaded {len(self.markets)} markets: {', '.join(self.markets.keys())}")
    
    def get_market(self, market_id: Optional[str] = None) -> MarketConfig:
        """Get market configuration by ID"""
        if market_id and market_id in self.markets:
            return self.markets[market_id]
        return self.markets[self.default_market]
    
    def detect_market_from_coords(self, lat: float, lng: float) -> str:
        """Detect market based on coordinates"""
        
        market_bounds = {
            'dubai': {'min_lat': 24.8, 'max_lat': 25.4, 'min_lng': 54.9, 'max_lng': 55.6},
            'abu_dhabi': {'min_lat': 24.0, 'max_lat': 24.8, 'min_lng': 54.0, 'max_lng': 55.0},
            'riyadh': {'min_lat': 24.4, 'max_lat': 25.0, 'min_lng': 46.3, 'max_lng': 47.0},
            'jeddah': {'min_lat': 21.0, 'max_lat': 22.0, 'min_lng': 38.8, 'max_lng': 39.5},
        }
        
        for market_id, bounds in market_bounds.items():
            if (bounds['min_lat'] <= lat <= bounds['max_lat'] and 
                bounds['min_lng'] <= lng <= bounds['max_lng']):
                return market_id
        
        return self.default_market
    
    def list_markets(self) -> List[Dict]:
        """List all available markets"""
        return [
            {
                'market_id': m.market_id,
                'name': m.name,
                'country': m.country,
                'currency': m.currency
            }
            for m in self.markets.values()
        ]


# Singleton instance
market_manager = MarketManager()


def test_market_manager():
    """Test market manager"""
    
    print("\n" + "="*60)
    print("🧪 TESTING MARKET MANAGER")
    print("="*60)
    
    print("\n📊 Available Markets:")
    markets = market_manager.list_markets()
    for market in markets:
        print(f"   • {market['name']} ({market['country']}) - {market['currency']}")
    
    print("\n📊 Dubai Market Config:")
    dubai = market_manager.get_market('dubai')
    print(f"   Name: {dubai.name}")
    print(f"   Abbreviations: {len(dubai.abbreviations)} defined")
    print(f"   Sample: DIFC = {dubai.abbreviations.get('DIFC')}")
    
    print("\n📊 Market Detection:")
    test_coords = [
        (25.2048, 55.2708, 'dubai'),
        (24.4539, 54.3773, 'abu_dhabi'),
        (24.7136, 46.6753, 'riyadh'),
    ]
    for lat, lng, expected in test_coords:
        detected = market_manager.detect_market_from_coords(lat, lng)
        result = "✅" if detected == expected else "❌"
        print(f"   {result} ({lat}, {lng}) → {detected}")
    
    print("\n" + "="*60)
    print("✅ TESTS COMPLETE")
    print("="*60 + "\n")


if __name__ == "__main__":
    test_market_manager()