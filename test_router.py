# test_router.py
from intent_router import TSqlIntentRouter

def test_routing_paths():
    print("🎬 INITIALIZING PHASE 5 MULTI-AGENT INTENT ROUTER PROBE\n" + "="*60)
    
    test_cases = [
        "What are the custom UDF fields inside table RDR1?",
        "Show orders itemized from the line table with U_PortOfOrigin listed as China",
        "Calculate the total sum of balances grouped by currency from OCRD"
    ]
    
    for intent in test_cases:
        route = TSqlIntentRouter.route_intent(intent)
        print(f"❓ Intent : '{intent}'")
        print(f"🧭 Profile: {route['profile']} | Strategy: {route['routing_strategy']}")
        print("-" * 60)

if __name__ == "__main__":
    test_routing_paths()

