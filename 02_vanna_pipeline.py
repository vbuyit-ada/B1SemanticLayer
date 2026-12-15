#!/usr/bin/env python3
"""
Phase 2 Execution Script: Data Model Training & Multi-Currency Context Injector
Target Environment: ERPSandbox on MS SQL Server 2022 (Debian 13 / WSL 2)
Author: Senior AI Solutions Architect (Core Training Pipeline)
"""

from db_config import get_db_password
from semantic_engine import NativeERPSemanticEngine


def build_connection_string() -> str:
    return (
        "DRIVER={ODBC Driver 18 for SQL Server};"
        "SERVER=127.0.0.1,1431;"
        "DATABASE=ERPSandbox;"
        "UID=sa;"
        f"PWD={get_db_password()};"
        "Encrypt=no;"  # Swapped to 'no' to keep local loopback tests aligned
        "TrustServerCertificate=yes;"
    )


def seed_documentation_context(engine: NativeERPSemanticEngine):
    print("[*] Seeding multi-currency context rules into ChromaDB vector space...")

    engine.train_documentation(
        1,
        "Table OCRD holds Business Partners.\n"
        "- CardCode: Unique identifier and Primary Key.\n"
        "- CardName: Customer or vendor designation name.\n"
        "- Currency: Account base transaction currency. If populated with '##', "
        "it denotes a multi-currency account capable of trading across all active currencies (e.g., USD, EUR).",
    )

    engine.train_documentation(
        2,
        "Table ORDR holds Sales Order Headers.\n"
        "- DocEntry: Internal unique transaction Primary Key.\n"
        "- CardCode: Foreign Key matching OCRD.CardCode.\n"
        "- DocCur: The string currency code of the document transaction (e.g., 'USD', 'EUR').\n"
        "- DocRate: The conversion exchange rate applied to transform Foreign Currency values into Local Currency.\n"
        "- DocTotal: Document value calculated strictly in Local Currency.\n"
        "- DocTotalFC: Document value calculated strictly in Foreign Currency.",
    )

    engine.train_documentation(
        3,
        "Table RDR1 holds Sales Order Line Items.\n"
        "- DocEntry: Foreign key linking directly to ORDR.DocEntry.\n"
        "- LineNum: Line tracking identifier.\n"
        "- LineTotal: Total value of the item line calculated in Local Currency.\n"
        "- TotalFrgn: Total value of the item line calculated in Foreign Currency.\n"
        "- U_PortOfOrigin: Custom user-defined field mapping shipping origins.",
    )

    engine.train_documentation(
        4,
        "Table ORTT stores dated exchange-rate snapshots by currency.\n"
        "- RateDate: the effective date of the exchange-rate record.\n"
        "- Currency: the foreign currency code, such as EUR or USD.\n"
        "- Rate: the stored exchange rate. In the seeded sample, it is USD per one unit of foreign currency.\n"
        "- DataSource: the source marker; M denotes the manually seeded sample rows.\n"
        "- UserSign: the user signature associated with the row.",
    )

    # ──── INJECTED BRIDGE PROTECTION RULE ────
    engine.train_documentation(
        5,
        "--- SAP B1 STANDARD JOIN PATHS AND INTEGRITY RULES ---\n"
        "1. Document Line tables (such as RDR1) NEVER join directly to Business Partner Master Data (OCRD).\n"
        "2. To connect RDR1 lines to OCRD partner columns, you MUST first bridge RDR1 to the header table (ORDR) "
        "using 'RDR1.DocEntry = ORDR.DocEntry', and then connect ORDR to OCRD using 'ORDR.CardCode = OCRD.CardCode'.\n"
        "3. Never attempt to equate a numeric DocEntry field directly to an alphanumeric CardCode string field."
    )

    # ──── INJECTED CURRENCY SNAPS JOIN PATH RULES ────
    engine.train_documentation(
        6,
        "--- SAP B1 EXCHANGE RATE JOIN PATHS AND TIMESTAMPS ---\n"
        "1. Table ORDR links to exchange-rate snapshot Table ORTT via a composite relationship.\n"
        "2. To fetch historical rates matching order transactions, join ORDR to ORTT matching "
        "both currency codes AND specific posting dates exactly:\n"
        "   'ON ORDR.DocCur = ORTT.Currency AND ORDR.DocDate = ORTT.RateDate'\n"
        "3. Columns 'Rate' and 'RateDate' reside ONLY on ORTT. Never select them using an ORDR alias."
    )   


def seed_ddl_context(engine: NativeERPSemanticEngine):
    print("[*] Ingesting verified DDL schema definitions...")

    ddl_ocrd = "CREATE TABLE OCRD (CardCode VARCHAR(15) PRIMARY KEY, CardName VARCHAR(100), GroupCode INT, Balance NUMERIC(19,6), Currency NVARCHAR(3));"
    ddl_ordr = "CREATE TABLE ORDR (DocEntry INT PRIMARY KEY, DocNum INT NOT NULL, DocDate DATE, CardCode VARCHAR(15), DocStatus CHAR(1), DocTotal NUMERIC(19,6), DocCur NVARCHAR(3), DocRate NUMERIC(19,6), DocTotalFC NUMERIC(19,6));"
    ddl_rdr1 = "CREATE TABLE RDR1 (DocEntry INT, LineNum INT, ItemCode VARCHAR(20), Quantity NUMERIC(19,6), Price NUMERIC(19,6), LineTotal NUMERIC(19,6), TotalFrgn NUMERIC(19,6), U_PortOfOrigin NVARCHAR(50));"
    ddl_ortt = "CREATE TABLE ORTT (RateDate DATE NOT NULL, Currency NVARCHAR(3) NOT NULL, Rate NUMERIC(19,6) NOT NULL, DataSource VARCHAR(1) NOT NULL, UserSign INT NOT NULL, CONSTRAINT PK_ORTT PRIMARY KEY (Currency, RateDate));"

    engine.train_ddl("OCRD", ddl_ocrd)
    engine.train_ddl("ORDR", ddl_ordr)
    engine.train_ddl("RDR1", ddl_rdr1)
    engine.train_ddl("ORTT", ddl_ortt)


