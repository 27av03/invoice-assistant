from pathlib import Path

from extract import extract_invoice
from match import match_invoice

for path in sorted(Path("invoices").glob("*.txt")):
    invoice = extract_invoice(path.read_text())   # AI reads the invoice
    result = match_invoice(invoice)               # rules decide

    print(f"\n{path.name}: {result['status']} - {result['reason']}")
    if result["invoice_total_cad"] is not None:
        print(
            f"  Invoice: {result['invoice_total']:,.2f} {result['invoice_currency']}"
            f" = {result['invoice_total_cad']:,.2f} CAD"
            f" | PO: {result['po_amount']:,.2f} CAD"
            f" | Variance: {result['variance_pct']:+.2f}%"
        )
