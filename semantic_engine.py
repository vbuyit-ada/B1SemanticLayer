import urllib.parse
import requests
import chromadb
import pandas as pd
from sqlalchemy import create_engine, text
from typing import Optional

import re

class TSqlIntentRouter:
    """
    ZERO-DEPENDENCY INTENT ROUTER MIDDLEWARE
    Classifies raw user prompts into operational profiles to protect 
    local CPU loops from processing unnecessary prompt bulk.
    """
    @staticmethod
    def route_intent(user_prompt: str) -> dict:
        prompt_upper = user_prompt.upper()
        if any(k in prompt_upper for k in ["WHAT COLUMNS", "SCHEMA", "TABLE STRUCTURE", "DEFINITION", "UDF", "FIELDS"]):
            return {"profile": "METADATA", "max_predict_tokens": 60, "routing_strategy": "Direct vector documentation injection"}
        if any(k in prompt_upper for k in ["TOTAL", "COUNT", "SUM", "AVERAGE", "AVG", "GROUP BY", "TREND", "COMPARE", "ANALYZE", "VARIANCE"]):
            return {"profile": "ANALYTICAL", "max_predict_tokens": 150, "routing_strategy": "Multi-table join extraction + Aggregation rules"}
        return {"profile": "TRANSACTIONAL", "max_predict_tokens": 90, "routing_strategy": "Single-table shortcut optimization"}


# =====================================================================
# PHASE 5 ZERO-DEPENDENCY AST COMPILER & ENGINE GUARD
# =====================================================================
class AstNode:
    def to_dict(self): raise NotImplementedError

class IdentifierNode(AstNode):
    def __init__(self, name, prefix=None):
        self.name, self.prefix = name, prefix
    def to_dict(self): return {"type": "Identifier", "prefix": self.prefix, "name": self.name}

class TableSourceNode(AstNode):
    def __init__(self, table_name, alias=None):
        self.table_name, self.alias = table_name, alias
    def to_dict(self): return {"type": "TableSource", "table_name": self.table_name, "alias": self.alias}

class JoinNode(AstNode):
    def __init__(self, join_type, table_source, condition_raw):
        self.join_type, self.table_source, self.condition_raw = join_type, table_source, condition_raw
    def to_dict(self): return {"type": "JoinClause", "join_type": self.join_type, "source": self.table_source.to_dict(), "condition": self.condition_raw}

class SelectStatementNode(AstNode):
    def __init__(self):
        self.projection_list, self.from_table, self.joins = [], None, []
        self.where_clause_raw, self.group_by_raw, self.order_by_raw = None, None, None
    def to_dict(self):
        return {
            "type": "SelectStatement", "select": [p.to_dict() for p in self.projection_list],
            "from": self.from_table.to_dict() if self.from_table else None, "joins": [j.to_dict() for j in self.joins],
            "where": self.where_clause_raw, "group_by": self.group_by_raw, "order_by": self.order_by_raw
        }

