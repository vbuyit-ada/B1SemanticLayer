import sys
from semantic_engine import NativeERPSemanticEngine
from db_config import get_db_password

def run_udf_probe():
    print("=================================================================")
    print("🎯 DISPATCHING NATURAL LANGUAGE PROBE (REALISTIC UDF SEARCH)")
    print("=================================================================")

    # 1. 建立安全資料庫連接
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

    # 2. 啟動引擎
    engine = NativeERPSemanticEngine()
    engine.connect_db(conn_str)
    print("[V] Semantic engine online and connected to sandbox database.")

    # 3. 正常的商業自然語言提示詞（拒絕作弊，拒絕直接提示 SQL 欄位）
    test_prompt = "Give me all order row items that shipped out from the China port."
    print(f"\n[⚙️ INFERENCE START] Forwarding prompt to local model loop...")
    
    generated_sql = engine.generate_sql(test_prompt)
    print(f"\n[🎯 MODEL GENERATED T-SQL]:\n{generated_sql}\n")

    # 4. 路由通過資料庫攔截器
    print("[⚙️ EXECUTION] Passing query to database interceptor...")
    try:
        df = engine.run_sql(generated_sql, user_prompt=test_prompt)
        print("\n[📊 SUCCESSFUL DATASET RETURNED FROM ENGINE]:")
        print(df)
    except Exception as e:
        print(f"\n[🚨 ENGINE INTERCEPTOR FAILURE]: {str(e)}")

if __name__ == "__main__":
    run_udf_probe()
