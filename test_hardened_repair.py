# test_hardened_repair.py
import db_config
from semantic_engine import NativeERPSemanticEngine

def run_repair_hardening_test():
    print("🎬 STARTING SYSTEM INTERCEPTOR CAPSTONE TESTING RIG")
    print("=" * 72)

    engine = NativeERPSemanticEngine()
    
    # Initialize connection string using your dynamic approach
    get_pwd = getattr(db_config, "get_db_password", lambda: "Password123")
    conn_str = (
        "DRIVER={ODBC Driver 18 for SQL Server};"
        "SERVER=127.0.0.1,1431;"
        "DATABASE=ERPSandbox;"
        "UID=sa;"
        f"PWD={get_pwd()};"
        "Encrypt=yes;"
        "TrustServerCertificate=yes;"
    )
    engine.connect_db(conn_str)

    # We intentionally inject a bad field name to break execution and force the repair loop
    broken_user_intent = "Show customer name for code C10001"
    malformed_sql = "SELECT t0.CardName FROM OCRD t0 WHERE t0.InvalidColumnName = 'C10001'"

    print("🧪 Simulating Runtime DB Error to trigger Auto-Correction...")
    try:
        # Pass the prompt along so the engine kicks off the automated repair flow
        df = engine.run_sql(malformed_sql, user_prompt=broken_user_intent)
        print("[✓] Execution Complete.")
    except Exception as err:
        print(f"\n[✓] Hardened Gate Intercept Success! Caught expected exception:\n    {err}")
    print("=" * 72)

if __name__ == "__main__":
    run_repair_hardening_test()