def seed_multi_currency_queries(engine: NativeERPSemanticEngine):
    print("[*] Registering explicit deterministic multi-currency T-SQL golden query patterns...")

    engine.train_golden_query(
        1,
        "What is our total open order volume in Euros?",
        "SELECT SUM(t0.DocTotalFC) AS TotalSalesEUR FROM ORDR t0 WHERE t0.DocCur = 'EUR' AND t0.DocStatus = 'O';",
    )

    engine.train_golden_query(
        2,
        "Show total sales in both local currency and foreign currency grouped by currency code.",
        "SELECT t0.DocCur, SUM(t0.DocTotal) AS TotalLocalCurrency, SUM(t0.DocTotalFC) AS TotalForeignCurrency FROM ORDR t0 GROUP BY t0.DocCur;",
    )

    engine.train_golden_query(
        3,
        "Show line item totals in foreign currency for document entry 1.",
        "SELECT t0.LineNum, t0.ItemCode, t0.LineTotal, t0.TotalFrgn FROM RDR1 t0 WHERE t0.DocEntry = 1;",
    )

    engine.train_golden_query(
        4,
        "Calculate the conversion variance exposure for all Euro orders against a target evaluation rate of 1.15.",
        "SELECT t0.DocNum, t0.DocTotalFC, t0.DocTotal AS ActualLocalTotal, (t0.DocTotalFC * 1.15) AS EvaluatedLocalTotal, (t0.DocTotal - (t0.DocTotalFC * 1.15)) AS ExchangeRateVariance FROM ORDR t0 WHERE t0.DocCur = 'EUR';",
    )

    engine.train_golden_query(
        5,
        "Show the latest exchange-rate snapshot for each currency.",
        "WITH ranked_rates AS (SELECT t0.Currency, t0.Rate, t0.RateDate, t0.DataSource, ROW_NUMBER() OVER (PARTITION BY t0.Currency ORDER BY t0.RateDate DESC) AS rn FROM ORTT t0) SELECT Currency, Rate, RateDate, DataSource FROM ranked_rates WHERE rn = 1 ORDER BY Currency;",
    )

    engine.train_golden_query(
        6,
        "What is the live rate for EUR?",
        "SELECT TOP 1 t0.Currency, t0.Rate, t0.RateDate FROM ORTT t0 WHERE t0.Currency = 'EUR' ORDER BY t0.RateDate DESC;",
    )


def train_multi_currency_layer():
    engine = NativeERPSemanticEngine()
    print("[*] Configuring database connection metrics for ERPSandbox...")
    engine.connect_db(build_connection_string())

    seed_documentation_context(engine)
    seed_ddl_context(engine)
    seed_multi_currency_queries(engine)

    print("=================================================================")
    print("⚡ SEEDING REALISTIC FEW-SHOT JOIN PATTERNS TO VECTOR RING")
    print("=================================================================")

    print("[⚙️ TRAINING] Injecting complex multi-table join template...")
    engine.train_golden_query(
        query_id="complex_udf_join_anchor",
        question="Show all order details along with line items where the tracking port is Thailand",
        sql=(
            "SELECT t0.CardCode, t1.DocNum, t2.ItemCode, t2.LineTotal, t2.U_PortOfOrigin "
            "FROM OCRD t0 "
            "INNER JOIN ORDR t1 ON t0.CardCode = t1.CardCode "
            "INNER JOIN RDR1 t2 ON t1.DocEntry = t2.DocEntry "
            "WHERE t2.U_PortOfOrigin = 'Thailand';"
        ),
    )

    print("[⚙️ TRAINING] Injecting line-to-customer currency bridging template...")
    engine.train_golden_query(
        query_id="line_foreign_customer_bridge",
        question="Find the total foreign currency document total and customer name for lines shipped from Thailand",
        sql=(
            "SELECT t1.DocTotalFC, t2.CardName "
            "FROM RDR1 t0 "
            "INNER JOIN ORDR t1 ON t0.DocEntry = t1.DocEntry "
            "INNER JOIN OCRD t2 ON t1.CardCode = t2.CardCode "
            "WHERE t0.U_PortOfOrigin = 'Thailand';"
        ),
    )

    print("[⚙️ TRAINING] Injecting currency-to-date tracking anchor pattern...")
    engine.train_golden_query(
        query_id="order_date_exchange_lookup",
        question="Find the transaction currency and historical exchange rate for orders processed on March 16 2026",
        sql=(
            "SELECT t0.DocCur, t1.Rate, t1.RateDate "
            "FROM ORDR t0 "
            "INNER JOIN ORTT t1 ON t0.DocCur = t1.Currency AND t0.DocDate = t1.RateDate "
            "WHERE t0.DocDate = '2026-03-16';"
        ),
    )

    print("[💾 SUCCESS] Golden vector ring updated. Few-shot reasoning path locked.")
    print("[+] ChromaDB Context Store successfully updated with Multi-Currency semantic layers, including ORTT exchange-rate rules.")


if __name__ == "__main__":
    train_multi_currency_layer()
