# test_ast_pipeline.py
import json
from tsql_compiler import TSqlAstCompiler

def run_pipeline_test():
    print("🎬 INITIALIZING PHASE 5 TOKENTREE AST PIPELINE PROBE\n" + "="*60)
    
    sample_tsql = (
        "SELECT t0.CardCode, COUNT(t1.DocEntry) "
        "FROM OCRD t0 "
        "INNER JOIN ORDR t1 ON t0.CardCode = t1.CardCode "
        "WHERE t1.DocStatus = 'O' "
        "GROUP BY t0.CardCode "
        "ORDER BY t0.CardCode DESC"
    )

    
    # 1. Compile raw string into abstract token structural trees
    ast = TSqlAstCompiler.compile_tree(sample_tsql)
    
    # 2. Render serialization parameters to confirm object layout
    print("🌳 COMPILED OBJECT STRUCTURAL SCHEMA (SERIALIZED DESERIALIZATION):")
    print(json.dumps(ast.to_dict(), indent=4))
    print("="*60)
    
    # 3. Test multi-layered lint analysis rules
    print("🛡️ RUNNING COGNITIVE COMPLIANCE METRIC INSPECTIONS:")
    anomalies = TSqlAstCompiler.audit_ast_compliance(ast)
    if not anomalies:
        print("[✓] AST Verification Gate: Passed perfectly. Structure matches enterprise specifications.")
    else:
        for alert in anomalies:
            print(alert)
            
    # 4. Challenge with an unaliased rule breach statement
    print("\n🚨 INJECTING COMPLIANCE FAILURE TEST QUERY...")
    broken_tsql = "SELECT DocEntry, CardCode FROM OCRD AS alt_name"
    broken_ast = TSqlAstCompiler.compile_tree(broken_tsql)
    
    alerts = TSqlAstCompiler.audit_ast_compliance(broken_ast)
    for alert in alerts:
        print(f"Captured expected exception metric: {alert}")

if __name__ == "__main__":
    run_pipeline_test()
