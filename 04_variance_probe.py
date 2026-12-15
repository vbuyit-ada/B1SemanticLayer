#!/usr/bin/env python3
"""
Phase 2 Execution Check: Exchange Rate Variance Evaluation Probe
"""

import time
from db_config import get_db_password
from semantic_engine import NativeERPSemanticEngine

def run_variance_test():
    se = NativeERPSemanticEngine()
    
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
    
    # Intent matches our trained Pattern D golden query shape
    test_prompt = "Calculate the conversion variance exposure for all Euro orders against a target evaluation rate of 1.15."
    
    print(f"\n[*] Submitting Business Query: '{test_prompt}'")
    
    start_time = time.time()
    generated_sql = se.generate_sql(test_prompt)
    generation_duration = time.time() - start_time
    
    print("\n==================================================")
    print("GENERATED FX VARIANCE T-SQL:")
    print("==================================================")
    print(generated_sql)
    print(f"[*] Compilation Processing Loop: {generation_duration:.4f} seconds")
    
    print("\n[*] Querying ERPSandbox instance...")
    try:
        results_df = se.run_sql(generated_sql)
        print("\n==================================================")
        print("RETURNED FINANCIAL VARIANCE ENGINE MATRIX:")
        print("==================================================")
        print(results_df.to_string(index=False))
        print("==================================================")
    except Exception as e:
        print(f"\n[X] Database Execution Error: {str(e)}")

if __name__ == "__main__":
    run_variance_test()