class TSqlAstEngineGuard:
    """Zero-dependency structural analyzer that verifies code safety properties."""
    @classmethod
    def compile_tree(cls, raw_sql):
        normalized = re.sub(r'\s+', ' ', raw_sql).strip()
        ast = SelectStatementNode()
        
        # 1. Parse Select
        s_match = re.search(r'SELECT\s+(.*?)\s+FROM', normalized, re.IGNORECASE)
        if s_match:
            for f in s_match.group(1).split(','):
                f = f.strip()
                f_match = re.match(r'(\w+\()(\w+)\.(\w+)(\))', f, re.IGNORECASE)
                if f_match:
                    ast.projection_list.append(IdentifierNode(name=f"{f_match.group(1)}{f_match.group(2)}.{f_match.group(3)}{f_match.group(4)}", prefix=f_match.group(2)))
                elif '.' in f:
                    parts = f.split('.')
                    ast.projection_list.append(IdentifierNode(name=parts[1], prefix=parts[0]))
                else:
                    ast.projection_list.append(IdentifierNode(name=f))

        # 2. Parse From
        f_match = re.search(r'FROM\s+(\w+)(?:\s+(?:AS\s+)?(\w+))?', normalized, re.IGNORECASE)
        if f_match:
            alias = f_match.group(2)
            if alias and alias.upper() in ["JOIN", "INNER", "LEFT", "RIGHT", "WHERE", "GROUP", "ORDER"]: alias = None
            ast.from_table = TableSourceNode(f_match.group(1), alias)

        # 3. Parse Joins
        for m in re.finditer(r'(INNER|LEFT|RIGHT)?\s*JOIN\s+(\w+)(?:\s+(?:AS\s+)?(\w+))?\s+ON\s+(.*?)(?=\s+(?:INNER|LEFT|RIGHT|WHERE|GROUP|ORDER|$))', normalized, re.IGNORECASE):
            ast.joins.append(JoinNode(join_type=(m.group(1) or "INNER").upper(), table_source=TableSourceNode(m.group(2), m.group(3)), condition_raw=m.group(4)))

        # 4, 5, 6. Parse Clauses
        w_m = re.search(r'WHERE\s+(.*?)(?=\s+(?:GROUP|ORDER)|$)', normalized, re.IGNORECASE)
        if w_m: ast.where_clause_raw = w_m.group(1).strip()
        g_m = re.search(r'GROUP\s+BY\s+(.*?)(?=\s+ORDER|$)', normalized, re.IGNORECASE)
        if g_m: ast.group_by_raw = g_m.group(1).strip()
        o_m = re.search(r'ORDER\s+BY\s+(.*?)$', normalized, re.IGNORECASE)
        if o_m: ast.order_by_raw = o_m.group(1).strip()
        return ast

    @classmethod
    def verify_compliance(cls, sql):
        ast = cls.compile_tree(sql)
        for node in ast.projection_list:
            if not node.prefix:
                raise ValueError(f"[🚨 AST EXCEPTION] Unaliased target field: '{node.name}'. Column must have prefix.")
        if not ast.joins and ast.from_table and ast.from_table.alias != 't0':
            raise ValueError(f"[🚨 AST EXCEPTION] Single table shortcuts must use alias 't0'. Got '{ast.from_table.alias}'.")


class TSqlAstLinter:
    """
    ZERO-DEPENDENCY AST LINTER & RE-WRITER MIDDLEWARE
    Intercepts raw LLM outputs to fix structural T-SQL syntax bugs 
    and block unauthorized transaction syntax before compilation.
    """
    @staticmethod
    def clean_markdown_artifacts(raw_sql: str) -> str:
        """Strips stray backticks, markdown markers, and comment headers."""
        cleaned = raw_sql.replace("```sql", "").replace("```", "")
        # Remove single-line comments generated by small models
        cleaned = re.sub(r'--.*$', '', cleaned, flags=re.MULTILINE)
        return cleaned.strip()

    @staticmethod
    def enforce_explicit_aliasing(sql: str) -> str:
        """
        Scans select blocks to verify basic column compliance.
        Ensures common target fields have explicit alias paths.
        """
        pattern = r'(?<!\bt\d\.)\b(DocEntry|CardCode|LineNum|Currency)\b'
        # If single table is in play (no JOIN), enforce t0 prefix
        if "JOIN" not in sql.upper():
            return re.sub(pattern, r't0.\1', sql)
        return sql

    @staticmethod
    def validate_read_only_intent(sql: str) -> None:
        """
        PRODUCTION SECURE GATEWAY:
        Strictly analyzes tokens to enforce read-only execution patterns.
        """
        upper_sql = sql.upper().strip()
        
        # Enforce that the semantic layer can only initiate read targets
        if not upper_sql.startswith("SELECT") and not upper_sql.startswith("WITH"):
            raise PermissionError("[🚨 SECURITY ANOMALY] Compiled query must strictly begin with a SELECT or WITH statement.")

        statement = upper_sql[:-1].rstrip() if upper_sql.endswith(";") else upper_sql
        if ";" in statement:
            raise PermissionError("[🚨 SECURITY ANOMALY] Only one SQL statement may be executed.")
            
        # Hard isolation boundaries against destructive patterns or modifications
        destructive_tokens = [
            "DROP", "DELETE", "TRUNCATE", "UPDATE", "INSERT", "ALTER", "GRANT", "REVOKE",
            "EXEC", "EXECUTE", "INTO", "MERGE", "CREATE", "USE", "BACKUP", "RESTORE",
            "DBCC", "WAITFOR", "BULK", "OPENROWSET", "OPENQUERY", "OPENDATASOURCE",
        ]
        for token in destructive_tokens:
            # Match boundary words only to avoid false positives on table/field text
            if re.search(r'\b' + token + r'\b', statement):
                raise PermissionError(f"[🚨 SECURITY ANOMALY] Unauthorized transaction keyword detected: '{token}'")

    @classmethod
    def rewrite_query(cls, raw_sql: str) -> str:
        """Unified transformation loop."""
        sql = cls.clean_markdown_artifacts(raw_sql)
        sql = cls.enforce_explicit_aliasing(sql)
        sql = re.sub(r'\s+', ' ', sql)  # Standardize spacing
        
        # Enforce security verification boundary before returning statement to execution gates
        cls.validate_read_only_intent(sql)
        
        return sql.strip()

