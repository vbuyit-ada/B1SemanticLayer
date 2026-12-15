import time
from db_config import get_db_password
from semantic_engine import NativeERPSemanticEngine

# Initialize the engine
engine = NativeERPSemanticEngine(model_name="llama3.2:3b", ollama_host="http://localhost:11434")

# Map your exact ERPSandbox connection string
conn_str = (
    "DRIVER={ODBC Driver 18 for SQL Server};SERVER=127.0.0.1,1431;"
    f"UID=sa;PWD={get_db_password()};Database=ERPSandbox;Encrypt=no;"
)
engine.connect_db(conn_str)

# Pre-seed the system DDL context so the repair agent can check valid field names
engine.train_ddl("ocrd", "TABLE ocrd (CardCode VARCHAR(15), CardName VARCHAR(100), Balance DECIMAL(19,6), Currency VARCHAR(3))")
engine.train_ddl("ordr", "TABLE ordr (DocEntry INT, DocNum INT, DocDate DATE, CardCode VARCHAR(15), DocStatus VARCHAR(1), DocTotal DECIMAL(19,6), DocCur VARCHAR(3), DocRate DECIMAL(19,6), DocTotalFC DECIMAL(19,6))")

# The original business requirement
user_prompt = "Calculate total sales volume for customer Beta Retail Distribution"

# INTENTIONAL SYNTAX ERROR: 'tX' is an invalid alias that doesn't exist in the FROM clause
broken_query = (
    "SELECT tX.CardCode, t0.CardName, SUM(t1.DocTotal) as TotalSales "
    "FROM ocrd t0 "
    "INNER JOIN ordr t1 ON t0.CardCode = t1.CardCode "
    "WHERE t0.CardName LIKE '%Beta%' "
    "GROUP BY tX.CardCode, t0.CardName;"
)

print("🔥 STEP 2: Injecting broken query into self-healing gate...")
start_time = time.time()

# Execute via the wrapper with the user prompt context
df_repaired = engine.run_sql(broken_query, user_prompt=user_prompt)

total_duration = time.time() - start_time
print(f"\n[⚡] Total repair and validation cycle took: {total_duration:.2f} seconds")
print("\n[🎯] Data recovered successfully from repaired query:")
print(df_repaired)
