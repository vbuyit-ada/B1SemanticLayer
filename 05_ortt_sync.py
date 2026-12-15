#!/usr/bin/env python3
"""
Days 46-60: ORTT Exchange Rate Auto-Synchronizer Foundation

Goal:
- ensure the ERPSandbox contains an ORTT table
- seed baseline exchange rates for multi-currency document evaluation
- train the semantic engine with exchange-rate context
- validate the table and the dataset
"""

import os
from typing import Iterable

from sqlalchemy import create_engine, text

from db_config import get_db_password
from semantic_engine import NativeERPSemanticEngine


def build_default_connection_string() -> str:
    return (
        "DRIVER={ODBC Driver 18 for SQL Server};"
        "SERVER=127.0.0.1,1431;"
        "DATABASE=ERPSandbox;"
        "UID=sa;"
        f"PWD={get_db_password()};"
        "Encrypt=yes;"
        "TrustServerCertificate=yes;"
    )


def build_ortt_ddl() -> str:
    return """
    CREATE TABLE ORTT (
        RateDate DATE NOT NULL,
        CurrencyCode NVARCHAR(3) NOT NULL,
        RateToLocal NUMERIC(19,6) NOT NULL,
        RateSource NVARCHAR(50) NOT NULL DEFAULT 'Manual',
        IsCurrent BIT NOT NULL DEFAULT 1,
        CONSTRAINT PK_ORTT PRIMARY KEY (RateDate, CurrencyCode)
    );
    """.strip()


def get_engine():
    engine = create_engine(f"mssql+pyodbc:///?odbc_connect={build_default_connection_string()}")
    return engine


def ensure_ortt_table() -> bool:
    """Create ORTT if it does not exist."""
    engine = get_engine()
    with engine.begin() as conn:
        result = conn.execute(
            text(
                "SELECT 1 FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_NAME = 'ORTT' AND TABLE_TYPE = 'BASE TABLE';"
            )
        ).fetchone()

        if result is not None:
            print("[+] ORTT already exists; no schema change required.")
            return True

        print("[*] Creating missing ORTT table...")
        conn.execute(text(build_ortt_ddl()))
        return True


def seed_ortt_rates() -> None:
    """Seed a small, realistic exchange-rate matrix for local validation."""
    engine = get_engine()
    seed_rows = [
        ("2026-10-01", "USD", 1.000000, "Base", 1),
        ("2026-10-01", "EUR", 0.920000, "ECB", 1),
        ("2026-10-01", "GBP", 0.780000, "ECB", 1),
        ("2026-10-01", "JPY", 157.500000, "ECB", 1),
    ]

    with engine.begin() as conn:
        for rate_date, currency_code, rate_to_local, source, is_current in seed_rows:
            conn.execute(
                text(
                    """
                    IF NOT EXISTS (
                        SELECT 1 FROM ORTT
                        WHERE RateDate = :rate_date AND CurrencyCode = :currency_code
                    )
                    INSERT INTO ORTT (RateDate, CurrencyCode, RateToLocal, RateSource, IsCurrent)
                    VALUES (:rate_date, :currency_code, :rate_to_local, :rate_source, :is_current);
                    """
                ),
                {
                    "rate_date": rate_date,
                    "currency_code": currency_code,
                    "rate_to_local": rate_to_local,
                    "rate_source": source,
                    "is_current": is_current,
                },
            )

    print("[+] ORTT currency seed rows inserted.")


def validate_ortt_table() -> None:
    engine = get_engine()
    with engine.connect() as conn:
        data = conn.execute(
            text(
                "SELECT RateDate, CurrencyCode, RateToLocal, RateSource, IsCurrent FROM ORTT ORDER BY CurrencyCode;"
            )
        ).fetchall()

    print("[+] ORTT validation snapshot:")
    for row in data:
        print(row)


def load_ortt_context() -> None:
    se = NativeERPSemanticEngine()
    conn_str = build_default_connection_string()
    se.connect_db(conn_str)

    se.train_documentation(
        4,
        """Table ORTT stores exchange-rate snapshots.
- RateDate: the date the exchange rate was valid.
- CurrencyCode: the foreign currency code, e.g. USD, EUR, GBP.
- RateToLocal: the conversion rate from the foreign currency into the local base currency.
- RateSource: the source of the rate, such as ECB or Manual.
- IsCurrent: indicates whether the row is the current live rate for that currency.
"""
    )

    se.train_ddl("ORTT", build_ortt_ddl())

    se.train_golden_query(
        5,
        "What is the current rate for EUR against the local currency?",
        "SELECT TOP 1 t0.CurrencyCode, t0.RateToLocal, t0.RateDate FROM ORTT t0 WHERE t0.CurrencyCode = 'EUR' AND t0.IsCurrent = 1 ORDER BY t0.RateDate DESC;"
    )

    se.train_golden_query(
        6,
        "Show the active exchange-rate snapshot for all currencies.",
        "SELECT t0.CurrencyCode, t0.RateToLocal, t0.RateDate, t0.RateSource FROM ORTT t0 WHERE t0.IsCurrent = 1 ORDER BY t0.CurrencyCode;"
    )

    print("[+] ORTT semantic context has been loaded into ChromaDB.")


if __name__ == "__main__":
    ensure_ortt_table()
    seed_ortt_rates()
    validate_ortt_table()
    load_ortt_context()
