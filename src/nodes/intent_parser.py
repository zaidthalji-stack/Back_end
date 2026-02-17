"""
Intent Parser Module
Parses user queries using GPT-4 with context awareness
"""

from typing import Dict, Any, TypedDict, List, Optional
from openai import AsyncOpenAI
import json


class SearchState(TypedDict, total=False):
    """Type definition for search state"""
    text: str
    session_id: str
    user_location: Optional[Dict[str, float]]
    conversation_history: List[Dict[str, str]]
    timestamp: str
    intent: str
    search_params: Dict[str, Any]
    route_to_rag: bool
    requires_search: bool
    has_visual_criteria: bool
    service_health: Dict[str, Any]
    capabilities: Dict[str, Any]
    operation_mode: str
    is_followup: bool
    property_reference: Optional[Dict[str, Any]]


# ═══════════════════════════════════════════════════════════
# ORIGINAL STATELESS PARSER
# ═══════════════════════════════════════════════════════════

async def parse_intent(
    state: SearchState,
    openai_api_key: str
) -> SearchState:
    """
    Parse intent without conversation context
    Used for first-time queries or when no context exists
    
    Args:
        state: Current search state
        openai_api_key: OpenAI API key
    
    Returns:
        Updated search state with parsed intent
    """
    
    print(f"\n🤖 PARSING INTENT: '{state['text'][:50]}...'")
    
    prompt = f"""
You are an intent parser for a Dubai real estate search engine.

User query: "{state['text']}"

Parse the query and extract search parameters.

Return JSON with this structure:
{{
    "intent": "search|question",
    "search_params": {{
        "bedrooms": int or null,
        "bathrooms": int or null,
        "min_price": int or null,
        "max_price": int or null,
        "location": "string or null",
        "property_type": "Apartment|Villa|Townhouse|Penthouse|null",
        "transaction_type": "Buy|Rent|null",
        "furnishing": "Furnished|Unfurnished|Partially Furnished|null",
        "corner_unit": bool or null,
        "balcony_access": bool or null,
        "kitchen_type": "Open Kitchen|Closed Kitchen|null",
        "hasOpenKitchen": bool or null,
        "hasBalcony": bool or null
    }},
    "visual_criteria": ["open_kitchen", "balcony", "corner_unit"],
    "route_to_rag": false,
    "requires_search": true
}}

Examples:
- "2 bedroom apartment in Marina" → bedrooms: 2, location: "Dubai Marina"
- "properties under 1M" → max_price: 1000000
- "villa with open kitchen" → property_type: "Villa", hasOpenKitchen: true
- "What's the average price in JBR?" → intent: "question", route_to_rag: true
"""
    
    try:
        client = AsyncOpenAI(api_key=openai_api_key)
        
        response = await client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "You are a Dubai real estate search intent parser. Always return valid JSON."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.1,
            max_tokens=600
        )
        
        content = response.choices[0].message.content.strip()
        
        # Clean JSON markers
        if content.startswith("```json"):
            content = content.split("```json")[1].split("```")[0].strip()
        elif content.startswith("```"):
            content = content.split("```")[1].split("```")[0].strip()
        
        parsed = json.loads(content)
        
        # Update state
        state["intent"] = parsed.get("intent", "search")
        state["search_params"] = parsed.get("search_params", {})
        state["route_to_rag"] = parsed.get("route_to_rag", False)
        state["requires_search"] = parsed.get("requires_search", True)
        state["is_followup"] = False
        
        # Detect visual criteria
        visual_keywords = parsed.get("visual_criteria", [])
        search_params = state["search_params"]
        
        has_visual = (
            bool(visual_keywords) or
            search_params.get("corner_unit") or
            search_params.get("balcony_access") or
            search_params.get("kitchen_type") or
            search_params.get("hasOpenKitchen") or
            search_params.get("hasBalcony")
        )
        
        state["has_visual_criteria"] = has_visual
        
        # Normalize price values
        if state["search_params"].get("max_price"):
            price_str = str(state["search_params"]["max_price"]).lower()
            if "m" in price_str or "million" in price_str:
                numeric = float(''.join(c for c in price_str if c.isdigit() or c == '.'))
                state["search_params"]["max_price"] = int(numeric * 1_000_000)
            elif "k" in price_str:
                numeric = float(''.join(c for c in price_str if c.isdigit() or c == '.'))
                state["search_params"]["max_price"] = int(numeric * 1_000)
        
        if state["search_params"].get("min_price"):
            price_str = str(state["search_params"]["min_price"]).lower()
            if "m" in price_str or "million" in price_str:
                numeric = float(''.join(c for c in price_str if c.isdigit() or c == '.'))
                state["search_params"]["min_price"] = int(numeric * 1_000_000)
            elif "k" in price_str:
                numeric = float(''.join(c for c in price_str if c.isdigit() or c == '.'))
                state["search_params"]["min_price"] = int(numeric * 1_000)
        
        # Merge visual criteria into search params
        for criterion in visual_keywords:
            if criterion == "open_kitchen":
                state["search_params"]["kitchen_type"] = "Open Kitchen"
                state["search_params"]["hasOpenKitchen"] = True
                print(f"   ✅ Merged visual: kitchen_type = Open Kitchen")
            elif criterion == "balcony":
                state["search_params"]["balcony_access"] = True
                state["search_params"]["hasBalcony"] = True
                print(f"   ✅ Merged visual: balcony_access = True")
            elif criterion == "corner_unit":
                state["search_params"]["corner_unit"] = True
                print(f"   ✅ Merged visual: corner_unit = True")
        
        print(f"✅ Intent: {state['intent']}")
        print(f"   Requires search: {state['requires_search']}")
        print(f"   Visual search: {has_visual}")
        print(f"   Search params: {state['search_params']}")
        
        return state
        
    except Exception as e:
        print(f"❌ Intent parsing failed: {e}")
        import traceback
        traceback.print_exc()
        
        # Fallback
        state["intent"] = "search"
        state["requires_search"] = True
        state["route_to_rag"] = False
        state["is_followup"] = False
        state["search_params"] = {}
        
        return state


