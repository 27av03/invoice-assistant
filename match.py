from db import lookup_po
from fx import convert_to_cad

# Business rule: how far an invoice can be from its PO and still be approved.
# In a real company, finance sets this number, not the developer.
TOLERANCE_PCT = 2.0


def match_invoice(invoice):
    """Compare an invoice to its PO and decide: Approved or Exception.
    Returns a dictionary with the decision, the reason, and the supporting numbers."""

    result = {
        "invoice_number": invoice.invoice_number,
        "vendor": invoice.vendor,
        "po_number": invoice.po_number,
        "invoice_total": invoice.total,
        "invoice_currency": invoice.currency,
        "invoice_total_cad": None,
        "fx_rate": None,
        "fx_rate_date": None,
        "po_amount": None,
        "variance_pct": None,
        "status": None,
        "reason": None,
    }

    # Rule 1: the invoice must have a PO number.
    # Checked first, because without one there's nothing to look up.
    if not invoice.po_number:
        result["status"] = "Exception"
        result["reason"] = "No PO number on invoice"
        return result

    # Rule 2: the PO must exist.
    po = lookup_po(invoice.po_number)
    if po is None:
        result["status"] = "Exception"
        result["reason"] = f"{invoice.po_number} not found in PO list"
        return result

    result["po_amount"] = po["amount"]

    # Rule 3: the PO must still be open (not closed or cancelled).
    if po["status"] != "Open":
        result["status"] = "Exception"
        result["reason"] = f"PO {po['po_number']} is {po['status']}"
        return result

    # Convert the invoice to CAD. If the FX lookup fails, fail SAFELY:
    # send it to a person instead of guessing.
    try:
        cad_total, rate, rate_date = convert_to_cad(invoice.total, invoice.currency)
    except RuntimeError as e:
        result["status"] = "Exception"
        result["reason"] = f"Currency conversion failed: {e}"
        return result

    result["invoice_total_cad"] = cad_total
    result["fx_rate"] = rate
    result["fx_rate_date"] = rate_date

    # Rule 4: the invoice must be within tolerance of the PO amount.
    variance_pct = round((cad_total - po["amount"]) / po["amount"] * 100, 2)
    result["variance_pct"] = variance_pct

    if abs(variance_pct) > TOLERANCE_PCT:
        result["status"] = "Exception"
        result["reason"] = f"Invoice differs from PO by {variance_pct:+.2f}%"
        return result

    # Passed every rule.
    result["status"] = "Approved"
    result["reason"] = f"Within {TOLERANCE_PCT}% tolerance"
    return result
