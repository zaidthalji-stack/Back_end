"""
Intelligent Fallbacks System
Handles "no results" scenarios with progressive relaxation and smart suggestions
"""

from typing import Dict, Any, List, Optional, Tuple
import re


class IntelligentFallbacks:
    """
    Provides smart fallback suggestions when searches return no results
    Progressive filter relaxation with user-friendly explanations
    """
    
    def __init__(self):
        # Location alternatives (nearby areas)
        self.location_alternatives = {
            "dubai marina": ["jbr", "bluewaters", "palm jumeirah", "emirates hills"],
            "downtown dubai": ["business bay", "difc", "bur dubai", "zabeel"],
            "jbr": ["dubai marina", "bluewaters", "palm jumeirah"],
            "business bay": ["downtown dubai", "difc", "bur dubai"],
            "palm jumeirah": ["dubai marina", "jbr", "emirates hills"],
            "jlt": ["dubai marina", "barsha heights", "emirates hills"],
            "barsha": ["jlt", "dubai marina", "arjan"],
            "mirdif": ["silicon oasis", "international city", "festival city"],
            "silicon oasis": ["international city", "mirdif", "dubai south"],
            "arabian ranches": ["springs", "meadows", "motor city"],
        }
        
        # Developer alternatives
        self.developer_alternatives = {
            "emaar": ["dubai properties", "nakheel", "meraas"],
            "damac": ["emaar", "select group", "sobha"],
            "nakheel": ["emaar", "dubai properties", "meraas"],
            "binghatti": ["damac", "select group", "azizi"],
            "azizi": ["damac", "binghatti", "danube"],
        }
    
    def analyze_no_results(
        self, 
        search_params: Dict[str, Any],
        user_query: str
    ) -> Dict[str, Any]:
        """
        Analyze why search returned no results and suggest alternatives
        
        Returns:
            {
                "has_suggestions": bool,
                "relaxation_strategy": str,
                "suggested_params": Dict,
                "explanation": str,
                "alternatives": List[str]
            }
        """
        
        suggestions = {
            "has_suggestions": False,
            "relaxation_strategy": None,
            "suggested_params": {},
            "explanation": "",
            "alternatives": []
        }
        
        # Priority order for relaxation
        relaxation_priorities = [
            self._try_bedroom_relaxation,
            self._try_price_relaxation,
            self._try_location_expansion,
            self._try_property_type_expansion,
            self._try_feature_relaxation,
            self._try_developer_alternatives,
        ]
        
        # Try each relaxation strategy in order
        for strategy in relaxation_priorities:
            result = strategy(search_params, user_query)
            if result["has_suggestions"]:
                return result
        
        # Fallback: broad search
        return self._suggest_broad_search(search_params, user_query)
    
    def _try_bedroom_relaxation(
        self, 
        search_params: Dict[str, Any],
        user_query: str
    ) -> Dict[str, Any]:
        """Suggest nearby bedroom counts"""
        
        bedrooms = search_params.get("bedrooms")
        if not bedrooms or bedrooms <= 0:
            return {"has_suggestions": False}
        
        alternatives = []
        suggested_params = search_params.copy()
        
        # Very specific case (10+ bedrooms)
        if bedrooms >= 10:
            suggested_params["bedrooms"] = 6  # Max realistic
            return {
                "has_suggestions": True,
                "relaxation_strategy": "bedroom_downsize",
                "suggested_params": suggested_params,
                "explanation": f"No {bedrooms}-bedroom properties found. Showing 6-bedroom luxury properties instead.",
                "alternatives": [f"{bedrooms-1} bedrooms", "6 bedrooms (luxury villas)", "5 bedrooms"]
            }
        
        # High bedroom count (5-9)
        if bedrooms >= 5:
            alternatives = [bedrooms - 1, bedrooms - 2]
            suggested_params["bedrooms"] = bedrooms - 1
            return {
                "has_suggestions": True,
                "relaxation_strategy": "bedroom_nearby",
                "suggested_params": suggested_params,
                "explanation": f"No {bedrooms}-bedroom properties found. Would you like to see {bedrooms-1} or {bedrooms-2} bedroom options?",
                "alternatives": [f"{br} bedrooms" for br in alternatives]
            }
        
        # Standard case (1-4 bedrooms)
        if bedrooms == 1:
            alternatives = [2, "studio"]
        elif bedrooms == 2:
            alternatives = [1, 3]
        elif bedrooms == 3:
            alternatives = [2, 4]
        elif bedrooms == 4:
            alternatives = [3, 5]
        
        suggested_params["bedrooms"] = alternatives[0] if isinstance(alternatives[0], int) else 2
        
        return {
            "has_suggestions": True,
            "relaxation_strategy": "bedroom_nearby",
            "suggested_params": suggested_params,
            "explanation": f"No {bedrooms}-bedroom properties found in this area. Showing {alternatives[0]}-bedroom options.",
            "alternatives": [f"{alt} bedroom{'s' if alt != 1 else ''}" if isinstance(alt, int) else alt for alt in alternatives]
        }
    
    def _try_price_relaxation(
        self, 
        search_params: Dict[str, Any],
        user_query: str
    ) -> Dict[str, Any]:
        """Suggest relaxed price ranges"""
        
        max_price = search_params.get("max_price")
        min_price = search_params.get("min_price")
        
        if not max_price and not min_price:
            return {"has_suggestions": False}
        
        suggested_params = search_params.copy()
        
        # Relax max price by 20%
        if max_price:
            relaxed_max = int(max_price * 1.2)
            suggested_params["max_price"] = relaxed_max
            
            return {
                "has_suggestions": True,
                "relaxation_strategy": "price_increase",
                "suggested_params": suggested_params,
                "explanation": f"No properties found under AED {max_price:,}. Showing options up to AED {relaxed_max:,} (+20%).",
                "alternatives": [
                    f"Up to AED {relaxed_max:,}",
                    f"Up to AED {int(max_price * 1.5):,}",
                ]
            }
        
        # Relax min price by 20%
        if min_price:
            relaxed_min = int(min_price * 0.8)
            suggested_params["min_price"] = relaxed_min
            
            return {
                "has_suggestions": True,
                "relaxation_strategy": "price_decrease",
                "suggested_params": suggested_params,
                "explanation": f"No properties found above AED {min_price:,}. Showing options from AED {relaxed_min:,}.",
                "alternatives": [
                    f"From AED {relaxed_min:,}",
                    f"From AED {int(min_price * 0.5):,}",
                ]
            }
        
        return {"has_suggestions": False}
    
    def _try_location_expansion(
        self, 
        search_params: Dict[str, Any],
        user_query: str
    ) -> Dict[str, Any]:
        """Suggest nearby locations"""
        
        location = search_params.get("location")
        if not location:
            return {"has_suggestions": False}
        
        location_lower = location.lower()
        
        # Find alternatives
        alternatives = None
        for key, alts in self.location_alternatives.items():
            if key in location_lower:
                alternatives = alts
                break
        
        if not alternatives:
            return {"has_suggestions": False}
        
        suggested_params = search_params.copy()
        suggested_params["location"] = alternatives[0].title()
        
        return {
            "has_suggestions": True,
            "relaxation_strategy": "location_nearby",
            "suggested_params": suggested_params,
            "explanation": f"No properties found in {location}. Would you like to see options in nearby {alternatives[0].title()}?",
            "alternatives": [alt.title() for alt in alternatives[:3]]
        }
    
    def _try_property_type_expansion(
        self, 
        search_params: Dict[str, Any],
        user_query: str
    ) -> Dict[str, Any]:
        """Suggest alternative property types"""
        
        property_type = search_params.get("property_type")
        if not property_type:
            return {"has_suggestions": False}
        
        type_lower = property_type.lower()
        
        alternatives = []
        if "apartment" in type_lower:
            alternatives = ["Flat", "Penthouse"]
        elif "villa" in type_lower:
            alternatives = ["Townhouse", "Twin House"]
        elif "penthouse" in type_lower:
            alternatives = ["Apartment", "Duplex"]
        elif "townhouse" in type_lower:
            alternatives = ["Villa", "Twin House"]
        
        if not alternatives:
            return {"has_suggestions": False}
        
        suggested_params = search_params.copy()
        suggested_params["property_type"] = alternatives[0]
        
        return {
            "has_suggestions": True,
            "relaxation_strategy": "property_type_expand",
            "suggested_params": suggested_params,
            "explanation": f"No {property_type} properties found. Would you like to see {alternatives[0]} options?",
            "alternatives": alternatives
        }
    
    def _try_feature_relaxation(
        self, 
        search_params: Dict[str, Any],
        user_query: str
    ) -> Dict[str, Any]:
        """Remove optional feature requirements"""
        
        relaxable_features = [
            "furnishing",
            "corner_unit",
            "balcony_access",
            "hasBalcony",
            "hasOpenKitchen",
            "kitchen_type",
        ]
        
        removed_features = []
        suggested_params = search_params.copy()
        
        for feature in relaxable_features:
            if feature in search_params and search_params[feature]:
                removed_features.append(feature)
                suggested_params[feature] = None
        
        if not removed_features:
            return {"has_suggestions": False}
        
        feature_names = {
            "furnishing": "furnished requirement",
            "corner_unit": "corner unit requirement",
            "balcony_access": "balcony requirement",
            "hasBalcony": "balcony requirement",
            "hasOpenKitchen": "open kitchen requirement",
            "kitchen_type": "specific kitchen type",
        }
        
        removed_names = [feature_names.get(f, f) for f in removed_features]
        
        return {
            "has_suggestions": True,
            "relaxation_strategy": "feature_removal",
            "suggested_params": suggested_params,
            "explanation": f"No exact matches found. Showing results without: {', '.join(removed_names)}.",
            "alternatives": ["With all features", "With some features"]
        }
    
    def _try_developer_alternatives(
        self, 
        search_params: Dict[str, Any],
        user_query: str
    ) -> Dict[str, Any]:
        """Suggest alternative developers"""
        
        developer = search_params.get("developer_name")
        if not developer:
            return {"has_suggestions": False}
        
        developer_lower = developer.lower()
        
        alternatives = None
        for key, alts in self.developer_alternatives.items():
            if key in developer_lower:
                alternatives = alts
                break
        
        if not alternatives:
            return {"has_suggestions": False}
        
        suggested_params = search_params.copy()
        suggested_params["developer_name"] = alternatives[0].title()
        
        return {
            "has_suggestions": True,
            "relaxation_strategy": "developer_alternative",
            "suggested_params": suggested_params,
            "explanation": f"No {developer} properties found. Would you like to see options from {alternatives[0].title()}?",
            "alternatives": [alt.title() for alt in alternatives[:3]]
        }
    
    def _suggest_broad_search(
        self, 
        search_params: Dict[str, Any],
        user_query: str
    ) -> Dict[str, Any]:
        """Last resort: suggest removing all filters"""
        
        # Keep only bedrooms and location if present
        suggested_params = {}
        kept_filters = []
        
        if search_params.get("bedrooms"):
            suggested_params["bedrooms"] = search_params["bedrooms"]
            kept_filters.append(f"{search_params['bedrooms']} bedroom")
        
        if search_params.get("location"):
            suggested_params["location"] = search_params["location"]
            kept_filters.append(search_params["location"])
        
        filter_text = " ".join(kept_filters) if kept_filters else "all available"
        
        return {
            "has_suggestions": True,
            "relaxation_strategy": "broad_search",
            "suggested_params": suggested_params,
            "explanation": f"No exact matches found. Would you like to see {filter_text} properties with flexible criteria?",
            "alternatives": ["See all options", "Refine your search"]
        }
    
    def format_fallback_message(
        self, 
        fallback_result: Dict[str, Any],
        user_query: str
    ) -> str:
        """
        Format a user-friendly fallback message
        """
        
        if not fallback_result["has_suggestions"]:
            return "I couldn't find any properties matching your criteria. Could you try a different search?"
        
        explanation = fallback_result["explanation"]
        alternatives = fallback_result.get("alternatives", [])
        
        message = f"🔍 {explanation}\n\n"
        
        if alternatives:
            message += "**Other options you might consider:**\n"
            for i, alt in enumerate(alternatives[:3], 1):
                message += f"{i}. {alt}\n"
        
        message += "\nWould you like me to show you these results?"
        
        return message


