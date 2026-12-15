# test_unified_integration.py
import time
import db_config
from semantic_engine import NativeERPSemanticEngine

def get_db_password():
    """Helper function to pull the environment password from db_config."""
    return getattr(db_config, "get_db_password", lambda: "Password123")()

def run_unified_verification():
    print("🎬 STARTING SYSTEM-WIDE UNIFIED INTEGRATION PROBE")
    print("=" * 72)

    # Initialize and connect the engine using your exact connection block
    engine = NativeERPSemanticEngine()
    
    conn_str = (
        "DRIVER={ODBC Driver 18 for SQL Server};"
        "SERVER=127.0.0.1,1431;"
        "DATABASE=ERPSandbox;"
        "UID=sa;"
        f"PWD={get_db_password()};"
        "Encrypt=yes;"
        "TrustServerCertificate=yes;"
    )
    
    engine.connect_db(conn_str)


    # Define test parameters representing different processing lanes
    metadata_prompt = "What columns or custom fields exist in table RDR1?"
    transaction_prompt = "Show orders itemized from the line table with U_PortOfOrigin listed as Thailand"

    # --- TRIAL 1: Metadata Route Testing ---
    print("\n🔍 TRIAL 1: Executing Metadata Request (Expect Low Token Cap)...")
    try:
        sql = engine.generate_sql(metadata_prompt)
        print(f"[✓] Completed. Output Statement Footprint: {sql}")
    except Exception as err:
        print(f"[🚨 Exception Captured]: {err}")
    print("-" * 72)

    # --- TRIAL 2: Cold Transactional Execution Loop ---
    print("\n🐢 TRIAL 2: Cold Transactional Intent Generation (Forces CPU Inference)...")
    start_cold = time.perf_counter()
    sql_cold = engine.generate_sql(transaction_prompt)
    latency_cold = time.perf_counter() - start_cold
    print(f"[✓] Cold Loop Finished in {latency_cold:.4f} seconds.")
    print(f"[T-SQL]: {sql_cold}")
    print("-" * 72)

    # --- TRIAL 3: Warm Cache Acceleration Ring Trial ---
    print("\n⚡ TRIAL 3: Warm Caching Ring Verification (Expect Instant Response)...")
    start_warm = time.perf_counter()
    sql_warm = engine.generate_sql(transaction_prompt)
    latency_warm = time.perf_counter() - start_warm
    print(f"[✓] Cache Loop Finished in {latency_warm:.4f} seconds.")
    
    # Calculate performance improvements
    if latency_warm > 0:
        multiplier = latency_cold / latency_warm
        print(f"📈 VELOCITY GAIN: Caching Ring is {multiplier:.2f}x faster than cold CPU loops.")
    print("=" * 72)

if __name__ == "__main__":
    run_unified_verification()
