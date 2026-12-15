import os
import urllib.parse
from sqlalchemy import create_engine, text
from db_config import get_db_password

# 1. Connection Configurations
SERVER = "127.0.0.1,1431"
DRIVER = "ODBC Driver 18 for SQL Server"
UID = "sa"
PWD = get_db_password()

# URL-encode the parameters for secure DSN passing
params = urllib.parse.quote_plus(
    f"DRIVER={{{DRIVER}}};SERVER={SERVER};UID={UID};PWD={PWD};Encrypt=yes;TrustServerCertificate=yes;"
)

# 2. Establish Master Engine with AUTOCOMMIT to execute DDL drops safely
print("[*] Connecting to Master database context...")
master_engine = create_engine(f"mssql+pyodbc:///?odbc_connect={params}", isolation_level="AUTOCOMMIT")

print("[*] Re-initializing ERPSandbox with Production SAP B1 Naming Conventions...")
with master_engine.connect() as conn:
    conn.execute(text("IF DB_ID('ERPSandbox') IS NOT NULL ALTER DATABASE ERPSandbox SET SINGLE_USER WITH ROLLBACK IMMEDIATE;"))
    conn.execute(text("IF DB_ID('ERPSandbox') IS NOT NULL DROP DATABASE ERPSandbox;"))
    conn.execute(text("CREATE DATABASE ERPSandbox;"))

# 3. Re-bind Engine directly to our isolated 'ERPSandbox' scope
sandbox_params = urllib.parse.quote_plus(
    f"DRIVER={{{DRIVER}}};SERVER={SERVER};DATABASE=ERPSandbox;UID={UID};PWD={PWD};Encrypt=yes;TrustServerCertificate=yes;"
)
engine = create_engine(f"mssql+pyodbc:///?odbc_connect={sandbox_params}")

# 4. Strict SAP B1 Physical Schema Definitions (Including Phase 3 & 4 Assets)
ddl_statements = [
    """
    -- OCRD: Business Partners Master Data
    CREATE TABLE OCRD (
        CardCode VARCHAR(15) PRIMARY KEY,
        CardName NVARCHAR(100) NOT NULL,
        GroupCode INT NOT NULL,
        Balance NUMERIC(19,6) DEFAULT 0.000000,
        Currency NVARCHAR(3) NULL -- Multi-Currency Tracking Field
    );
    """,
    """
    -- ORDR: Sales Order Header
    CREATE TABLE ORDR (
        DocEntry INT IDENTITY(1,1) PRIMARY KEY,
        DocNum INT UNIQUE NOT NULL,
        DocDate DATE NOT NULL,
        CardCode VARCHAR(15) FOREIGN KEY REFERENCES OCRD(CardCode),
        DocStatus CHAR(1) CHECK (DocStatus IN ('O', 'C')), -- 'O' = Open, 'C' = Closed
        DocTotal NUMERIC(19,6) NOT NULL,
        DocCur NVARCHAR(3) NULL,       -- Transaction Target Currency
        DocRate NUMERIC(19,6) NULL,     -- Specific Point-In-Time FX Rate
        DocTotalFC NUMERIC(19,6) NULL   -- Total Value in Foreign Currency
    );
    """,
    """
    -- RDR1: Sales Order Lines
    CREATE TABLE RDR1 (
        DocEntry INT FOREIGN KEY REFERENCES ORDR(DocEntry),
        LineNum INT NOT NULL,
        ItemCode VARCHAR(20) NOT NULL,
        Quantity NUMERIC(19,6) NOT NULL,
        Price NUMERIC(19,6) NOT NULL,
        LineTotal AS (Quantity * Price) PERSISTED, -- Optimized computed column
        TotalFrgn NUMERIC(19,6) NULL,              -- Line total in foreign currency
        U_PortOfOrigin NVARCHAR(50) NULL,          -- Phase 4: Dynamic User-Defined Field (UDF)
        PRIMARY KEY (DocEntry, LineNum)
    );
    """,
    """
    -- ORTT: Currency Exchange Rates Matrix
    CREATE TABLE ORTT (
        RateDate DATE NOT NULL,
        Currency NVARCHAR(3) NOT NULL,
        Rate NUMERIC(19,6) NOT NULL,
        DataSource VARCHAR(1) NOT NULL,            -- Varchar(1) matching SAP specification
        UserSign INT NOT NULL,
        PRIMARY KEY (RateDate, Currency)
    );
    """
]

