import sqlite3
from datetime import datetime, timezone
from pathlib import Path

# Always use the finance.db that sits next to this file,
# no matter which folder the program is started from.
DB_PATH = str(Path(__file__).parent / "finance.db")


def init_log_table():
    """Create the results table if it doesn't exist yet."""
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS invoice_results (
            id                 INTEGER PRIMARY KEY AUTOINCREMENT,
            processed_at       TEXT NOT NULL,
            source_file        TEXT,
            invoice_number     TEXT NOT NULL UNIQUE,  -- the database blocks duplicates
            vendor             TEXT,
            po_number          TEXT,
            invoice_total      REAL,
            invoice_currency   TEXT,
            invoice_total_cad  REAL,
            fx_rate            REAL,
            fx_rate_date       TEXT,
            po_amount          REAL,
            variance_pct       REAL,
            status             TEXT NOT NULL,
            reason             TEXT
        )
    """)
    conn.commit()
    conn.close()


def already_processed(invoice_number):
    """Check whether this invoice has already been logged."""
    conn = sqlite3.connect(DB_PATH)
    row = conn.execute(
        "SELECT status, processed_at FROM invoice_results WHERE invoice_number = ?",
        (invoice_number.strip().upper(),),
    ).fetchone()
    conn.close()
    return row  # None if not processed yet


def log_result(result, source_file):
    """Save one decision to the audit log, with a UTC timestamp."""
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        """
        INSERT INTO invoice_results (
            processed_at, source_file, invoice_number, vendor, po_number,
            invoice_total, invoice_currency, invoice_total_cad,
            fx_rate, fx_rate_date, po_amount, variance_pct, status, reason
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            datetime.now(timezone.utc).isoformat(timespec="seconds"),
            source_file,
            result["invoice_number"].strip().upper(),
            result["vendor"],
            result["po_number"],
            result["invoice_total"],
            result["invoice_currency"],
            result["invoice_total_cad"],
            result["fx_rate"],
            result["fx_rate_date"],
            result["po_amount"],
            result["variance_pct"],
            result["status"],
            result["reason"],
        ),
    )
    conn.commit()
    conn.close()
