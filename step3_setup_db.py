import sqlite3

# Connect to the database file. If it doesn't exist yet, SQLite creates it.
conn = sqlite3.connect("finance.db")
cur = conn.cursor()

# Create the purchase orders table.
# po_number is the PRIMARY KEY, so every PO number must be unique.
cur.execute("""
    CREATE TABLE IF NOT EXISTS purchase_orders (
        po_number   TEXT PRIMARY KEY,
        vendor      TEXT NOT NULL,
        amount      REAL NOT NULL,
        currency    TEXT NOT NULL DEFAULT 'CAD',
        status      TEXT NOT NULL DEFAULT 'Open'
    )
""")

# Sample POs (fictional vendors). All POs are approved in CAD.
pos = [
    ("PO-1001", "Northwind Office Supply", 2500.00, "CAD", "Open"),
    ("PO-1002", "Maple Cloud Services",    6000.00, "CAD", "Open"),
    ("PO-1003", "Lakeshore IT Hardware",   7000.00, "CAD", "Open"),
]

# INSERT OR REPLACE = running this script twice won't create duplicates.
# The ? placeholders keep the values separate from the SQL (prevents SQL injection).
cur.executemany(
    "INSERT OR REPLACE INTO purchase_orders VALUES (?, ?, ?, ?, ?)",
    pos,
)

conn.commit()  # save the changes

# Print what's in the table, to confirm it worked.
for row in cur.execute("SELECT * FROM purchase_orders ORDER BY po_number"):
    print(row)

conn.close()
