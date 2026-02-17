"""
RAG Engine - Retrieval Augmented Generation
Answer market questions using search results as context
"""

from typing import Dict, Any, List, Optional
import statistics
from datetime import datetime
import json


class RAGEngine:
    """
    Answers questions about the real estate market using property data
    - Average prices
    - Availability counts
    - Market trends
    - Area recommendations
    """
    
    def __init__(self):
        # Question patterns
        self.question_patterns = {
            'price': ['price', 'cost', 'expensive', 'cheap', 'afford'],
            'availability': ['how many', 'available', 'find', 'exist'],
            'comparison': ['compare', 'versus', 'vs', 'difference', 'better'],
            'recommendation': ['recommend', 'suggest', 'best', 'good for'],
            'market': ['market', 'trend', 'popular', 'demand'],
        }
    
    def is_question(self, text: str) -> bool:
        """
        Detect if user input is a question (not a search query)
        """
        # If text has numbers (bedrooms, price), it's likely a search
        if any(char.isdigit() for char in text):
            # But check if it's asking about numbers ("what is the average")
            if not any(q in text.lower() for q in ['average', 'mean', 'total', 'count', 'many']):
                return False
        
        text_lower = text.lower()
        
        # Question words
        question_words = [
            'what', 'where', 'when', 'why', 'how', 'which',
            'is', 'are', 'can', 'should', 'would', 'could',
            'tell me', 'show me', 'explain', 'describe'
        ]
        
        # Check if starts with question word
        for qword in question_words:
            if text_lower.startswith(qword):
                return True
        
        # Check if ends with question mark
        if '?' in text:
            return True
        
        return False
    
    def classify_question(self, text: str) -> str:
        """
        Classify the type of question
        """
        text_lower = text.lower()
        
        for q_type, patterns in self.question_patterns.items():
            for pattern in patterns:
                if pattern in text_lower:
                    return q_type
        
        return 'general'
    
    def _get_price(self, property_dict: Dict[str, Any]) -> Optional[float]:
        """Helper to get price from property (handles both 'Price' and 'price')"""
        return property_dict.get('Price') or property_dict.get('price')
    
    def _get_bedrooms(self, property_dict: Dict[str, Any]) -> Optional[int]:
        """Helper to get bedrooms from property"""
        return property_dict.get('Bedrooms') or property_dict.get('bedrooms')
    
    def _get_bathrooms(self, property_dict: Dict[str, Any]) -> Optional[float]:
        """Helper to get bathrooms from property"""
        return property_dict.get('Bathrooms') or property_dict.get('bathrooms')
    
    def _get_size(self, property_dict: Dict[str, Any]) -> Optional[int]:
        """Helper to get size from property"""
        return property_dict.get('Property_Size_(sqft)') or property_dict.get('property_size_sqft')
    
    def _get_location(self, property_dict: Dict[str, Any]) -> Optional[str]:
        """Helper to get location from property"""
        return property_dict.get('Location') or property_dict.get('location')
    
    def answer_price_question(
        self,
        question: str,
        properties: List[Dict[str, Any]],
        location: Optional[str] = None
    ) -> str:
        """
        Answer questions about pricing
        """
        if not properties:
            return "I need to search for properties first to give you accurate pricing information. What area are you interested in?"
        
        # Handle both 'Price' and 'price' keys
        prices = [self._get_price(p) for p in properties if self._get_price(p)]
        
        if not prices:
            return "I don't have pricing information for these properties."
        
        avg_price = statistics.mean(prices)
        min_price = min(prices)
        max_price = max(prices)
        median_price = statistics.median(prices)
        
        location_text = f" in {location}" if location else ""
        
        # Check transaction type
        transaction_types = [p.get('Transaction_Type', p.get('transaction_type', '')).lower() for p in properties]
        is_rent = any('rent' in t for t in transaction_types)
        
        response = f"Based on {len(properties)} properties{location_text}:\n\n"
        response += f"💰 **Price Range:** AED {min_price:,.0f} - AED {max_price:,.0f}\n"
        response += f"📊 **Average Price:** AED {avg_price:,.0f}\n"
        response += f"📈 **Median Price:** AED {median_price:,.0f}\n"
        
        if is_rent:
            monthly_avg = avg_price / 12
            response += f"\n💵 **Monthly Average:** AED {monthly_avg:,.0f}/month"
        
        # Add context
        if avg_price > 2000000:
            response += "\n\n✨ This is a luxury price range."
        elif avg_price < 500000:
            response += "\n\n💡 This is an affordable price range."
        
        return response
    
    def answer_availability_question(
        self,
        question: str,
        properties: List[Dict[str, Any]],
        search_params: Dict[str, Any]
    ) -> str:
        """
        Answer questions about availability
        """
        total = len(properties)
        
        if total == 0:
            return "Currently, there are no properties matching your criteria. Would you like to adjust your search?"
        
        # Breakdown by transaction type
        for_sale = len([p for p in properties if (p.get('Transaction_Type') or p.get('transaction_type', '')).lower() in ['buy', 'sale']])
        for_rent = len([p for p in properties if (p.get('Transaction_Type') or p.get('transaction_type', '')).lower() == 'rent'])
        
        # Breakdown by property type
        property_types = {}
        for prop in properties:
            ptype = prop.get('Property_Type') or prop.get('property_type', 'Unknown')
            property_types[ptype] = property_types.get(ptype, 0) + 1
        
        # Build response
        response = f"📊 **Availability Summary:**\n\n"
        response += f"✅ **Total Properties:** {total}\n"
        
        if for_sale > 0:
            response += f"🏠 **For Sale:** {for_sale}\n"
        if for_rent > 0:
            response += f"🔑 **For Rent:** {for_rent}\n"
        
        response += f"\n**By Type:**\n"
        for ptype, count in sorted(property_types.items(), key=lambda x: x[1], reverse=True):
            percentage = (count / total) * 100
            response += f"• {ptype}: {count} ({percentage:.0f}%)\n"
        
        # Add bedroom breakdown if relevant
        bedrooms = search_params.get('bedrooms')
        if bedrooms:
            response += f"\n🛏️ All properties have {bedrooms} bedroom{'s' if bedrooms > 1 else ''}"
        
        return response
    
    def answer_comparison_question(
        self,
        question: str,
        properties: List[Dict[str, Any]]
    ) -> str:
        """
        Answer comparison questions between areas or property types
        """
        # Group by location
        by_location = {}
        for prop in properties:
            loc = self._get_location(prop) or 'Unknown'
            if loc not in by_location:
                by_location[loc] = []
            by_location[loc].append(prop)
        
        if len(by_location) < 2:
            return "I need properties from multiple areas to make a comparison. Could you search for properties in different locations?"
        
        response = "📊 **Area Comparison:**\n\n"
        
        for location, props in sorted(by_location.items(), key=lambda x: len(x[1]), reverse=True)[:3]:
            prices = [self._get_price(p) for p in props if self._get_price(p)]
            if not prices:
                continue
            
            avg_price = statistics.mean(prices)
            count = len(props)
            
            response += f"**{location}:**\n"
            response += f"  • Available: {count} properties\n"
            response += f"  • Avg Price: AED {avg_price:,.0f}\n"
            response += f"  • Range: AED {min(prices):,.0f} - AED {max(prices):,.0f}\n\n"
        
        # Find best value
        avg_prices = {loc: statistics.mean([self._get_price(p) for p in props if self._get_price(p)]) 
                     for loc, props in by_location.items()}
        best_value_area = min(avg_prices.items(), key=lambda x: x[1])
        
        response += f"💡 **Best Value:** {best_value_area[0]} (lowest average price)"
        
        return response
    
    def answer_recommendation_question(
        self,
        question: str,
        properties: List[Dict[str, Any]]
    ) -> str:
        """
        Provide recommendations based on context
        """
        if not properties:
            return "I'd be happy to recommend properties! What are you looking for? (bedrooms, budget, area)"
        
        question_lower = question.lower()
        
        # Family recommendation
        if 'family' in question_lower or 'families' in question_lower:
            large_units = [p for p in properties if (self._get_bedrooms(p) or 0) >= 3]
            if large_units:
                response = f"👨‍👩‍👧‍👦 **Great for Families:**\n\n"
                response += f"I found {len(large_units)} properties with 3+ bedrooms:\n\n"
                
                # Get top 3 by value (price per sqft)
                valued = []
                for prop in large_units:
                    price = self._get_price(prop)
                    size = self._get_size(prop)
                    if price and size:
                        price_per_sqft = price / size
                        valued.append((prop, price_per_sqft))
                
                valued.sort(key=lambda x: x[1])
                
                for i, (prop, ppsf) in enumerate(valued[:3], 1):
                    name = prop.get('Building_Name') or prop.get('name', 'Property')
                    bedrooms = self._get_bedrooms(prop)
                    size = self._get_size(prop)
                    price = self._get_price(prop)
                    location = self._get_location(prop)
                    
                    response += f"{i}. **{name}**\n"
                    response += f"   • {bedrooms} BR, {size} sqft\n"
                    response += f"   • AED {price:,.0f}\n"
                    response += f"   • {location or 'Dubai'}\n\n"
                
                return response
        
        # Default recommendation (top rated properties)
        top_3 = sorted(properties, key=lambda x: x.get('Building_Rating', x.get('rating', 0)), reverse=True)[:3]
        
        response = "🌟 **Top Recommendations:**\n\n"
        for i, prop in enumerate(top_3, 1):
            name = prop.get('Building_Name') or prop.get('name', 'Property')
            bedrooms = self._get_bedrooms(prop)
            price = self._get_price(prop)
            location = self._get_location(prop)
            rating = prop.get('Building_Rating') or prop.get('rating')
            
            response += f"{i}. **{name}**\n"
            response += f"   • {bedrooms} BR, AED {price or 0:,.0f}\n"
            response += f"   • {location or 'Dubai'}\n"
            if rating:
                response += f"   • Rating: {rating}/5 ⭐\n"
            response += "\n"
        
        return response
    
    def answer_market_question(
        self,
        question: str,
        properties: List[Dict[str, Any]]
    ) -> str:
        """
        Answer general market questions
        """
        if not properties:
            return "I need property data to answer market questions. What area are you interested in?"
        
        # Analyze trends
        off_plan = len([p for p in properties if (p.get('Off_Plan_Status') or p.get('off_plan_status', '')).lower() in ['yes', 'soon']])
        ready = len(properties) - off_plan
        
        # Popular developers
        developers = {}
        for prop in properties:
            dev = prop.get('Developer') or prop.get('developer', 'Unknown')
            developers[dev] = developers.get(dev, 0) + 1
        
        top_developers = sorted(developers.items(), key=lambda x: x[1], reverse=True)[:3]
        
        response = "📈 **Market Insights:**\n\n"
        response += f"**Supply:**\n"
        response += f"• Ready Properties: {ready}\n"
        response += f"• Off-Plan: {off_plan}\n\n"
        
        response += "**Top Developers:**\n"
        for dev, count in top_developers:
            response += f"• {dev}: {count} properties\n"
        
        # Price trend indicator
        prices = [self._get_price(p) for p in properties if self._get_price(p)]
        if prices:
            avg = statistics.mean(prices)
            if avg > 1500000:
                response += "\n📊 **Trend:** Premium market segment"
            elif avg < 800000:
                response += "\n📊 **Trend:** Affordable/mid-market segment"
            else:
                response += "\n📊 **Trend:** Mid-to-premium market"
        
        return response
    
    def answer_question(
        self,
        question: str,
        properties: Optional[List[Dict[str, Any]]] = None,
        search_params: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Main entry point - route to appropriate answering function
        """
        if not properties:
            properties = []
        
        if not search_params:
            search_params = {}
        
        question_type = self.classify_question(question)
        location = search_params.get('location')
        
        print(f"🤔 Question type: {question_type}")
        print(f"📊 Properties available for RAG: {len(properties)}")
        
        if question_type == 'price':
            return self.answer_price_question(question, properties, location)
        elif question_type == 'availability':
            return self.answer_availability_question(question, properties, search_params)
        elif question_type == 'comparison':
            return self.answer_comparison_question(question, properties)
        elif question_type == 'recommendation':
            return self.answer_recommendation_question(question, properties)
        elif question_type == 'market':
            return self.answer_market_question(question, properties)
        else:
            # General question - provide overview
            if properties:
                return self.answer_availability_question(question, properties, search_params)
            else:
                return "I'm here to help! You can ask me about prices, availability, area comparisons, or recommendations. What would you like to know?"


# Singleton instance
rag_engine = RAGEngine()