class NativeERPSemanticEngine:
    """
    HIGH-PERFORMANCE ENTERPRISE MIDDLEWARE:
    Features an integrated local Semantic Caching Layer to bypass CPU processing latency.
    Enforces strict table isolation rules to prevent small LLM join hallucinations.
    """
    def __init__(self, model_name="llama3.2:3b", ollama_host="http://localhost:11434"):
        self.model_name = model_name
        self.ollama_host = ollama_host
        
        self.chroma_client = chromadb.PersistentClient(path="./.chromadb_storage")
        
        self.ddl_collection = self.chroma_client.get_or_create_collection(name="sap_b1_ddl")
        self.golden_collection = self.chroma_client.get_or_create_collection(name="sap_b1_golden_queries")
        self.doc_collection = self.chroma_client.get_or_create_collection(name="sap_b1_documentation")
        self.cache_collection = self.chroma_client.get_or_create_collection(name="sap_b1_query_cache")
        
        self.db_engine = None

    def connect_db(self, conn_str):
        params = urllib.parse.quote_plus(conn_str)
        self.db_engine = create_engine(f"mssql+pyodbc:///?odbc_connect={params}")

    def train_ddl(self, table_name, ddl_text):
        self.ddl_collection.upsert(documents=[ddl_text], ids=[table_name])

    def train_golden_query(self, query_id, question, sql):
        self.golden_collection.upsert(
            documents=[question], 
            metadatas=[{"sql": sql}], 
            ids=[f"q_{query_id}"]
        )

    def train_documentation(self, doc_id, doc_text):
        self.doc_collection.upsert(documents=[doc_text], ids=[f"doc_{doc_id}"])

    def generate_sql(self, user_prompt):
        # ----------------------------------------------------------------------
        # 1. SEMANTIC VECTOR CACHE LOOKUP CHECK
        # ----------------------------------------------------------------------

        # Execute Phase 5 Traffic-Cop Intent Routing Classification
        route_meta = TSqlIntentRouter.route_intent(user_prompt)
        print(f"\n[🧭 ROUTER] Selected Profile: {route_meta['profile']} | Strategy: {route_meta['routing_strategy']}")


        cache_matches = self.cache_collection.query(query_texts=[user_prompt], n_results=1)
        
        if cache_matches.get('documents') and len(cache_matches['documents']) > 0 and len(cache_matches['documents'][0]) > 0:
            distance_score = cache_matches['distances'][0][0] if cache_matches.get('distances') else 1.0
            
            # Hit target baseline configuration
            if distance_score < 0.15:
                cached_metadata = cache_matches['metadatas'][0][0]
                if cached_metadata and "sql" in cached_metadata:
                    print("\n[V] Cache Hit! Bypassing CPU local inference execution loop.")
                    return cached_metadata["sql"]

        # ----------------------------------------------------------------------
        # 2. STANDARD RAG COMPILATION & GENERATION PATHWAY (CACHE MISS)
        # ----------------------------------------------------------------------
        # Fetch physical table DDL schemas
        ddl_matches = self.ddl_collection.query(query_texts=[user_prompt], n_results=3)
        flat_ddl_list = []
        if ddl_matches.get('documents'):
            for sublist in ddl_matches['documents']:
                if isinstance(sublist, list):
                    flat_ddl_list.extend([str(item) for item in sublist])
                else:
                    flat_ddl_list.append(str(sublist))
        context_ddl = "\n".join(flat_ddl_list)

        # Fetch multi-currency and metadata rule files
        doc_matches = self.doc_collection.query(query_texts=[user_prompt], n_results=2)
        flat_doc_list = []
        if doc_matches.get('documents'):
            for sublist in doc_matches['documents']:
                if isinstance(sublist, list):
                    flat_doc_list.extend([str(item) for item in sublist])
                else:
                    flat_doc_list.append(str(sublist))
        context_rules = "\n".join(flat_doc_list)

        # ----------------------------------------------------------------------
        # 3. DYNAMIC FEW-SHOT INJECTION FRAMEWORK (STRATIFIED PATTERN MATCHING)
        # ----------------------------------------------------------------------
        golden_matches = self.golden_collection.query(query_texts=[user_prompt], n_results=3)
        few_shot_context_elements = []
        
        if golden_matches.get('documents') and len(golden_matches['documents']) > 0:
            # EXTRACT INDEX 0: Converts 2D list results [[...]] into standard 1D iteration arrays
            docs = golden_matches['documents'][0]
            metadatas = golden_matches['metadatas'][0]
            distances = golden_matches['distances'][0] if golden_matches.get('distances') else [0.0] * len(docs)
            
            for idx, (doc, meta, dist) in enumerate(zip(docs, metadatas, distances)):
                if isinstance(meta, dict) and "sql" in meta:
                    pattern_block = (
                        f"[Pattern #{idx+1} | Semantic Distance: {dist:.4f}]\n"
                        f"User Intent: {doc}\n"
                        f"Validated Target T-SQL:\n{meta['sql']}"
                    )
                    few_shot_context_elements.append(pattern_block)
        
        few_shot_context = "\n\n".join(few_shot_context_elements) if few_shot_context_elements else "No historical reference patterns identified for this intent."

        # ----------------------------------------------------------------------
        # 4. DECOUPLED ENTERPRISE INSTRUCTION COMPILATION (NO HARDCODED FIELDS)
        # ----------------------------------------------------------------------
        system_instruction = (
            f"You are a Senior Microsoft SQL Server T-SQL Expert writing optimized queries for a simulated SAP Business One schema.\n"
            f"Your output must adapt dynamically to the schema structures and rule mappings provided below.\n\n"
            f"--- DISCOVERED PHYSICAL SCHEMA CONTEXT ---\n{context_ddl}\n\n"
            f"--- DISCOVERED MULTI-CURRENCY & UDF ENTITY RULES ---\n{context_rules}\n\n"
            f"--- NEAREST STRATIFIED REFERENCE PATTERN ---\n{few_shot_context}\n\n"
            f"Task: Generate a raw, valid T-SQL query that answers exactly: '{user_prompt}'\n\n"
            f"CRITICAL COMPILATION ENGINE RULES:\n"
            f"- Return ONLY the raw, executable T-SQL query string. Do NOT add ```sql block wraps, markdown formatting, or text commentary.\n"
            f"- SINGLE TABLE SHORTCUT MANDATE: If all requested columns exist entirely within a single discovered table definition above, you MUST query from that table ONLY using alias t0. Do NOT construct unnecessary table joins.\n"
            f"- STRICT COLUMN MINIMIZATION: Select ONLY the specific columns explicitly required to directly satisfy the user prompt. Do not add extra unrequested fields.\n"
            f"- GENERALIZED ALIASING MANDATE: If joining multiple discovered tables, assign clean, unique sequential short aliases (e.g., t0, t1, t2) based on the order the tables appear in your FROM block.\n"
            f"- EXPLICIT ALIAS PREFIX MANDATE: Every single column referenced in the SELECT, WHERE, JOIN, and GROUP BY blocks MUST be explicitly prefixed with its designated table alias.\n"
            f"- FOREIGN KEY ALIGNMENT: Identify relationships dynamically by matching intersecting key fields (such as matching DocEntry to DocEntry, or CardCode to CardCode) present within the provided physical schema text.\n"
            f"- SALES TOTALS: For total sales or order value, aggregate sales-order header amounts from ORDR with SUM; never label a single DocTotal or DocTotalFC row as a total. Use DocTotalFC grouped by DocCur when currency is unspecified, and use DocTotal only when local-currency value is explicitly requested.\n"
            f"- CUSTOMER FILTERS: When a company or customer name is given, join ORDR to OCRD on CardCode and filter by the exact OCRD.CardName value. Do not treat a company name as an ItemCode or other line field. Preserve the requested name literally; no match should naturally return no rows.\n"
            f"- SALES ORDER SCOPE: Do not filter DocStatus unless the user explicitly asks for a status such as open or closed. Do not join RDR1 for header-level sales totals unless item or line detail is requested."
        )

        url = f"{self.ollama_host}/api/generate"
        payload = {
            "model": self.model_name,
            "prompt": system_instruction,
            "stream": False,
            # Previous options without an explicit context cap, retained for rollback:
            # "options": {
            #     "temperature": 0.0,
            #     "num_predict": route_meta["max_predict_tokens"],
            #     "num_thread": 4
            # },
            "options": {
                "temperature": 0.0,
                "num_predict": route_meta["max_predict_tokens"],
                "num_thread": 4,
                "num_ctx": 4096
            }
        }
        
        response = requests.post(url, json=payload, timeout=90)
        response.raise_for_status()
        raw_sql = response.json().get("response", "").strip()
        
        # ──── EXECUTE DETERMINISTIC AST PIPELINE ROUTING ────
        cleaned_sql = TSqlAstLinter.rewrite_query(raw_sql)

        # ──── NEW PHASE 5 STRUCTURAL ENGINE COMPLIANCE AUDIT GATEWAY ────
        TSqlAstEngineGuard.verify_compliance(cleaned_sql)



        # Register optimized output into local vector storage
        cache_id = f"cache_{hash(user_prompt) & 0xffffffff}"
        self.cache_collection.upsert(
            documents=[user_prompt],
            metadatas=[{"sql": cleaned_sql}],
            ids=[cache_id]
        )
        
        return cleaned_sql


    def run_sql(self, sql_query: str, user_prompt: Optional[str] = None) -> pd.DataFrame:
        """
        PRODUCTION INTERCEPTOR GATE:
        Executes T-SQL commands within a protected transaction block.
        If an engine failure occurs, intercepts telemetry, routes it back to the local 3B model loop,
        and dynamically updates the golden/cache ring before returning data.
        """
        try:
            with self.db_engine.connect() as conn:
                # Execute standard path
                return pd.read_sql_query(text(sql_query), conn)
                
        except Exception as db_err:
            error_message = str(db_err)
            print(f"\n[⚠️ RUNTIME DATABASE ERROR] Intercepted T-SQL failure.")
            print(f"Telemetry Payload: {error_message}")
            
            if not user_prompt:
                raise db_err
                
            print(f"[⚙️ INITIATING SELF-CORRECTION LOOP] Capped at num_thread: 4 for llama3.2:3b")
            corrected_sql = self._auto_repair_tsql(sql_query, error_message, user_prompt)
            
            # Route the repaired code through the AST pipeline to guarantee formatting safety
            cleaned_corrected_sql = TSqlAstLinter.rewrite_query(corrected_sql)

            # ──── PHASE 5 REPAIR ACCURACY VERIFICATION GATEWAY ────
            TSqlAstEngineGuard.verify_compliance(cleaned_corrected_sql)

            
            try:
                with self.db_engine.connect() as conn:
                    df_corrected = pd.read_sql_query(text(cleaned_corrected_sql), conn)
                    
                print(f"[⚡ SELF-HEALING SUCCESSFUL] Corrected query executed successfully.")
                print(f"[🎯 REPAIRED T-SQL]:\n{cleaned_corrected_sql}\n")
                
                cache_id = f"cache_{hash(user_prompt) & 0xffffffff}"
                self.cache_collection.upsert(
                    documents=[user_prompt],
                    metadatas=[{"sql": cleaned_corrected_sql}],
                    ids=[cache_id]
                )
                return df_corrected

                
            except Exception as final_err:
                print(f"[🚨 CRITICAL ENGINE FAILURE] Self-correction script failed database validation.")
                # Wrap the error details so our Phase 6 UI can read the broken query context
                extended_err = Exception(f"{str(final_err)} | SQL_CONTEXT: {cleaned_corrected_sql}")
                raise extended_err

    def _auto_repair_tsql(self, broken_sql: str, error_msg: str, user_prompt: str) -> str:
        """
        DETERMINISTIC REPAIR LOOP:
        Highly constrained one-shot execution engine using temperature 0.0 to prevent 
        hallucinations in small 3B parameters models.
        """
        # Get context from existing chroma collections to keep the fix grounded in your real database rules
        ddl_matches = self.ddl_collection.query(query_texts=[user_prompt], n_results=1)
        context_ddl = ddl_matches['documents'][0][0] if ddl_matches.get('documents') and len(ddl_matches['documents'][0]) > 0 else ""

        correction_instruction = (
            f"You are a strict Microsoft SQL Server 2022 expert system optimization agent.\n"
            f"Your sole objective is to fix a broken T-SQL statement based on database error telemetry.\n\n"
            f"Reference Schema Context:\n{context_ddl}\n\n"
            f"Broken T-SQL Statement Generated:\n{broken_sql}\n\n"
            f"Database Error Message:\n{error_msg}\n\n"
            f"CRITICAL INFERENCE GUARDRAILS:\n"
            f"- Return ONLY the raw, executable fixed T-SQL query string.\n"
            f"- Do NOT add ```sql block wraps, markdown symbols, or text explanations.\n"
            f"- Fix missing aliases, invalid column names, or incorrect join predicates.\n"
            f"- Output strictly valid T-SQL syntax that resolves the error above."
        )

        url = f"{self.ollama_host}/api/generate"
        payload = {
            "model": self.model_name,
            "prompt": correction_instruction,
            "stream": False,
            # Previous options without an explicit context cap, retained for rollback:
            # "options": {
            #     "temperature": 0.0,
            #     "num_predict": 120,
            #     "num_thread": 4
            # },
            "options": {
                "temperature": 0.0,      # Eliminates token divergence 
                "num_predict": 120,      # Caps execution footprint
                "num_thread": 4,         # Enforces hardware resource profile limit
                "num_ctx": 4096
            }
        }

        response = requests.post(url, json=payload, timeout=90)
        response.raise_for_status()
        raw_repair = response.json().get("response", "").strip()

        # Handle fallback markdown wrapping anomalies if the model drifts
        if raw_repair.startswith("```"):
            raw_repair = "\n".join(raw_repair.split("\n")[1:-1])
        cleaned_repair = raw_repair.replace("```sql", "").replace("```", "").strip()

        return cleaned_repair
