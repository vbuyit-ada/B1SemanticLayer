import uuid
import chromadb
from semantic_engine import NativeERPSemanticEngine
from db_config import get_db_password

def execute_pipeline_cleanup_and_graduation():
    print("=================================================================")
    print("🚀 PIPELINE HARDENING: CACHE GRADUATION & REPAIR PROTOCOL")
    print("=================================================================")
    
    # 1. Initialize master engine and connect to local SQL Sandbox
    engine = NativeERPSemanticEngine()
    conn_string = (
        "DRIVER={ODBC Driver 18 for SQL Server};"
        "SERVER=127.0.0.1,1431;"
        "DATABASE=ERPSandbox;"
        "UID=sa;"
        f"PWD={get_db_password()};"
        "Encrypt=no;"
        "TrustServerCertificate=yes;"
    )
    
    try:
        engine.connect_db(conn_string)
        print("[🎯 DB] Live loopback connection attached for code verification.")
    except Exception as e:
        print(f"[🚨 ABORT] Database verification engine offline: {e}")
        return

    # 2. Extract all entries from volatile cache collection
    cache_coll = engine.cache_collection
    cache_data = cache_coll.get()
    
    c_ids = cache_data.get('ids', [])
    c_docs = cache_data.get('documents', [])
    c_metas = cache_data.get('metadatas', [])
    total_cache = len(c_ids)
    
    print(f"[*] Analyzing {total_cache} active cache entries for structural parity...\n")
    
    purged_count = 0
    graduated_count = 0
    
    for idx in range(total_cache):
        entry_id = c_ids[idx]
        prompt = c_docs[idx]
        sql_query = c_metas[idx].get('sql', '') if c_metas[idx] else ''
        
        if not sql_query:
            continue
            
        print(f"\n👉 [ENTRY {idx+1}/{total_cache}] ID: {entry_id} | Prompt: \"{prompt}\"")
        
        # 3. Test validity using a non-blocking verification string wrapper
        is_valid = True
        try:
            # Wrap the statement in a clean compile-only check so it doesn't execute rows
            # or trigger socket locks inside the loopback connection bridge
            validation_query = f"SET FMTONLY ON; {sql_query}; SET FMTONLY OFF;"
            engine.run_sql(validation_query)
            print("  [✅ VALID] Statement compiled legally against database schema definitions.")

        except Exception as sql_err:
            is_valid = False
            print(f"  [❌ CORRUPTED] Telemetry failure detected: {str(sql_err)[:120]}...")
        
        if not is_valid:
            # Automated Purge Trigger
            print(f"  [🗑️ PURGING] Erasing hallucinated row {entry_id} from vector space.")
            cache_coll.delete(ids=[entry_id])
            purged_count += 1
            continue
            
        # 4. Automated Promotion Trigger for Complex Enterprise Structures
        if "JOIN" in sql_query.upper() or "SUM(" in sql_query.upper() or "COUNT(" in sql_query.upper():
            print("  [⭐ AUTO-PROMOTION] Complex enterprise rule verified. Graduating automatically...")
            
            golden_id = f"q_graduated_{uuid.uuid4().hex[:8]}"
            engine.golden_collection.upsert(
                documents=[prompt],
                metadatas=[{"sql": sql_query}],
                ids=[golden_id]
            )
            print(f"  [🏆 GRADUATED] Transferred successfully to golden ring under ID: {golden_id}")
            graduated_count += 1

                
    print("\n=================================================================")
    print("🏁 HARDENING PROTOCOL COMPLETION MANIFEST")
    print(f" -> Total Cache Audited:  {total_cache}")
    print(f" -> Hallucinated Queries Purged: {purged_count}")
    print(f" -> Expert Templates Graduated:  {graduated_count}")
    print("=================================================================\n")

if __name__ == "__main__":
    execute_pipeline_cleanup_and_graduation()
