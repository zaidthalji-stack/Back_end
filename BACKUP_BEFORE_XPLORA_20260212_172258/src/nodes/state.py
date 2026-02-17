"""
LangGraph State Definition
Complete state that flows through all nodes
"""

from typing import TypedDict, Optional, List, Dict, Any, Literal


class SearchState(TypedDict, total=False):
    """
    Complete search state - all context preserved through the workflow
    """
    
    # ═══════════════════════════════════════════════════════════
    # INPUT & SESSION
    # ═══════════════════════════════════════════════════════════
    session_id: str
    timestamp: str
    
    # User input
    original_text: str  # Before translation
    text: str  # After translation
    
    # User context
    user_location: Optional[Dict[str, float]]  # {latitude, longitude, accuracy}
    conversation_history: List[Dict[str, str]]
    
    # Translation
    detected_language: str
    needs_translation: bool
    
    # ═══════════════════════════════════════════════════════════
    # INTENT & ROUTING
    # ═══════════════════════════════════════════════════════════
    intent: Literal["search", "question", "conversation"]
    requires_search: bool
    route_to_rag: bool
    
    # ═══════════════════════════════════════════════════════════
    # SEARCH PARAMETERS
    # ═══════════════════════════════════════════════════════════
    search_params: Dict[str, Any]
    visual_criteria: Dict[str, Any]
    has_visual_criteria: bool
    
    # ═══════════════════════════════════════════════════════════
    # EMBEDDINGS
    # ═══════════════════════════════════════════════════════════
    property_query_text: Optional[str]
    floor_plan_query_text: Optional[str]
    property_embedding: Optional[List[float]]
    floor_plan_embedding: Optional[List[float]]
    
    # ═══════════════════════════════════════════════════════════
    # SEARCH RESULTS
    # ═══════════════════════════════════════════════════════════
    properties: List[Dict[str, Any]]
    floor_plan_images: List[Dict[str, Any]]
    result_count: int
    has_results: bool
    
    # ═══════════════════════════════════════════════════════════
    # SERVICE HEALTH
    # ═══════════════════════════════════════════════════════════
    service_health: Dict[str, Dict[str, Any]]
    capabilities: Dict[str, bool]
    operation_mode: Literal["full", "degraded", "minimal"]
    
    # ═══════════════════════════════════════════════════════════
    # RESPONSE
    # ═══════════════════════════════════════════════════════════
    message: str
    metadata: Dict[str, Any]