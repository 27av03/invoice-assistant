import sqlite3
from pathlib import Path

# Always use the finance.db that sits next to this file,
# no matter which folder the program is started from.
DB_PATH = str(Path(__file__).parent / "finance.db")


def lookup_po(po_number):
    """Find a purchase order by its number.
    Returns a dictionary with the PO's details, or None if it doesn't exist."""

    # Normalize the input: remove extra spaces and make it uppercase,
    # so " po-1001 " still matches "PO-1001".
    po_number = po_number.strip().upper()

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # lets us read columns by name
    row = conn.execute(
        "SELECT po_number, vendor, amount, currency, status "
        "FROM purchase_orders WHERE po_number = ?",
        (po_number,),  # parameterized: the value is passed separately
    ).fetchone()
    conn.close()

    return dict(row) if row else None


# This only runs if you run "python3 db.py" directly, so it's a quick test.
if __name__ == "__main__":
    print(lookup_po("PO-1001"))
    print(lookup_po(" po-1002 "))   # messy input, should still match
    print(lookup_po("PO-1099"))     # doesn't exist, should print None
