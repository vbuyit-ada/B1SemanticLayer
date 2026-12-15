import time
from semantic_engine import NativeERPSemanticEngine

# Initialize the engine natively inside WSL 2
engine = NativeERPSemanticEngine(model_name="llama3.2:3b", ollama_host="http://localhost:11434")

# Re-submit the EXACT natural user intent that caused the error in Step 2
user_prompt = "Calculate total sales volume for customer Beta Retail Distribution"

print("[⚙️] Querying semantic engine with existing prompt...")
start_time = time.time()

# Run the generation path to check for cache ring lookup acceleration
retrieved_sql = engine.generate_sql(user_prompt)

duration = time.time() - start_time

print(f"\n[⚡] Pipeline Response Duration: {duration:.4f} seconds")
print(f"[🎯] Retrieved T-SQL Construct:\n{retrieved_sql}")

