import re
import pyodbc
from semantic_engine import NativeERPSemanticEngine
from db_config import get_db_password

def run_metadata_schema_sync():
    print("=================================================================")
    print("🔍 AUTOMATED SYNC: PURGING IRRELEVANT DOCUMENTATION METADATA")
    print("=================================================================")
    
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
        conn = pyodbc.connect(conn_string)
        cursor = conn.cursor()
        cursor.execute("SELECT TABLE_NAME FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_TYPE = 'BASE TABLE'")
        live_tables = {row[0].upper() for row in cursor.fetchall()}
        cursor.execute("SELECT COLUMN_NAME FROM INFORMATION_SCHEMA.COLUMNS")
        live_columns = {row[0].upper() for row in cursor.fetchall()}
        cursor.close()
        conn.close()
        print(f"[🎯 CATALOG] Synced {len(live_tables)} active tables and {len(live_columns)} metadata columns.")
    except Exception as catalog_err:
        print(f"[🚨 ABORT] Failed to read database: {catalog_err}")
        return

    doc_coll = engine.doc_collection
    doc_data = doc_coll.get()
    
    d_ids = doc_data.get('ids', [])
    d_docs = doc_data.get('documents', [])
    total_docs = len(d_ids)
    
    purged_count = 0
    print(f"[*] Auditing {total_docs} documentation layer blocks against active definitions...\n")
    
    for idx in range(total_docs):
        doc_id = d_ids[idx]
        text_content = d_docs[idx]
        
        # 🛡️ 核心防禦：只抓取標準的 SAP B1 表縮寫 (4-5碼大寫) 與 U_ 開頭的欄位，完全排除普通英文字
        table_references = set(re.findall(r'\b(OCRD|ORDR|RDR1|ORTT|U_[A-Z0-9_]+)\b', text_content))
        
        is_relevant = True
        missing_entity = ""
        
        for entity in table_references:
            if entity not in live_tables and entity not in live_columns:
                if not entity.startswith('U_'):
                    is_relevant = False
                    missing_entity = entity
                    break
        
        if not is_relevant:
            print(f"❌ [IRRELEVANT FOUND] Record {doc_id} references obsolete entity '{missing_entity}'")
            doc_coll.delete(ids=[doc_id])
            print(f" -> [DELETED] Erased row {doc_id} permanently.\n")
            purged_count += 1
            
    print("=================================================================")
    print("🏁 METADATA SYNC COMPLETE")
    print(f" -> Stored Documentation Mappings Evaluated: {total_docs}")
    print(f" -> Irrelevant / Obsolete Items Purged:    {purged_count}")
    print("=================================================================\n")

if __name__ == "__main__":
    run_metadata_schema_sync()
