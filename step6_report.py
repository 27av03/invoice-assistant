import sqlite3

conn = sqlite3.connect("finance.db")

print("Summary by status:")
for row in conn.execute("""
    SELECT status, COUNT(*) AS invoices, ROUND(SUM(invoice_total_cad), 2) AS total_cad
    FROM invoice_results
    GROUP BY status
"""):
    print(" ", row)

print("\nExceptions for AP to review:")
for row in conn.execute("""
    SELECT invoice_number, vendor, reason, processed_at
    FROM invoice_results
    WHERE status = 'Exception'
    ORDER BY processed_at
"""):
    print(" ", row)

conn.close()
