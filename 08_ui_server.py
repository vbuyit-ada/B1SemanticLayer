import http.server
import json
import socketserver
import time
import traceback
import urllib.parse
from pathlib import Path

from semantic_engine import NativeERPSemanticEngine, TSqlAstLinter, TSqlIntentRouter
from db_config import get_db_password

# --- SERVER CONFIGURATION ---
PORT = 5555
HOST = "0.0.0.0"  # Binds to all interfaces, allowing seamless Windows bridging
WEB_ROOT = Path(__file__).resolve().parent / "web"

# --- BACKEND HTTP API AND ROUTING HANDLER ---
class SemanticGatewayHandler(http.server.BaseHTTPRequestHandler):
    engine_instance = None

    def log_message(self, format, *args):
        pass

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            html_path = WEB_ROOT / "index.html"
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(html_path.read_text(encoding="utf-8").encode("utf-8"))
        elif self.path == "/app.js":
            js_path = WEB_ROOT / "app.js"
            self.send_response(200)
            self.send_header("Content-Type", "application/javascript; charset=utf-8")
            self.end_headers()
            self.wfile.write(js_path.read_text(encoding="utf-8").encode("utf-8"))
        else:
            self.send_error(404, "File Not Found")

    def do_POST(self):
        if self.path == "/api/query":
            start_time = time.time()
            content_length = int(self.headers.get('Content-Length', 0))
            post_data = self.rfile.read(content_length).decode('utf-8')
            
            try:
                payload = json.loads(post_data)
                user_prompt = payload.get("prompt", "").strip()
                
                if not user_prompt:
                    raise ValueError("Operational prompt payload cannot be blank.")

                route_meta = TSqlIntentRouter.route_intent(user_prompt)
                
                cache_matches = self.engine_instance.cache_collection.query(query_texts=[user_prompt], n_results=1)
                cache_status = "MISS"
                if cache_matches.get('documents') and len(cache_matches['documents']) > 0 and len(cache_matches['documents'][0]) > 0:
                    distance_score = cache_matches['distances'][0][0] if cache_matches.get('distances') else 1.0
                    if distance_score < 0.15:
                        cache_status = "HIT"

                generated_sql = self.engine_instance.generate_sql(user_prompt)
                dataframe_output = self.engine_instance.run_sql(generated_sql, user_prompt=user_prompt)
                records = dataframe_output.to_dict(orient="records")
                execution_time = time.time() - start_time
                
                response_payload = {
                    "status": "success",
                    "sql": generated_sql,
                    "data": records,
                    "metrics": {
                        "profile": route_meta["profile"],
                        "max_predict_tokens": route_meta["max_predict_tokens"],
                        "routing_strategy": route_meta["routing_strategy"],
                        "cache": cache_status,
                        "execution_time_sec": execution_time
                    }
                }
                self._send_json_response(200, response_payload)

            except Exception as query_err:
                execution_time = time.time() - start_time
                err_str = str(query_err)
                extracted_sql = ""
                
                # Check for the custom pipeline delimiter raised by semantic_engine.py
                if " | SQL_CONTEXT: " in err_str:
                    err_str, extracted_sql = err_str.split(" | SQL_CONTEXT: ", 1)
                
                error_payload = {
                    "status": "error",
                    "error": err_str,
                    "sql": extracted_sql,
                    "metrics": { "execution_time_sec": execution_time }
                }
                self._send_json_response(400, error_payload)


        elif self.path == "/api/override":
            start_time = time.time()
            content_length = int(self.headers.get('Content-Length', 0))
            post_data = self.rfile.read(content_length).decode('utf-8')
            
            try:
                payload = json.loads(post_data)
                user_prompt = payload.get("prompt", "").strip()
                expert_sql = payload.get("sql", "").strip()

                if not user_prompt or not expert_sql:
                    raise ValueError("Prompt or T-SQL code block cannot be blank.")

                expert_sql = TSqlAstLinter.clean_markdown_artifacts(expert_sql)
                TSqlAstLinter.validate_read_only_intent(expert_sql)

                # 1. Run the read-only query to ensure the expert correction is valid
                dataframe_output = self.engine_instance.run_sql(expert_sql)
                records = dataframe_output.to_dict(orient="records")

                # 2. SEED THE VECTOR CACHE RING IMMEDIATELY WITH THE EXPERT FIX
                cache_id = f"cache_{hash(user_prompt) & 0xffffffff}"
                self.engine_instance.cache_collection.upsert(
                    documents=[user_prompt],
                    metadatas=[{"sql": expert_sql}],
                    ids=[cache_id]
                )
                
                execution_time = time.time() - start_time
                
                response_payload = {
                    "status": "success",
                    "sql": expert_sql,
                    "data": records,
                    "metrics": {
                        "execution_time_sec": execution_time
                    }
                }
                self._send_json_response(200, response_payload)

            except Exception as override_err:
                execution_time = time.time() - start_time
                error_payload = {
                    "status": "error",
                    "error": str(override_err),
                    "metrics": { "execution_time_sec": execution_time }
                }
                self._send_json_response(400, error_payload)
        else:
            self.send_error(404, "Endpoint Not Found")

    def _send_json_response(self, status_code, data):
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(json.dumps(data, default=str).encode("utf-8"))

if __name__ == "__main__":
    print("=================================================================")
    print("⚡ BOOTING ENTERPRISE ERP SEMANTIC GATEWAY (PHASE 6 USER INTERFACE)")
    print("=================================================================")
    engine = NativeERPSemanticEngine(model_name="llama3.2:3b")
    # Use the established loopback connection string architecture
    conn_string = (
        "DRIVER={ODBC Driver 18 for SQL Server};"
        "SERVER=127.0.0.1,1431;"
        "DATABASE=ERPSandbox;"
        "UID=sa;"
        f"PWD={get_db_password()};"
        "Encrypt=no;"  # Swapped to 'no' to keep local loopback tests aligned
        "TrustServerCertificate=yes;"
    )

    try:
        engine.connect_db(conn_string)
        print("[🎯 DB] Database connection engine attached successfully.")
    except Exception as db_init_err:
        print(f"[⚠️ DB WARNING] Connection failed during boot phase: {db_init_err}")

    SemanticGatewayHandler.engine_instance = engine
    socketserver.TCPServer.allow_reuse_address = True
    with socketserver.TCPServer((HOST, PORT), SemanticGatewayHandler) as server:
        print(f"\n[🚀 STREAM] Engine Listening on: http://localhost:{PORT}")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("\n[🛑 SHUTDOWN] Gateway loop terminated cleanly.")
