import sys
from semantic_engine import NativeERPSemanticEngine
from db_config import get_db_password

def execute_probe():
    print("=================================================================")
    print("🎯 DISPATCHING NATURAL LANGUAGE INFERENCE PROBE (ORTT MATCH)")
    print("=================================================================")

    # 1. Dynamically build connection details 
    try:
        db_password = get_db_password()
        conn_str = (
            f"DRIVER={{ODBC Driver 18 for SQL Server}};"
            f"SERVER=127.0.0.1,1431;"
            f"DATABASE=ERPSandbox;"
            f"UID=sa;"
            f"PWD={db_password};"
            f"Encrypt=yes;"
            f"TrustServerCertificate=yes;"
        )
    except Exception as env_err:
        print(f"[🚨 ABORT] Configuration error: {str(env_err)}")
        sys.exit(1)

    # 2. Connect the Engine
    engine = NativeERPSemanticEngine()
    engine.connect_db(conn_str)
    print("[V] Semantic engine connected to ERPSandbox database.")
    
    # 3. Request multi-currency conversion logic from Llama 3.2:3b
    test_prompt = "Query the exchange rate for EUR currency on date 2026-03-16 from the official ORTT lookup matrix."

    print(f"\n[⚙️ INFERENCE START] Prompting local model loop...")
    
    generated_sql = engine.generate_sql(test_prompt)
    print(f"\n[🎯 MODEL GENERATED T-SQL]:\n{generated_sql}\n")
    
    # 4. Route through the engine interceptor gate for execution
    print("[⚙️ EXECUTION] Passing query to database interceptor...")
    try:
        df = engine.run_sql(generated_sql, user_prompt=test_prompt)
        print("\n[📊 SUCCESSFUL DATASET RETURNED FROM ENGINE]:")
        print(df)
    except Exception as e:
        print(f"\n[🚨 ENGINE INTERCEPTOR FAILURE]: {str(e)}")

if __name__ == "__main__":
    execute_probe()