print("[*] Generating physical production tables (OCRD, ORDR, RDR1, ORTT)...")
with engine.begin() as conn:
    for ddl in ddl_statements:
        conn.execute(text(ddl))

# 5. Seed Authentic Data Records Aligned to Multi-Currency & UDF Specifications
print("[*] Seeding production transactional records...")
seed_data = [
    # Business Partners Master Data
    "INSERT INTO OCRD (CardCode, CardName, GroupCode, Balance, Currency) VALUES ('C10001', 'ACME Corp Enterprise', 100, 15450.000000, 'USD');",
    "INSERT INTO OCRD (CardCode, CardName, GroupCode, Balance, Currency) VALUES ('C10002', 'Beta Retail Distribution', 101, 0.000000, '##');",
    
    # Sales Order Header
    "INSERT INTO ORDR (DocNum, DocDate, CardCode, DocStatus, DocTotal, DocCur, DocRate, DocTotalFC) VALUES (50001, '2026-03-15', 'C10001', 'O', 1500.000000, 'USD', 1.000000, 1500.000000);",
    "INSERT INTO ORDR (DocNum, DocDate, CardCode, DocStatus, DocTotal, DocCur, DocRate, DocTotalFC) VALUES (50002, '2026-03-16', 'C10002', 'O', 800.000000, 'EUR', 1.080000, 740.740000);"
]

# Set options explicitly within the execution block for computed columns safety
print("[*] Processing RDR1 Lines & ORTT Rates Matrix rows...")
with engine.connect() as conn:
    with conn.begin():
        # Enforce target environment flags for computed column operations
        conn.execute(text("SET ANSI_NULLS ON;"))
        conn.execute(text("SET QUOTED_IDENTIFIER ON;"))
        
        # Base Seed Group Execution
        for query in seed_data:
            conn.execute(text(query))
            
        # Sales Order Lines (Seeding U_PortOfOrigin)
        conn.execute(text("INSERT INTO RDR1 (DocEntry, LineNum, ItemCode, Quantity, Price, TotalFrgn, U_PortOfOrigin) VALUES (1, 0, 'A00001', 2.000000, 500.000000, 925.930000, N'China');"))
        conn.execute(text("INSERT INTO RDR1 (DocEntry, LineNum, ItemCode, Quantity, Price, TotalFrgn, U_PortOfOrigin) VALUES (1, 1, 'B00002', 5.000000, 100.000000, 462.960000, N'China');"))
        conn.execute(text("INSERT INTO RDR1 (DocEntry, LineNum, ItemCode, Quantity, Price, TotalFrgn, U_PortOfOrigin) VALUES (2, 0, 'C00003', 1.000000, 800.000000, 740.740000, N'Thailand');"))
        
        # Exchange Rates Matrix Seed Values
        conn.execute(text("INSERT INTO ORTT (RateDate, Currency, Rate, DataSource, UserSign) VALUES ('2026-03-16', 'EUR', 1.135500, 'A', 1);"))
        conn.execute(text("INSERT INTO ORTT (RateDate, Currency, Rate, DataSource, UserSign) VALUES ('2026-03-16', 'USD', 1.000000, 'A', 1);"))
        conn.execute(text("INSERT INTO ORTT (RateDate, Currency, Rate, DataSource, UserSign) VALUES ('2026-03-16', 'GBP', 1.312300, 'A', 1);"))

print("[V] Real-world SAP B1 Schema Sandbox configured successfully.")
