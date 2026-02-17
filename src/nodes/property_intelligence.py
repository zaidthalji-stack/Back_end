"""
Property Intelligence Scoring Engine
Calculates walkability, transit, investment, and lifestyle scores for properties

Scores range from 0-100:
- 90-100: Excellent
- 75-89: Very Good
- 60-74: Good
- 40-59: Average
- 0-39: Below Average
"""

from typing import Dict, List, Optional, Any
from math import radians, sin, cos, sqrt, atan2
import statistics

class PropertyIntelligence:
    """
    Calculate intelligence scores for properties
    """
    
    def __init__(self, market_config=None):
        """Initialize with market configuration"""
        self.market = market_config
        
        # Scoring weights
        self.weights = {
            'walkability': {
                'metro': 0.3,
                'schools': 0.25,
                'malls': 0.2,
                'restaurants': 0.15,
                'parks': 0.1
            },
            'transit': {
                'metro_distance': 0.5,
                'bus_stops': 0.3,
                'travel_time_downtown': 0.2
            },
            'investment': {
                'rental_yield': 0.3,
                'developer_reputation': 0.25,
                'area_growth': 0.25,
                'price_trend': 0.2
            },
            'lifestyle': {
                'family': {
                    'schools': 0.4,
                    'parks': 0.3,
                    'safety': 0.2,
                    'quiet': 0.1
                },
                'professional': {
                    'restaurants': 0.3,
                    'coffee': 0.2,
                    'coworking': 0.2,
                    'fitness': 0.15,
                    'nightlife': 0.15
                },
                'luxury': {
                    'high_end_dining': 0.3,
                    'premium_malls': 0.3,
                    'beach_access': 0.2,
                    'prestige': 0.2
                }
            }
        }
    
    def calculate_distance(self, lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """Calculate distance in km between two coordinates"""
        R = 6371  # Earth radius in km
        lat1, lon1, lat2, lon2 = map(radians, [lat1, lon1, lat2, lon2])
        dlat = lat2 - lat1
        dlon = lon2 - lon1
        a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
        c = 2 * atan2(sqrt(a), sqrt(1-a))
        return R * c
    
    def calculate_walkability_score(self, property_data: Dict) -> Dict[str, Any]:
        """
        Calculate walkability score based on proximity to amenities
        
        Returns:
            {
                "score": 0-100,
                "breakdown": {...},
                "nearby_amenities": [...]
            }
        """
        
        lat = property_data.get('latitude') or property_data.get('Latitude')
        lng = property_data.get('longitude') or property_data.get('Longitude')
        
        if not lat or not lng:
            return {"score": 0, "breakdown": {}, "reason": "No coordinates"}
        
        # Use property metadata if available
        metro_nearby = property_data.get('metro_stations_1km', 0)
        schools_nearby = property_data.get('schools_2km', 0)
        malls_nearby = property_data.get('malls_2km', 0)
        
        # Calculate component scores
        metro_score = min(100, metro_nearby * 40)  # 2+ metro stations = max score
        school_score = min(100, schools_nearby * 25)  # 4+ schools = max score
        mall_score = min(100, malls_nearby * 50)  # 2+ malls = max score
        
        # Estimate restaurant/cafe density based on location
        # (In production, this would query a POI database)
        community = property_data.get('Community', '')
        
        # High-density areas
        high_density_areas = ['Dubai Marina', 'Downtown Dubai', 'JBR', 'Business Bay', 'DIFC']
        restaurant_score = 80 if any(area in community for area in high_density_areas) else 50
        
        # Parks (estimated)
        park_score = 60  # Default moderate
        
        # Weighted average
        weights = self.weights['walkability']
        total_score = (
            metro_score * weights['metro'] +
            school_score * weights['schools'] +
            mall_score * weights['malls'] +
            restaurant_score * weights['restaurants'] +
            park_score * weights['parks']
        )
        
        return {
            "score": round(total_score),
            "grade": self._get_grade(total_score),
            "breakdown": {
                "metro_proximity": round(metro_score),
                "schools_nearby": round(school_score),
                "shopping_access": round(mall_score),
                "dining_options": round(restaurant_score),
                "green_spaces": round(park_score)
            },
            "nearby_count": {
                "metro_stations": metro_nearby,
                "schools": schools_nearby,
                "malls": malls_nearby
            }
        }
    
    def calculate_transit_score(self, property_data: Dict) -> Dict[str, Any]:
        """
        Calculate transit accessibility score
        """
        
        metro_nearby = property_data.get('metro_stations_1km', 0)
        community = property_data.get('Community', '')
        
        # Metro proximity score (most important)
        if metro_nearby >= 2:
            metro_score = 100
        elif metro_nearby == 1:
            metro_score = 85
        else:
            metro_score = 40  # No metro nearby
        
        # Bus accessibility (estimated based on area)
        high_transit_areas = ['Dubai Marina', 'Downtown Dubai', 'Business Bay', 'Deira', 'Bur Dubai']
        bus_score = 90 if any(area in community for area in high_transit_areas) else 60
        
        # Travel time to downtown (estimated)
        downtown_areas = ['Downtown Dubai', 'DIFC', 'Business Bay']
        if any(area in community for area in downtown_areas):
            travel_time_score = 100
        elif 'Marina' in community or 'JBR' in community:
            travel_time_score = 70
        else:
            travel_time_score = 60
        
        # Weighted average
        weights = self.weights['transit']
        total_score = (
            metro_score * weights['metro_distance'] +
            bus_score * weights['bus_stops'] +
            travel_time_score * weights['travel_time_downtown']
        )
        
        return {
            "score": round(total_score),
            "grade": self._get_grade(total_score),
            "breakdown": {
                "metro_access": round(metro_score),
                "bus_connectivity": round(bus_score),
                "commute_time": round(travel_time_score)
            },
            "details": {
                "metro_stations_1km": metro_nearby,
                "estimated_downtown_minutes": 15 if total_score > 80 else 25
            }
        }
    
    def calculate_investment_score(self, property_data: Dict) -> Dict[str, Any]:
        """
        Calculate investment potential score
        """
        
        price = property_data.get('Price') or property_data.get('price', 0)
        bedrooms = property_data.get('Bedrooms') or property_data.get('bedrooms', 0)
        developer_rep = property_data.get('developer_reputation', 0)
        community = property_data.get('Community', '')
        transaction_type = property_data.get('Transaction_Type', 'Buy')
        
        # Rental yield estimate (Dubai average: 5-7%)
        if transaction_type == 'Buy' and price > 0:
            # Estimate annual rent (rough approximation)
            if bedrooms == 0:  # Studio
                estimated_rent = price * 0.065
            elif bedrooms == 1:
                estimated_rent = price * 0.06
            elif bedrooms == 2:
                estimated_rent = price * 0.055
            else:
                estimated_rent = price * 0.05
            
            rental_yield = (estimated_rent / price) * 100
            yield_score = min(100, rental_yield * 15)  # 6.5% = ~100 score
        else:
            rental_yield = 0
            yield_score = 50  # N/A for rent
        
        # Developer reputation (0-10 scale to 0-100)
        dev_score = developer_rep * 10
        
        # Area growth potential
        high_growth_areas = ['Dubai Marina', 'Downtown Dubai', 'Business Bay', 'Dubai Hills', 'MBR City']
        growth_score = 85 if any(area in community for area in high_growth_areas) else 65
        
        # Price trend (estimated)
        price_trend_score = 70  # Moderate default
        
        # Weighted average
        weights = self.weights['investment']
        total_score = (
            yield_score * weights['rental_yield'] +
            dev_score * weights['developer_reputation'] +
            growth_score * weights['area_growth'] +
            price_trend_score * weights['price_trend']
        )
        
        return {
            "score": round(total_score),
            "grade": self._get_grade(total_score),
            "breakdown": {
                "rental_yield_potential": round(yield_score),
                "developer_quality": round(dev_score),
                "area_growth": round(growth_score),
                "price_stability": round(price_trend_score)
            },
            "metrics": {
                "estimated_rental_yield": round(rental_yield, 2) if rental_yield > 0 else None,
                "developer_reputation": developer_rep,
                "growth_potential": "high" if growth_score > 80 else "moderate"
            }
        }
    
    def calculate_lifestyle_scores(self, property_data: Dict) -> Dict[str, Any]:
        """
        Calculate lifestyle fit scores for different personas
        """
        
        community = property_data.get('Community', '')
        schools_nearby = property_data.get('schools_2km', 0)
        bedrooms = property_data.get('Bedrooms') or property_data.get('bedrooms', 0)
        
        # Family-friendly score
        family_schools = min(100, schools_nearby * 30)
        family_parks = 70  # Estimated
        family_safety = 80  # Most Dubai areas are safe
        family_quiet = 65 if bedrooms >= 2 else 50
        
        family_score = (
            family_schools * 0.4 +
            family_parks * 0.3 +
            family_safety * 0.2 +
            family_quiet * 0.1
        )
        
        # Young professional score
        professional_areas = ['Dubai Marina', 'JBR', 'Business Bay', 'DIFC', 'Downtown Dubai']
        is_professional_area = any(area in community for area in professional_areas)
        
        prof_score = 85 if is_professional_area else 60
        
        # Luxury score
        luxury_areas = ['Palm Jumeirah', 'Emirates Hills', 'Dubai Hills', 'Downtown Dubai']
        is_luxury_area = any(area in community for area in luxury_areas)
        
        luxury_score = 90 if is_luxury_area else 65
        
        return {
            "family_friendly": {
                "score": round(family_score),
                "grade": self._get_grade(family_score),
                "highlights": ["Good schools nearby"] if schools_nearby > 2 else []
            },
            "young_professional": {
                "score": round(prof_score),
                "grade": self._get_grade(prof_score),
                "highlights": ["Vibrant nightlife", "Dining options"] if is_professional_area else []
            },
            "luxury_lifestyle": {
                "score": round(luxury_score),
                "grade": self._get_grade(luxury_score),
                "highlights": ["Premium location", "High-end amenities"] if is_luxury_area else []
            }
        }
    
    def calculate_all_scores(self, property_data: Dict) -> Dict[str, Any]:
        """
        Calculate all intelligence scores for a property
        """
        
        return {
            "walkability": self.calculate_walkability_score(property_data),
            "transit": self.calculate_transit_score(property_data),
            "investment": self.calculate_investment_score(property_data),
            "lifestyle": self.calculate_lifestyle_scores(property_data),
            "overall_score": self._calculate_overall_score(property_data)
        }
    
    def _calculate_overall_score(self, property_data: Dict) -> Dict[str, Any]:
        """Calculate weighted overall property score"""
        
        walk = self.calculate_walkability_score(property_data)['score']
        transit = self.calculate_transit_score(property_data)['score']
        investment = self.calculate_investment_score(property_data)['score']
        
        # Weighted average
        overall = (walk * 0.3 + transit * 0.3 + investment * 0.4)
        
        return {
            "score": round(overall),
            "grade": self._get_grade(overall),
            "category": self._get_category(overall)
        }
    
    def _get_grade(self, score: float) -> str:
        """Convert score to letter grade"""
        if score >= 90:
            return "A+"
        elif score >= 85:
            return "A"
        elif score >= 80:
            return "A-"
        elif score >= 75:
            return "B+"
        elif score >= 70:
            return "B"
        elif score >= 65:
            return "B-"
        elif score >= 60:
            return "C+"
        elif score >= 55:
            return "C"
        elif score >= 50:
            return "C-"
        else:
            return "D"
    
    def _get_category(self, score: float) -> str:
        """Get category description"""
        if score >= 90:
            return "Excellent"
        elif score >= 75:
            return "Very Good"
        elif score >= 60:
            return "Good"
        elif score >= 40:
            return "Average"
        else:
            return "Below Average"


# Factory function
def create_intelligence_engine(market_config=None):
    """Create property intelligence engine"""
    return PropertyIntelligence(market_config)


# Test function
def test_intelligence_engine():
    """Test the intelligence scoring"""
    
    print("\n" + "="*60)
    print("🧪 TESTING PROPERTY INTELLIGENCE ENGINE")
    print("="*60)
    
    # Sample property
    sample_property = {
        'Property_ID': 'test-123',
        'Community': 'Dubai Marina',
        'latitude': 25.0811,
        'longitude': 55.1394,
        'Price': 1500000,
        'Bedrooms': 2,
        'metro_stations_1km': 2,
        'schools_2km': 3,
        'malls_2km': 2,
        'developer_reputation': 8.5,
        'Transaction_Type': 'Buy'
    }
    
    engine = create_intelligence_engine()
    scores = engine.calculate_all_scores(sample_property)
    
    print(f"\n📊 Property: {sample_property['Community']}")
    print(f"   Price: AED {sample_property['Price']:,}")
    print(f"   Bedrooms: {sample_property['Bedrooms']}")
    
    print(f"\n🚶 Walkability: {scores['walkability']['score']}/100 ({scores['walkability']['grade']})")
    for key, value in scores['walkability']['breakdown'].items():
        print(f"   • {key}: {value}/100")
    
    print(f"\n🚇 Transit: {scores['transit']['score']}/100 ({scores['transit']['grade']})")
    for key, value in scores['transit']['breakdown'].items():
        print(f"   • {key}: {value}/100")
    
    print(f"\n💰 Investment: {scores['investment']['score']}/100 ({scores['investment']['grade']})")
    for key, value in scores['investment']['breakdown'].items():
        print(f"   • {key}: {value}/100")
    if scores['investment']['metrics']['estimated_rental_yield']:
        print(f"   Estimated Rental Yield: {scores['investment']['metrics']['estimated_rental_yield']}%")
    
    print(f"\n🎯 Lifestyle Scores:")
    for lifestyle, data in scores['lifestyle'].items():
        print(f"   • {lifestyle}: {data['score']}/100 ({data['grade']})")
    
    print(f"\n⭐ Overall Score: {scores['overall_score']['score']}/100 ({scores['overall_score']['grade']})")
    print(f"   Category: {scores['overall_score']['category']}")
    
    print("\n" + "="*60)
    print("✅ INTELLIGENCE ENGINE TESTS COMPLETE")
    print("="*60 + "\n")


if __name__ == "__main__":
    test_intelligence_engine()