# ═══════════════════════════════════════════════════════════
# NEW CONTEXT-AWARE PARSER
# ═══════════════════════════════════════════════════════════

async def parse_intent_with_context(
    state: SearchState,
    openai_api_key: str,
    context: Dict[str, Any] = None
) -> SearchState:
    """
    Parse intent with conversation context for follow-up queries
    
    Handles:
    - Follow-up refinements: "cheaper options", "3 bedrooms instead"
    - Property references: "show me the first one", "floor plans for #2"
    - Progressive search: "in Marina", "under 1.5M", "with balcony"
    
    Args:
        state: Current search state
        openai_api_key: OpenAI API key
        context: Conversation context from context_manager
    
    Returns:
        Updated search state with parsed intent
    """
    
    text = state["text"]
    
    print(f"\n🤖 PARSING INTENT WITH CONTEXT: '{text[:50]}...'")
    
    # Build context summary for GPT
    context_summary = ""
    
    if context and context.get("has_history"):
        # Add conversation history
        conv_history = context.get("conversation_history", [])
        if conv_history:
            context_summary += "\n=== CONVERSATION HISTORY ===\n"
            for msg in conv_history[-5:]:  # Last 5 messages
                role = "User" if msg["role"] == "human" else "Assistant"
                context_summary += f"{role}: {msg['content']}\n"
        
        # Add last search params
        last_params = context.get("last_search_params", {})
        if last_params:
            context_summary += f"\n=== PREVIOUS SEARCH ===\n"
            context_summary += f"Parameters: {json.dumps(last_params, indent=2)}\n"
        
        # Add last results summary
        last_results = context.get("last_results", [])
        if last_results:
            context_summary += f"\n=== PREVIOUS RESULTS ===\n"
            context_summary += f"Total: {len(last_results)} properties\n"
            if last_results:
                context_summary += f"Sample properties:\n"
                for i, res in enumerate(last_results[:3]):
                    context_summary += f"  {i+1}. {res.get('name', 'N/A')} - AED {res.get('price', 0):,} - {res.get('bedrooms', 0)}BR\n"
        
        # Add price context
        price_ctx = context.get("price_context", {})
        if price_ctx:
            context_summary += f"\n=== PRICE RANGE IN RESULTS ===\n"
            context_summary += f"Min: AED {price_ctx.get('min', 0):,}\n"
            context_summary += f"Max: AED {price_ctx.get('max', 0):,}\n"
            context_summary += f"Average: AED {price_ctx.get('avg', 0):,.0f}\n"
    else:
        # No context - treat as first query
        print("   ℹ️ No conversation context - treating as first query")
        return await parse_intent(state, openai_api_key)
    
    # Enhanced prompt with context
    prompt = f"""
You are an intent parser for a Dubai real estate search engine.

{context_summary}

=== CURRENT USER QUERY ===
"{text}"

Parse this query and extract search parameters. 

CRITICAL INSTRUCTIONS FOR FOLLOW-UP QUERIES:

1. **Carry Over Previous Parameters**
   If this is a follow-up (e.g., "cheaper options", "3 bedrooms instead", "with balcony"):
   - Keep ALL parameters from PREVIOUS SEARCH unless explicitly changed
   - Only modify what the user mentions
   - Set "is_followup": true

2. **Price Refinement**
   - "cheaper" / "less expensive" → max_price = average price from results
   - "more expensive" / "luxury" → min_price = average price from results
   - "under X" / "below X" → max_price = X
   - "above X" / "over X" → min_price = X

3. **Property References**
   - "the first one" / "#1" → property_reference: {{"index": 1}}
   - "the second property" / "#2" → property_reference: {{"index": 2}}
   - "that [building name]" → property_reference: {{"name": "building name"}}
   - Set intent: "view_details" for these queries

4. **Progressive Refinement**
   User builds query across multiple turns:
   - Turn 1: "2 bedroom" → bedrooms: 2
   - Turn 2: "in Marina" → bedrooms: 2, location: "Dubai Marina"
   - Turn 3: "under 1.5M" → bedrooms: 2, location: "Dubai Marina", max_price: 1500000

RESPONSE FORMAT:
{{
    "intent": "search|question|view_details",
    "is_followup": true/false,
    "modifications": ["reduce_price", "change_bedrooms", "add_location"],
    "search_params": {{
        "bedrooms": int,
        "bathrooms": int,
        "min_price": int,
        "max_price": int,
        "location": "string",
        "property_type": "Apartment|Villa|Townhouse|Penthouse",
        "transaction_type": "Buy|Rent",
        "furnishing": "Furnished|Unfurnished|Partially Furnished",
        "corner_unit": bool,
        "balcony_access": bool,
        "kitchen_type": "Open Kitchen|Closed Kitchen",
        "hasOpenKitchen": bool,
        "hasBalcony": bool
    }},
    "property_reference": {{"index": int, "name": "string"}} or null,
    "visual_criteria": ["open_kitchen", "balcony", "corner_unit"],
    "route_to_rag": false,
    "requires_search": true
}}

EXAMPLES:

Previous: bedrooms=2, location="Dubai Marina"
Query: "cheaper options"
Response: {{"intent": "search", "is_followup": true, "modifications": ["reduce_price"], "search_params": {{"bedrooms": 2, "location": "Dubai Marina", "max_price": 1450000}}}}

Previous: bedrooms=2, location="Dubai Marina"  
Query: "what about 3 bedrooms?"
Response: {{"intent": "search", "is_followup": true, "modifications": ["change_bedrooms"], "search_params": {{"bedrooms": 3, "location": "Dubai Marina"}}}}

Previous: bedrooms=2
Query: "in Marina"
Response: {{"intent": "search", "is_followup": true, "modifications": ["add_location"], "search_params": {{"bedrooms": 2, "location": "Dubai Marina"}}}}

Query: "show me floor plans for the first one"
Response: {{"intent": "view_details", "property_reference": {{"index": 1}}, "requires_search": false}}

Query: "What's the average price in JBR?"
Response: {{"intent": "question", "route_to_rag": true, "requires_search": false}}
"""
    
    # Call GPT-4
    try:
        client = AsyncOpenAI(api_key=openai_api_key)
        
        response = await client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "You are a Dubai real estate search intent parser with context awareness. Always return valid JSON."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.1,
            max_tokens=800
        )
        
        content = response.choices[0].message.content.strip()
        
        # Clean JSON markers
        if content.startswith("```json"):
            content = content.split("```json")[1].split("```")[0].strip()
        elif content.startswith("```"):
            content = content.split("```")[1].split("```")[0].strip()
        
        parsed = json.loads(content)
        
        # If it's a followup, merge with previous params
        if parsed.get("is_followup") and context:
            last_params = context.get("last_search_params", {})
            new_params = parsed.get("search_params", {})
            
            # Merge: new params override old ones, keep old ones not mentioned
            merged_params = {**last_params, **new_params}
            parsed["search_params"] = merged_params
            
            print(f"   🔄 Follow-up detected!")
            print(f"      Previous: {last_params}")
            print(f"      New: {new_params}")
            print(f"      Merged: {merged_params}")
            print(f"      Modifications: {parsed.get('modifications', [])}")
        
        # Update state
        state["intent"] = parsed.get("intent", "search")
        state["search_params"] = parsed.get("search_params", {})
        state["route_to_rag"] = parsed.get("route_to_rag", False)
        state["requires_search"] = parsed.get("requires_search", True)
        state["is_followup"] = parsed.get("is_followup", False)
        state["property_reference"] = parsed.get("property_reference")
        
        # Normalize price values
        if state["search_params"].get("max_price"):
            price = state["search_params"]["max_price"]
            if isinstance(price, str):
                price_str = price.lower()
                if "m" in price_str or "million" in price_str:
                    numeric = float(''.join(c for c in price_str if c.isdigit() or c == '.'))
                    state["search_params"]["max_price"] = int(numeric * 1_000_000)
                elif "k" in price_str:
                    numeric = float(''.join(c for c in price_str if c.isdigit() or c == '.'))
                    state["search_params"]["max_price"] = int(numeric * 1_000)
        
        if state["search_params"].get("min_price"):
            price = state["search_params"]["min_price"]
            if isinstance(price, str):
                price_str = price.lower()
                if "m" in price_str or "million" in price_str:
                    numeric = float(''.join(c for c in price_str if c.isdigit() or c == '.'))
                    state["search_params"]["min_price"] = int(numeric * 1_000_000)
                elif "k" in price_str:
                    numeric = float(''.join(c for c in price_str if c.isdigit() or c == '.'))
                    state["search_params"]["min_price"] = int(numeric * 1_000)
        
        # Detect visual criteria
        visual_keywords = parsed.get("visual_criteria", [])
        search_params = state["search_params"]
        
        has_visual = (
            bool(visual_keywords) or
            search_params.get("corner_unit") or
            search_params.get("balcony_access") or
            search_params.get("kitchen_type") or
            search_params.get("hasOpenKitchen") or
            search_params.get("hasBalcony")
        )
        
        state["has_visual_criteria"] = has_visual
        
        # Merge visual criteria into search params
        for criterion in visual_keywords:
            if criterion == "open_kitchen":
                state["search_params"]["kitchen_type"] = "Open Kitchen"
                state["search_params"]["hasOpenKitchen"] = True
                print(f"   ✅ Merged visual: kitchen_type = Open Kitchen")
            elif criterion == "balcony":
                state["search_params"]["balcony_access"] = True
                state["search_params"]["hasBalcony"] = True
                print(f"   ✅ Merged visual: balcony_access = True")
            elif criterion == "corner_unit":
                state["search_params"]["corner_unit"] = True
                print(f"   ✅ Merged visual: corner_unit = True")
        
        print(f"✅ Intent: {state['intent']}")
        print(f"   Is followup: {state.get('is_followup', False)}")
        print(f"   Requires search: {state['requires_search']}")
        print(f"   Visual search: {has_visual}")
        print(f"   Search params: {state['search_params']}")
        if state.get('property_reference'):
            print(f"   Property reference: {state['property_reference']}")
        
        return state
        
    except Exception as e:
        print(f"❌ Intent parsing with context failed: {e}")
        import traceback
        traceback.print_exc()
        
        # Fallback to stateless parser
        print("   ⚠️ Falling back to stateless parser")
        return await parse_intent(state, openai_api_key)