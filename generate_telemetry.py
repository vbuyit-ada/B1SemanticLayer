import os
import sys
from db_config import get_db_password

def collect_telemetry():
    workspace_dir = os.path.expanduser("~/ai_architect_workspace/semantic_layer")
    output_file = os.path.join(workspace_dir, "workspace_telemetry_dump.txt")
    
    print(f"[⚙️] Initiating local workspace telemetry harvest...")
    
    with open(output_file, "w", encoding="utf-8") as f:
        f.write("### ⚡ LIVE WORKSPACE STATE DUMP (AUTOMATED CONTEXT SYNC) ###\n")
        f.write("=================================================================\n\n")
        
        # 1. Capture Directory Manifest
        f.write("1. CURRENT WORKING DIRECTORY MANIFEST:\n")
        f.write("----------------------------------------\n")
        if os.path.exists(workspace_dir):
            files = os.listdir(workspace_dir)
            for file in sorted(files):
                full_path = os.path.join(workspace_dir, file)
                stat = os.stat(full_path)
                is_dir = "d" if os.path.isdir(full_path) else "-"
                f.write(f"{is_dir} {stat.st_size:<8} bytes | {file}\n")
        else:
            f.write(f"Workspace directory not found at {workspace_dir}\n")
        f.write("\n=================================================================\n\n")
        
        # 2. Capture Content of semantic_engine.py
        f.write("2. LIVE CONTENT OF 'semantic_engine.py':\n")
        f.write("----------------------------------------\n")
        engine_path = os.path.join(workspace_dir, "semantic_engine.py")
        if os.path.exists(engine_path):
            with open(engine_path, "r", encoding="utf-8") as eng_f:
                f.write(eng_f.read())
        else:
            f.write("ERROR: 'semantic_engine.py' not found in workspace.\n")
        f.write("\n=================================================================\n\n")
        
        # 3. Capture Database Context (Schemas + Profiles)
        f.write("3. LIVE DATABASE LAYOUT & DATA PROFILE:\n")
        f.write("----------------------------------------\n")
        try:
            import pyodbc
            conn_str = (
                "DRIVER={ODBC Driver 18 for SQL Server};SERVER=127.0.0.1,1431;"
                f"UID=sa;PWD={get_db_password()};Database=ERPSandbox;Encrypt=no;"
            )
            with pyodbc.connect(conn_str, timeout=5) as conn:
                cursor = conn.cursor()
                tables = ['ocrd', 'ordr', 'rdr1', 'ortt']
                for table in tables:
                    f.write(f"\n[Table: {table.upper()}]\n")
                    try:
                        # Extract physical metadata from SQL Server system catalog
                        cursor.execute(f"SELECT COLUMN_NAME, DATA_TYPE FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_NAME = '{table}'")
                        cols = cursor.fetchall()
                        f.write("Columns: " + ", ".join([f"{c[0]} ({c[1]})" for c in cols]) + "\n")
                        
                        # Profile data footprint
                        cursor.execute(f"SELECT TOP 3 * FROM {table}")
                        rows = cursor.fetchall()
                        f.write(f"Top {len(rows)} Records:\n")
                        for row in rows:
                            f.write(str(list(row)) + "\n")
                    except Exception as tbl_e:
                        f.write(f"Could not profile table {table}: {tbl_e}\n")
        except ImportError:
            f.write("pyodbc not found in virtual environment execution space. Skipping DB profiling.\n")
        except Exception as db_e:
            f.write(f"Database connectivity telemetry failed: {db_e}\n")
            
    print(f"[V] Harvest complete. Telemetry compiled safely into:")
    print(f"    {output_file}")
    print("[💡] Copy the contents of that text file along with Bootstrapper V3 into your next session.")

if __name__ == '__main__':
    collect_telemetry()
