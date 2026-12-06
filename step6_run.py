from pathlib import Path

from extract import extract_invoice
from match import match_invoice
from audit_log import init_log_table, already_processed, log_result

init_log_table()

for path in sorted(Path("invoices").glob("*.txt")):
    invoice = extract_invoice(path.read_text())

    # Duplicate check: never process the same invoice twice.
    previous = already_processed(invoice.invoice_number)
    if previous:
        status, when = previous
        print(f"{path.name}: SKIPPED - {invoice.invoice_number} already processed "
              f"({status}, {when})")
        continue

    result = match_invoice(invoice)
    log_result(result, path.name)
    print(f"{path.name}: {result['status']} - {result['reason']} (logged)")