# Singleton instance
fallback_engine = IntelligentFallbacks()


# Test function
def test_fallbacks():
    """Test intelligent fallbacks"""
    
    print("\n" + "="*60)
    print("🧪 TESTING INTELLIGENT FALLBACKS")
    print("="*60)
    
    # Test 1: Unrealistic bedroom count
    print("\n📊 Test 1: 10 bedroom search")
    result = fallback_engine.analyze_no_results(
        {"bedrooms": 10, "location": "Dubai Marina"},
        "10 bedroom mansion"
    )
    print(f"   Strategy: {result['relaxation_strategy']}")
    print(f"   Explanation: {result['explanation']}")
    
    # Test 2: Price too low
    print("\n📊 Test 2: Unrealistic price")
    result = fallback_engine.analyze_no_results(
        {"bedrooms": 2, "max_price": 100000, "location": "Downtown"},
        "cheap apartment downtown"
    )
    print(f"   Strategy: {result['relaxation_strategy']}")
    print(f"   Explanation: {result['explanation']}")
    
    # Test 3: Location expansion
    print("\n📊 Test 3: Location expansion")
    result = fallback_engine.analyze_no_results(
        {"bedrooms": 3, "location": "Dubai Marina"},
        "3BR in Marina"
    )
    print(f"   Strategy: {result['relaxation_strategy']}")
    print(f"   Explanation: {result['explanation']}")
    print(f"   Alternatives: {result['alternatives']}")
    
    # Test 4: Feature relaxation
    print("\n📊 Test 4: Feature relaxation")
    result = fallback_engine.analyze_no_results(
        {
            "bedrooms": 2,
            "location": "JBR",
            "corner_unit": True,
            "hasBalcony": True,
            "furnishing": "Fully Furnished"
        },
        "furnished corner unit with balcony"
    )
    print(f"   Strategy: {result['relaxation_strategy']}")
    print(f"   Explanation: {result['explanation']}")
    
    print("\n" + "="*60)
    print("✅ FALLBACK TESTS COMPLETE")
    print("="*60 + "\n")


if __name__ == "__main__":
    test_fallbacks()