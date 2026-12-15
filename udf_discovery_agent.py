import sys
from sqlalchemy import text
from semantic_engine import NativeERPSemanticEngine
from db_config import get_db_password

def discover_and_train_udfs():
    print("=================================================================")
    print("🚀 INITIATING DYNAMIC UDF DISCOVERY AGENT (PHASE 4)")
    print("=================================================================")

    # 1. Establish Secure Connection String Properties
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
        print(f"[🚨 ABORT] Configuration failure: {str(env_err)}")
        sys.exit(1)

    # 2. Bind Middleware Core Engine
    engine = NativeERPSemanticEngine()
    engine.connect_db(conn_str)
    print("[V] Discovery Agent successfully attached to database metadata engine.")

    # 3. Query Internal System View Catalogs for Custom Meta Objects
    # Using [ _ ] explicitly escapes the character to protect against wildcard false matches
    udf_query = """
    SELECT 
        t.name AS TableName,
        c.name AS UDFColumnName,
        ty.name AS DataType,
        c.max_length AS MaxLength
    FROM sys.columns c
    INNER JOIN sys.tables t ON c.object_id = t.object_id
    INNER JOIN sys.types ty ON c.user_type_id = ty.user_type_id
    WHERE c.name LIKE 'U[_]%' AND t.is_ms_shipped = 0;
    """
 

    print("[⚙️ DISCOVERING] Scanning SQL Server sys.columns catalog context...")
    
    discovered_fields = []
    with engine.db_engine.connect() as conn:
        result = conn.execute(text(udf_query))
        for row in result:
            discovered_fields.append({
                "table": row.TableName,
                "column": row.UDFColumnName,
                "type": row.DataType,
                "size": row.MaxLength
            })

    if not discovered_fields:
        print("[!] No active user-defined fields found in system records.")
        return

    print(f"[⚡ FOUND] Detected {len(discovered_fields)} custom user fields in the sandbox tables.")

    # 4. Inject Metadata Context Definitions Dynamically into ChromaDB Ring
    for udf in discovered_fields:
        print(f" -> Mapping tracking rule: {udf['table']}.{udf['column']} ({udf['type']})")
        
        udf_semantic_rule = (
            f"SAP Business One User-Defined Field (UDF) Rule:\n"
            f"- Table '{udf['table']}' contains a custom enterprise field named '{udf['column']}'.\n"
            f"- Data type is {udf['type']} with storage byte allocation: {udf['size']}.\n"
            f"- If a natural language query mentions shipping locations, shipping ports, origin locations, or matching terms, "
            f"you MUST use column prefix alias: {udf['table']}.{udf['column']} inside the query selection paths."
        )
        
        # Upsert rule into documentation collection dynamically
        doc_id = f"udf_meta_{udf['table']}_{udf['column']}"
        engine.train_documentation(doc_id=doc_id, doc_text=udf_semantic_rule)

    print("[💾 CACHE REGISTERED] Discovery phase complete. Vector schema maps are live.")

if __name__ == "__main__":
    discover_and_train_udfs()
