# SAP Business One Semantic Layer Sandbox

![Platform](https://img.shields.io/badge/Platform-Local--first-0078D6)
![Python](https://img.shields.io/badge/Python-3.x-3776AB?logo=python&logoColor=white)
![ERP](https://img.shields.io/badge/ERP-SAP%20Business%20One-0FAAFF)
![Vector DB](https://img.shields.io/badge/Vector%20DB-ChromaDB-00A98F)
![LLM](https://img.shields.io/badge/LLM-Ollama%20Local-success)
![License](https://img.shields.io/github/license/vbuyit-ada/B1SemanticLayer)

A local sandbox for SAP Business One-style SQL Server data and a natural-language-to-T-SQL pipeline using ChromaDB and Ollama. This is a simulation, not a production SAP Business One database.

## Dashboard Preview

![SAP Business One Semantic Gateway dashboard showing the natural-language prompt, SQL review and override, executed results, and telemetry panels](docs/images/semantic-gateway-dashboard.png)

## Setup and Telemetry

> **Destructive setup warning:** `01_setup_sandbox.py` drops and recreates the `ERPSandbox` database before loading sample data. This permanently deletes existing contents in that database. Run it only against the intended disposable sandbox, after confirming the database target.

### Runtime prerequisites

- Python 3 with `chromadb`, `pandas`, `requests`, `SQLAlchemy`, `pyodbc`, and `python-dotenv` installed in the project virtual environment.
- Microsoft ODBC Driver 18 for SQL Server and a SQL Server instance reachable at `127.0.0.1,1431`.
- Ollama reachable at `http://localhost:11434` with the `llama3.2:3b` model available.

This repository does not currently include a Python dependency manifest, so provision the virtual environment before following the commands below.

Set `ERP_SANDBOX_DB_PASSWORD` in the ignored `.env` file in the workspace root:

```dotenv
ERP_SANDBOX_DB_PASSWORD='your-local-sa-password'
```

Activate the virtual environment, initialize the simulated SAP B1 tables (`01_setup_sandbox.py`), seed the ChromaDB vector rings (`02_vanna_pipeline.py`), and optionally generate a local telemetry snapshot:

```bash
source .venv/bin/activate
python 01_setup_sandbox.py
python 02_vanna_pipeline.py
python generate_telemetry.py
```

`generate_telemetry.py` overwrites `workspace_telemetry_dump.txt`. The dump includes the contents of `semantic_engine.py` and up to three rows from `OCRD`, `ORDR`, `RDR1`, and `ORTT`; review and redact it before sharing.

## Core Interface Gateway
Start the local dashboard and Python API server:
```bash
python3 08_ui_server.py
```
- **Access Endpoint:** Open `http://localhost:5555` on your host browser.
- **Dashboard Layout:** The prompt and executed results are stacked in the left column. SQL review/override and telemetry are stacked in the right column.
- **Human-in-the-Loop SQL Review:** After a query runs, review or edit the SQL in the override panel. The panel is also shown after a pipeline error, so a corrected read-only query can be submitted.
- **Override Behavior:** A valid override is executed; its results replace the current result grid, and the query cache is seeded for the original prompt.
- **Telemetry:** The dashboard reports router profile, cache status, token cap, latency, and active routing strategy.

> **Network scope:** The server listens on `0.0.0.0:5555` and does not provide authentication. Keep it on a trusted network; do not expose or forward this port to untrusted networks.

## Vector Ring Auditing Tools
Your persistent local ChromaDB store (`./.chromadb_storage`) uses four collections: `sap_b1_ddl`, `sap_b1_documentation`, `sap_b1_golden_queries`, and `sap_b1_query_cache`. Run these scripts to inspect the current cached SQL, seeded/promoted examples, and documentation:

- **`python3 view_all_cache.py`**
  Inspects the `sap_b1_query_cache` collection, including generated SQL and manual overrides for stored prompts.
- **`python3 view_all_golden.py`**
  Inspects the `sap_b1_golden_queries` collection of seeded and promoted prompt/SQL examples used as few-shot model context. A successful compilation check does not guarantee that a query is semantically correct.
- **`python3 view_all_metadata.py`**
  Inspects the grounding `sap_b1_documentation` collection. Displays textual data dictionaries, ERP schema rules, table join paths, and custom UDF configurations.

## Hardening & Data Maintenance Automation
These scripts can permanently delete or promote ChromaDB records. Review their behavior and back up `./.chromadb_storage` before running them.

- **`python3 graduate_cache.py`**
  Checks cached SQL against the database using a `SET FMTONLY ON` wrapper. It deletes cache entries whose check raises an error and promotes entries containing `JOIN`, `SUM`, or `COUNT` into the golden-query collection. This is a compilation-oriented check, not a semantic correctness review.
- **`python3 auto_purge_metadata.py`**
  Compares documentation mentions of `OCRD`, `ORDR`, `RDR1`, `ORTT`, and `U_`-prefixed identifiers with live table/column names. It permanently deletes documentation records when a standard table token is absent from both live-name sets. Missing `U_`-prefixed identifiers do not trigger deletion; the script does not validate custom UDF definitions.


## 🔄 Architecture & Workflow

```mermaid
flowchart TD
    A["User question (natural language)"] --> B["Intent Router<br/>classifies the query"]
    B --> C[("ChromaDB vector rings<br/>DDL / Documentation /<br/>Golden Queries / Cache")]
    C -->|"cache miss / context"| D["Ollama local LLM<br/>generates T-SQL"]
    C -->|"cache hit"| F
    D --> E{"Read-only linter<br/>+ structural checks"}
    E -->|"checks pass"| F[("SQL Server sandbox<br/>execute query")]
    E -->|"check fails"| H["Review SQL or error in UI"]
    F -->|"database error"| R["One-shot SQL repair"]
    R --> E
    F -->|"success"| G["Results + metrics"]
    G --> H
    H -->|"corrected SQL"| O["Read-only override validation"]
    O --> F
```

## Completed Milestones

- **Days 1-2, Phase 1: Complete.** Align Debian 13, SQL Server, and port 1431 networking. [Completed]
- **Day 3, Phase 2: Complete.** Initialize the Python workspace, SQLAlchemy Core, and ChromaDB-backed schema/documentation/query context. [Completed]
- **Days 4-20, Phase 2: Complete.** Reflect `OCRD`, `ORDR`, and `RDR1`; seed schema, documentation, and example-query vector collections. [Completed]
- **Days 21-30, Phase 2: Complete.** Add schema-isolation guards and latency profiling. [Completed]
- **Days 31-45, Phase 3: Complete.** Implement T-SQL self-correction and dynamic metadata feedback. [Completed]
- **Days 46-60, Phase 3: Complete.** Add the `ORTT` exchange-rate synchronizer and multi-currency sandbox schema. [Completed]
- **Days 61-75, Phase 4: Complete.** Add dynamic UDF discovery through SQL Server catalog queries and map discovered fields into documentation context. [Completed]
- **Days 76-90, Phase 5: Complete.** Build structural T-SQL AST nodes (`TSqlAstEngineGuard`), latency profilers, and intent routing (`TSqlIntentRouter`). [Completed]
- **Phase 6: Complete.** Build the local dashboard with telemetry and a human-in-the-loop SQL review/override panel, plus cache and metadata maintenance scripts. [Completed]

## Acknowledgements

Special thanks to **Gemini**, whose help was the main support behind this project. Gemini assisted throughout the design, implementation, debugging, and documentation, and its guidance was invaluable in bringing this semantic layer to life. This project would not have come together without it — thank you, Gemini!
