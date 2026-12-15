# intent_router.py
import re
from typing import Dict, Any

class TSqlIntentRouter:
    """
    ZERO-DEPENDENCY INTENT ROUTER MIDDLEWARE
    Classifies raw user prompts into operational profiles to protect 
    local CPU loops from processing unnecessary prompt bulk.
    """
    
    @staticmethod
    def route_intent(user_prompt: str) -> Dict[str, Any]:
        prompt_upper = user_prompt.upper()
        
        # 1. Metadata Target Definitions
        metadata_keywords = ["WHAT COLUMNS", "SCHEMA", "TABLE STRUCTURE", "DEFINITION", "UDF", "FIELDS"]
        if any(keyword in prompt_upper for keyword in metadata_keywords):
            return {
                "profile": "METADATA",
                "max_predict_tokens": 60,
                "temperature": 0.0,
                "routing_strategy": "Direct vector documentation injection"
            }
            
        # 2. Analytical Target Definitions (High Variance Loops)
        analytical_keywords = ["TOTAL", "COUNT", "SUM", "AVERAGE", "AVG", "GROUP BY", "TREND", "COMPARE", "ANALYZE"]
        if any(keyword in prompt_upper for keyword in analytical_keywords):
            return {
                "profile": "ANALYTICAL",
                "max_predict_tokens": 150,
                "temperature": 0.0,
                "routing_strategy": "Multi-table join extraction + Aggregation rules"
            }
            
        # 3. Default Transactional Target Profile (Low Variance Loops)
        return {
            "profile": "TRANSACTIONAL",
            "max_predict_tokens": 90,
            "temperature": 0.0,
            "routing_strategy": "Single-table shortcut optimization"
        }
