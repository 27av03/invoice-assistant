import sqlite3

from mcp.server.fastmcp import FastMCP

from db import lookup_po, DB_PATH

from policy_search import search_policy

# Create the MCP server. The name is how AI clients will see it.
mcp = FastMCP("finance-tools")


@mcp.tool()
def get_purchase_order(po_number: str) -> dict:
    """Look up a purchase order by its PO number (for example, PO-1001).
    Returns the vendor, approved amount in CAD, currency, and status,
    or found=False if the PO doesn't exist."""
    po = lookup_po(po_number)
    if po is None:
        return {"found": False, "po_number": po_number}
    return {"found": True, **po}


@mcp.tool()
def get_exception_queue() -> list[dict]:
    """List invoices that were flagged as exceptions and need review by
    Accounts Payable, with the reason each one was flagged."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    rows = conn.execute("""
        SELECT invoice_number, vendor, po_number, invoice_total,
               invoice_currency, invoice_total_cad, fx_rate, po_amount,
               variance_pct, reason, processed_at
        FROM invoice_results
        WHERE status = 'Exception'
        ORDER BY processed_at
    """).fetchall()
    conn.close()
    return [dict(row) for row in rows]


@mcp.tool()
def get_invoice_result(invoice_number: str) -> dict:
    """Look up the decision for a specific invoice (for example, INV-3310):
    whether it was approved or flagged, why, and the numbers behind it."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    row = conn.execute(
        "SELECT * FROM invoice_results WHERE invoice_number = ?",
        (invoice_number.strip().upper(),),
    ).fetchone()
    conn.close()
    if row is None:
        return {"found": False, "invoice_number": invoice_number}
    return {"found": True, **dict(row)}


# Policy matches further away than this are treated as "not relevant".
# Real questions scored 0.5-0.8 in testing; off-topic ones scored ~1.9.
RELEVANCE_CUTOFF = 1.2

@mcp.tool()
def search_ap_policy(question: str) -> dict:
    """Search the company's Accounts Payable policy for the rules that apply.
    Use this for questions about what AP should do or who must approve:
    approval limits, price variance tolerance, invoices without a PO,
    PO not found, duplicates, foreign currency, vendor name mismatches,
    payment terms, and escalation. Returns the relevant policy sections."""
    matches = [
        m for m in search_policy(question, n_results=3)
        if m["distance"] < RELEVANCE_CUTOFF
    ]
    if not matches:
        return {
            "found": False,
            "message": "No relevant policy section found. The AP policy may not cover this question.",
        }
    return {"found": True, "sections": matches}

# Note: there's deliberately NO tool to approve, pay, or change anything.
# The AI can look things up, but it can't move money.

if __name__ == "__main__":
    mcp.run()  # runs over stdio by default
