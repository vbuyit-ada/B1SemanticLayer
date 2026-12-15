#!/usr/bin/env python3
"""
Phase 2 Validation Script: Dynamic Multi-Currency Execution Probe
Target: Local llama3.2:3b loop performance metrics
"""

import time
from db_config import get_db_password
from semantic_engine import NativeERPSemanticEngine

def run_validation():
    # 1. Initialize engine infrastructure
    se = NativeERPSemanticEngine()
    
    # 2. Establish connection architecture
    conn_str = (
        "DRIVER={ODBC Driver 18 for SQL Server};"
        "SERVER=127.0.0.1,1431;"
        "DATABASE=ERPSandbox;"
        "UID=sa;"
        f"PWD={get_db_password()};"
        "Encrypt=yes;"
        "TrustServerCertificate=yes;"
    )
    se.connect_db(conn_str)
    
    # 3. Test prompt targeting the foreign currency layer
    test_prompt = "What is our total open order volume in Euros?"
    
    print(f"\n[*] Submitting Business Query: '{test_prompt}'")
    
    # Cold / Cache generation timing benchmark
    start_time = time.time()
    generated_sql = se.generate_sql(test_prompt)
    generation_duration = time.time() - start_time
    
    print("\n==================================================")
    print("GENERATED MULTI-CURRENCY T-SQL:")
    print("==================================================")
    print(generated_sql)
    print(f"[*] Compilation Processing Loop: {generation_duration:.4f} seconds")
    
    # 4. Execute query to pull raw database data frames
    print("\n[*] Querying ERPSandbox instance...")
    try:
        results_df = se.run_sql(generated_sql)
        print("\n==================================================")
        print("RETURNED ENTERPRISE DATA VALUE MATRIX:")
        print("==================================================")
        print(results_df.to_string(index=False))
        print("==================================================")
    except Exception as e:
        print(f"\n[X] Database Execution Error: {str(e)}")

if __name__ == "__main__":
    run_validation()
