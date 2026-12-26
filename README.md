# SAP Business One Semantic Layer Sandbox

![Platform](https://img.shields.io/badge/Platform-Local--first-0078D6)
![Python](https://img.shields.io/badge/Python-3.x-3776AB?logo=python&logoColor=white)
![ERP](https://img.shields.io/badge/ERP-SAP%20Business%20One-0FAAFF)
![Vector DB](https://img.shields.io/badge/Vector%20DB-ChromaDB-00A98F)
![LLM](https://img.shields.io/badge/LLM-Ollama%20Local-success)
![License](https://img.shields.io/github/license/vbuyit-ada/B1SemanticLayer)

A local sandbox for SAP Business One-style SQL Server data and a natural-language-to-T-SQL pipeline using ChromaDB and Ollama. This is a simulation, not a production SAP Business One database.

## Setup and Telemetry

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

## Core Interface Gateway
To interact with the semantic layer via your host browser, boot up the zero-dependency localhost web platform:
```bash
python3 08_ui_server.py
```
- **Access Endpoint:** Open `http://localhost:5555` on your host browser.
- **Features Exposed:** Natural language prompt compiling, real-time routing metrics lane analysis, AST compliance guard code block verification, and human-in-the-loop expert DBA manual override interface.

## Vector Ring Auditing Tools
Your local ChromaDB cluster (`./.chromadb_storage`) is partitioned into four isolated collections (`sap_b1_ddl`, `sap_b1_documentation`, `sap_b1_golden_queries`, and `sap_b1_query_cache`) to prevent semantic cross-contamination. Run these scripts to inspect the query cache, golden queries, and documentation layers:

- **`python3 view_all_cache.py`**
  Inspects the volatile `sap_b1_query_cache` collection. Displays dynamic un-audited historical query patterns and pre-saved user/DBA manual overrides.
- **`python3 view_all_golden.py`**
  Inspects the curated `sap_b1_golden_queries` collection. Displays verified "Natural Language ➔ Perfect T-SQL" pairs used for deterministic few-shot model engineering prompts.
- **`python3 view_all_metadata.py`**
  Inspects the grounding `sap_b1_documentation` collection. Displays textual data dictionaries, ERP schema rules, table join paths, and custom UDF configurations.

## Hardening & Data Maintenance Automation
To maintain data hygiene and eliminate hallucinated model queries or stale documentation rules, run these maintenance agents:

- **`python3 graduate_cache.py`**
  Runs an asynchronous compilation check over the volatile cache ring using non-blocking `SET FMTONLY ON` gates. It **unconditionally purges corrupted T-SQL strings** that cause database exceptions and **automatically graduates valid expert overrides** directly into the permanent Golden Queries ring.
- **`python3 auto_purge_metadata.py`**
  Cross-references your live database schema catalog (`INFORMATION_SCHEMA`) with your documentation layers. It parses required database references via a rigid token whitelist (`OCRD|ORDR|RDR1|ORTT|U_[A-Z0-9_]+`), safely wiping out irrelevant or obsolete rule rows without risking false-positive deletions of standard English vocabulary.


## 🔄 系統架構與運作流程 (Architecture & Workflow)

```mermaid
flowchart TD
    A["🧑 使用者自然語言問題"] --> B["Intent Router 意圖路由"]
    B --> C["ChromaDB 向量環檢索<br/>DDL / Documentation / Golden Queries / Cache"]
    C --> D["Ollama 本地 LLM<br/>生成 T-SQL"]
    D --> E{"AST Guard<br/>語法與安全檢查"}
    E -- 不通過 --> F["Self-correction 自我修正"] --> D
    E -- 通過 --> G["SQL Server (SAP B1-style sandbox)<br/>執行查詢"]
    G --> H["結果 + Routing Metrics"]
    H --> I{"DBA 人工覆核"}
    I -- Override --> J["寫入 Golden Queries<br/>永久範例環"]
    I -- 接受 --> K["寫入 Query Cache"]
    J --> C
    K --> C

    style A fill:#e1f5fe,stroke:#0288d1
    style D fill:#e8f5e9,stroke:#388e3c
    style E fill:#fff3e0,stroke:#f57c00
    style I fill:#fff3e0,stroke:#f57c00
    style G fill:#f3e5f5,stroke:#7b1fa2
```

## Roadmap

- **Days 1-2, Phase 1: Complete.** Align Debian 13, SQL Server, and port 1431 networking. [Completed]
- **Day 3, Phase 2: Complete.** Initialize isolated Python workspace, SQLAlchemy Core, and Vanna.ai context loops. [Completed]
- **Days 4-20, Phase 2: Complete.** Reflect `OCRD`, `ORDR`, and `RDR1`; seed multi-layer vector indices. [Completed]
- **Days 21-30, Phase 2: Complete.** Add schema-isolation guards and reduce cold-loop time from 29.08s to 10.72s. [Completed]
- **Days 31-45, Phase 3: Complete.** Implement T-SQL self-correction and dynamic metadata feedback. [Completed]
- **Days 46-60, Phase 3: Complete.** Build `ORTT` exchange-rate auto-synchronizer. Unified multi-currency logic and schema creation inside primary bootstrapper asset. [Completed]
- **Days 61-75, Phase 4: Complete.** Deploy Dynamic UDF (User-Defined Field) Metadata Discovery Agents via `sys.columns` with wildcard literal escaping mapping directly to vector ring documentation layers. [Completed]
- **Days 76-90, Phase 5: Complete.** Build true structural T-SQL AST token nodes (`TSqlAstEngineGuard`), latency variance profilers, and multi-agent intent routers (`TSqlIntentRouter`) to protect local CPU loops. [Completed]
- **Phase 6: Complete.** Built a multi-tier local user interface (localhost) exposing telemetry matrices, incorporating an amber Human-in-the-Loop expert DBA override pane, and deploying non-blocking database graduation scripts. [Completed]
