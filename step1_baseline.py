import time
from db_config import get_db_password
from semantic_engine import NativeERPSemanticEngine

# Initialize the engine
engine = NativeERPSemanticEngine(model_name="llama3.2:3b", ollama_host="http://localhost:11434")

# Map your exact ERPSandbox credentials
conn_str = (
	"DRIVER={ODBC Driver 18 for SQL Server};SERVER=127.0.0.1,1431;"
	f"UID=sa;PWD={get_db_password()};Database=ERPSandbox;Encrypt=no;"
)
engine.connect_db(conn_str)

# Pre-seed basic DDL structures to ground the model parameters
engine.train_ddl("ocrd", "TABLE ocrd (CardCode VARCHAR(15), CardName VARCHAR(100), Balance DECIMAL(19,6), Currency VARCHAR(3))")
engine.train_ddl("ordr", "TABLE ordr (DocEntry INT, DocNum INT, DocDate DATE, CardCode VARCHAR(15), DocStatus VARCHAR(1), DocTotal DECIMAL(19,6), DocCur VARCHAR(3), DocRate DECIMAL(19,6), DocTotalFC DECIMAL(19,6))")

# Run clean prompt
user_prompt = "Select CardCode and CardName from customer master data ocrd table"

print("[⚙️] Running Cold Generation Loop (Target benchmark: ~10.72s)...")
start_time = time.time()
generated_sql = engine.generate_sql(user_prompt)
duration = time.time() - start_time

print(f"\n[⚡] Generated T-SQL in {duration:.2f} seconds:")
print(generated_sql)

print("\n[⚙️] Executing via protected run_sql wrapper...")
df = engine.run_sql(generated_sql, user_prompt=user_prompt)
print("\n[🎯] Execution Result:")
print(df)
