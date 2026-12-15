#!/usr/bin/env python3
"""Create dbo.ORTT and seed a dated USD-local sample rate snapshot."""

from datetime import date
from decimal import Decimal
from urllib.parse import quote_plus

from sqlalchemy import create_engine, text

from db_config import get_db_password


RATE_DATE = date(2026, 9, 30)
ECB_EUR_USD_RATE = Decimal("1.1355")
ECB_SOURCE = "ECB reference 2026-09-30"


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


def ensure_ortt_table(connection) -> None:
    connection.execute(
        text(
            """
            IF OBJECT_ID(N'dbo.ORTT', N'U') IS NULL
            BEGIN
                CREATE TABLE dbo.ORTT (
                    RateDate DATE NOT NULL,
                    Currency NVARCHAR(3) NOT NULL,
                    Rate NUMERIC(19, 6) NOT NULL,
                    DataSource VARCHAR(1) NOT NULL,
                    UserSign INT NOT NULL,
                    CONSTRAINT PK_ORTT PRIMARY KEY CLUSTERED (Currency, RateDate)
                );

                CREATE NONCLUSTERED INDEX IX_ORTT_RateDate
                    ON dbo.ORTT (RateDate);
            END;
            """
        )
    )


def insert_rate_if_missing(connection, currency, rate, data_source, user_sign) -> None:
    connection.execute(
        text(
            """
            IF NOT EXISTS (
                SELECT 1 FROM dbo.ORTT
                WHERE RateDate = :rate_date AND Currency = :currency
            )
            BEGIN
                INSERT INTO dbo.ORTT
                    (RateDate, Currency, Rate, DataSource, UserSign)
                VALUES
                    (:rate_date, :currency, :rate, :data_source, :user_sign);
            END;
            """
        ),
        {
            "rate_date": RATE_DATE,
            "currency": currency,
            "rate": rate,
            "data_source": data_source,
            "user_sign": user_sign,
        },
    )


def main() -> None:
    engine = build_engine()
    try:
        with engine.begin() as connection:
            ensure_ortt_table(connection)
            insert_rate_if_missing(connection, "USD", Decimal("1.000000"), "M", 1)
            insert_rate_if_missing(connection, "EUR", ECB_EUR_USD_RATE, "M", 1)

        with engine.connect() as connection:
            rows = connection.execute(
                text(
                    """
                                        SELECT RateDate, Currency, Rate, DataSource, UserSign
                    FROM dbo.ORTT
                    WHERE RateDate = :rate_date
                                            AND Currency IN ('USD', 'EUR')
                                        ORDER BY Currency;
                    """
                ),
                {"rate_date": RATE_DATE},
            ).fetchall()

        print("ORTT sample rows for 2026-09-30:")
        for row in rows:
            print(row)
        print(f"EUR reference: {ECB_SOURCE}; {ECB_EUR_USD_RATE} USD per EUR.")
        print("Rate convention: Rate is USD per one unit of foreign currency.")
        print("DataSource M means Import; UserSign 1 is the sample user signature.")
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()