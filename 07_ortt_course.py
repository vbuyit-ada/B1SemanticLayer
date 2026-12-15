#!/usr/bin/env python3
"""Days 46-60 course: ORTT exchange-rate foundations.

Lesson 46 is a read-only audit. Inspect this file before running it. It issues
SELECT statements only; it does not create tables, insert rows, or call Ollama.

Course sequence:
- Days 46-48: ORTT schema, composite key, and rate direction.
- Days 49-51: effective dates, currency configuration, and source provenance.
- Days 52-54: idempotent ingestion and transaction boundaries.
- Days 55-57: document-rate reconciliation and data-quality rules.
- Days 58-60: operational validation, failure handling, and observability.

The sample snapshot is dated 2026-09-30. An ORTT rate is applicable to a
business document only when its RateDate is on or before the document date.
"""

from datetime import date
from decimal import Decimal
from urllib.parse import quote_plus

from sqlalchemy import create_engine, text

from db_config import get_db_password


SAMPLE_RATE_DATE = date(2026, 9, 30)
EXPECTED_COLUMNS = {
    "RateDate": ("date", None, None, None),
    "Currency": ("nvarchar", 3, None, None),
    "Rate": ("numeric", None, 19, 6),
    "DataSource": ("varchar", 1, None, None),
    "UserSign": ("int", None, None, None),
}


def build_engine():
    connection_string = (
        "DRIVER={ODBC Driver 18 for SQL Server};"
        "SERVER=127.0.0.1,1431;"
        "DATABASE=ERPSandbox;"
        "UID=sa;"
        f"PWD={get_db_password()};"
        "Encrypt=yes;"
        "TrustServerCertificate=yes;"
    )
    return create_engine(
        f"mssql+pyodbc:///?odbc_connect={quote_plus(connection_string)}"
    )


def inspect_schema(connection) -> None:
    rows = connection.execute(
        text(
            """
            SELECT COLUMN_NAME, DATA_TYPE, CHARACTER_MAXIMUM_LENGTH,
                   NUMERIC_PRECISION, NUMERIC_SCALE, IS_NULLABLE
            FROM INFORMATION_SCHEMA.COLUMNS
            WHERE TABLE_SCHEMA = 'dbo' AND TABLE_NAME = 'ORTT'
            ORDER BY ORDINAL_POSITION;
            """
        )
    ).fetchall()

    actual = {
        row[0]: (row[1].lower(), row[2], row[3], row[4])
        for row in rows
    }
    if not actual:
        raise RuntimeError("dbo.ORTT was not found. No changes were made.")

    print("ORTT columns:")
    for row in rows:
        print(
            f"  {row[0]}: {row[1]}"
            f" (length={row[2]}, precision={row[3]}, scale={row[4]}, nullable={row[5]})"
        )

    missing = EXPECTED_COLUMNS.keys() - actual.keys()
    unexpected = actual.keys() - EXPECTED_COLUMNS.keys()
    mismatched = {
        name: (EXPECTED_COLUMNS[name], actual[name])
        for name in EXPECTED_COLUMNS.keys() & actual.keys()
        if any(
            expected is not None and expected != found
            for expected, found in zip(EXPECTED_COLUMNS[name], actual[name])
        )
    }
    if missing or unexpected or mismatched:
        raise RuntimeError(
            "ORTT differs from the expected ERPRef schema: "
            f"missing={sorted(missing)}, unexpected={sorted(unexpected)}, "
            f"mismatched={mismatched}"
        )

    print("Schema check: column names and declared types match the lesson baseline.")

    index_rows = connection.execute(
        text(
            """
            SELECT i.name, i.is_primary_key, c.name, ic.key_ordinal
            FROM sys.indexes AS i
            JOIN sys.index_columns AS ic
              ON ic.object_id = i.object_id AND ic.index_id = i.index_id
            JOIN sys.columns AS c
              ON c.object_id = ic.object_id AND c.column_id = ic.column_id
            WHERE i.object_id = OBJECT_ID(N'dbo.ORTT')
              AND i.index_id > 0
              AND ic.key_ordinal > 0
            ORDER BY i.name, ic.key_ordinal;
            """
        )
    ).fetchall()
    print("ORTT index key columns:")
    for row in index_rows:
        print(f"  {row[0]} (primary_key={bool(row[1])}): {row[2]} [{row[3]}]")


def inspect_sample_rates(connection) -> None:
    rows = connection.execute(
        text(
            """
            SELECT RateDate, Currency, Rate, DataSource, UserSign
            FROM dbo.ORTT
            WHERE RateDate = :rate_date AND Currency IN ('USD', 'EUR')
            ORDER BY Currency;
            """
        ),
        {"rate_date": SAMPLE_RATE_DATE},
    ).fetchall()

    print(f"Sample rates for {SAMPLE_RATE_DATE}:")
    if not rows:
        print("  No USD/EUR sample rows found for this date.")
        return

    for row in rows:
        print(
            f"  Currency={row[1]}, Rate={row[2]}, DataSource={row[3]}, "
            f"UserSign={row[4]}"
        )

    eur_rate = next((row[2] for row in rows if row[1] == "EUR"), None)
    if eur_rate is not None:
        expected_eur_rate = Decimal("1.1355")
        print(
            "  EUR ECB sample check: "
            f"{'PASS' if eur_rate == expected_eur_rate else 'REVIEW'} "
            f"(expected {expected_eur_rate})"
        )


def inspect_document_effective_rates(connection) -> None:
    rows = connection.execute(
        text(
            """
            SELECT o.DocEntry, o.DocDate, o.DocCur, o.DocRate,
                   o.DocTotal / NULLIF(o.DocTotalFC, 0) AS ImpliedDocRate,
                   effective.RateDate AS OrttRateDate,
                   effective.Rate AS OrttRate
            FROM dbo.ORDR AS o
            OUTER APPLY (
                SELECT TOP (1) r.RateDate, r.Rate
                FROM dbo.ORTT AS r
                WHERE r.Currency = o.DocCur
                  AND r.RateDate <= o.DocDate
                ORDER BY r.RateDate DESC
            ) AS effective
            WHERE o.DocCur IN ('USD', 'EUR')
            ORDER BY o.DocDate, o.DocEntry;
            """
        )
    ).fetchall()

    print("Order rate audit (latest ORTT rate on/before DocDate):")
    if not rows:
        print("  No USD/EUR orders found.")
        return

    for row in rows:
        doc_entry, doc_date, currency, doc_rate, implied_rate, rate_date, ortt_rate = row
        if rate_date is None:
            effective_rate = "no effective ORTT rate"
        else:
            effective_rate = f"ORTT[{rate_date}]={ortt_rate}"
        print(
            f"  DocEntry={doc_entry}, DocDate={doc_date}, Currency={currency}, "
            f"DocRate={doc_rate}, DocTotal/DocTotalFC={implied_rate}, "
            f"{effective_rate}"
        )

        if doc_rate is not None and implied_rate is not None:
            if abs(Decimal(str(doc_rate)) - Decimal(str(implied_rate))) > Decimal("0.000001"):
                print("    REVIEW: document rate and amount-derived rate differ.")


def main() -> None:
    engine = build_engine()
    try:
        with engine.connect() as connection:
            inspect_schema(connection)
            inspect_sample_rates(connection)
            inspect_document_effective_rates(connection)
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
