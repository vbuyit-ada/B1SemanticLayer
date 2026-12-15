# test_guard_integration.py
from semantic_engine import TSqlAstEngineGuard

def test_pipeline_integration():
    print("🎬 TESTING INTEGRATED PHASE 5 AST ENGINE GUARD\n" + "="*60)
    
    # 1. Test Case: Clean, fully compliant analytical query
    compliant_query = (
        "SELECT t0.CardCode, COUNT(t1.DocEntry) "
        "FROM OCRD t0 "
        "INNER JOIN ORDR t1 ON t0.CardCode = t1.CardCode "
        "WHERE t1.DocStatus = 'O' "
        "GROUP BY t0.CardCode "
        "ORDER BY t0.CardCode DESC"
    )
    
    print("🧪 Test 1: Evaluating Compliant Query...")
    try:
        TSqlAstEngineGuard.verify_compliance(compliant_query)
        print("[✓] Passed! Compliant query cleared the guard successfully.")
    except Exception as e:
        print(f"[❌] Failed! Compliant query mistakenly blocked: {e}")
        
    print("-" * 60)

    # 2. Test Case: Non-compliant query violating the single-table alias rule
    broken_query = "SELECT t0.CardCode, t0.CardName FROM OCRD AS alt_name"
    
    print("🧪 Test 2: Evaluating Non-Compliant Single-Table Shortcut Query...")
    try:
        TSqlAstEngineGuard.verify_compliance(broken_query)
        print("[❌] Failed! Broken query bypassed the guard undetected.")
    except ValueError as e:
        print(f"[✓] Passed! Guard successfully intercepted the exception:\n    {e}")

if __name__ == "__main__":
    test_pipeline_integration()
