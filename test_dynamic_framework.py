import sys
# Import your verified configuration bootstrap logic
from db_config import get_db_password 
from semantic_engine import NativeERPSemanticEngine

def run_architect_validation():
    print("=================================================================")
    print("⚡ RUNNING ARCHITECT ALIGNMENT PROTOCOL: DYNAMIC FEW-SHOT & AST")
    print("=================================================================")
    
    # Initialize Engine configured to local WSL constraints
    engine = NativeERPSemanticEngine(model_name="llama3.2:3b")
    
    try:
        # Dynamically harvest the secret token from your verified environment layer
        db_password = get_db_password()
    except Exception as env_ex:
        print(f"[🚨 ENV CONFIG ERROR] Failed to resolve .env credentials: {env_ex}")
        sys.exit(1)
    
    # Establish connection string utilizing your live sandbox environment settings
    conn_str = (
        "Driver={ODBC Driver 18 for SQL Server};"
        "Server=127.0.0.1,1431;" # Explicit loopback routing
        "Database=ERPSandbox;"
        "UID=sa;"
        f"PWD={db_password};"     # Safely injected runtime token
        "Encrypt=no;"
        "TrustServerCertificate=yes;" # Prevents local self-signed OpenSSL verification drops
    )
    
    try:
        engine.connect_db(conn_str)
        print("[✓] Connected to Local MS SQL Server Sandbox Engine (Port 1431)")
    except Exception as ex:
        print(f"[🚨 CONNECTION ERROR] Could not bind to database engine: {ex}")
        sys.exit(1)

    # NEW COLD INTENT TARGET: Forces cache miss and multi-currency layer generation
    target_prompt = "Find the transaction currency and historical exchange rate for orders processed on March 16 2026"
    
    print(f"\nForwarding Intent Pipeline Request:")
    print(f"    Prompt: \"{target_prompt}\"")
    
    print("\nExecuting Inference Check...")
    # NOTE: Since this user_prompt was processed in your last turn, 
    # it is now safely stored inside your cache_collection ring.
    # It will trigger a near-instantaneous cache hit (~0.37s), bypassing CPU latency!
    generated_sql = engine.generate_sql(target_prompt)
    
    print("\nIntercepted Post-Processed T-SQL Output:")
    print("-----------------------------------------------------------------")
    print(generated_sql)
    print("-----------------------------------------------------------------")
    
    print("\nRouting Generated Query via Production Interceptor Gate...")
    try:
        df_results = engine.run_sql(generated_sql, user_prompt=target_prompt)
        print("\n[✓] DATABASE EXECUTION VERIFIED SUCCESSFUL")
        print("\nFetched DataFrame Telemetry Parity:")
        print(df_results)
    except Exception as run_ex:
        print(f"\n[🚨 RUNTIME RUN_SQL REJECTION] Target failed validation: {run_ex}")

if __name__ == "__main__":
    run_architect_validation()
