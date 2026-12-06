# Invoice Assistant

An AI-assisted invoice-to-PO matching workflow, built in Python with LangChain, SQL, a live exchange-rate API, an MCP server, and RAG.

It reads vendor invoices in different formats, matches them to purchase orders, decides whether to approve or flag each one with a specific reason, logs every decision for audit, and lets an AI agent answer plain-English questions about invoices and AP policy.

I built this to learn LangChain, MCP, and RAG hands-on, applied to a real finance process (the "match" step in procure-to-pay). I also built a simpler version of the same workflow in Workato.

> All vendors, invoices, POs, and policies in this repo are fictional sample data.

## How it works

```mermaid
flowchart LR
    A["Invoice files<br/>(different formats)"] --> B["LangChain + Claude<br/>structured output"]
    B --> C{"Already<br/>processed?"}
    C -- "Yes" --> L[("Audit log<br/>SQLite")]
    C -- "No" --> D[("Purchase orders<br/>SQLite")]
    D --> E["Exchange-rate API<br/>(convert to CAD)"]
    E --> F["Business rules<br/>PO exists, open, within 2%"]
    F --> L
    P["AP policy<br/>document"] --> V[("ChromaDB<br/>vector store")]
    L --> M["MCP server<br/>read-only tools"]
    D --> M
    V --> M
    M --> G["LangChain agent<br/>answers questions"]
```

1. **Extract (IDP):** LangChain with structured output turns each invoice into exact fields: invoice number, vendor, PO number, total, currency.
2. **Duplicate check:** invoices already in the audit log are skipped.
3. **Look up the PO** in SQLite (a stand-in for the ERP), with normalized, parameterized queries.
4. **Convert currency** to CAD with a live exchange-rate API, recording the rate and its date.
5. **Apply rules:** the invoice must have a PO, the PO must exist and be open, and the invoice must be within 2% of the PO amount.
6. **Log** every decision with a UTC timestamp, the rate used, the variance, and a specific reason.
7. **MCP server** exposes read-only tools: look up a PO, look up an invoice decision, list the exception queue, and search the AP policy.
8. **Agent:** a LangChain agent uses those tools to answer questions like "INV-7788 was flagged. What should AP do next?", combining invoice data with policy rules.

## Key design decisions

- **The AI extracts; rules decide.** The LLM only reads invoices and answers questions. The approve-or-flag decision is plain Python, so it's consistent, explainable, and auditable.
- **Read-only tools.** The agent can look things up but has no tool to approve, pay, or change anything. Limiting what it *can* do is stronger than telling it what it shouldn't.
- **Fail safely.** If anything goes wrong, such as the exchange-rate API being down, the invoice becomes an exception for a person to review, never an approval.
- **Audit trail.** Every decision records what was decided, when, the exchange rate and date used, and why.
- **Duplicate protection.** Checked by invoice number, with a `UNIQUE` constraint in the database as a backup, since paying an invoice twice is a common AP error.
- **Normalization.** PO and invoice numbers are trimmed and uppercased before matching, so `" po-1001 "` matches `PO-1001`.
- **RAG with a relevance cutoff.** Retrieval returns the top 3 policy sections, and anything below a relevance threshold is dropped, so the agent says "the policy doesn't cover this" instead of stretching an unrelated rule.

## Tech stack

Python · LangChain · Claude (Anthropic API) · Pydantic · SQLite · `requests` (Frankfurter exchange-rate API) · MCP Python SDK · `langchain-mcp-adapters` · ChromaDB

## Project structure

| File | What it does |
| --- | --- |
| `extract.py` | LangChain structured output: invoice text to clean fields |
| `db.py` | PO lookups with normalized, parameterized SQL |
| `fx.py` | Exchange-rate API calls with timeout, error handling, and caching |
| `match.py` | Business rules: approve or flag, with a reason |
| `audit_log.py` | Audit log table and duplicate check |
| `mcp_server.py` | MCP server with read-only tools, including policy search |
| `policy_search.py` | ChromaDB search over the AP policy |
| `build_policy_index.py` | Splits the policy into sections and loads them into ChromaDB |
| `step3_setup_db.py` | Creates the database and sample purchase orders |
| `step6_run.py` / `step6_report.py` | Runs the workflow with logging / SQL summary and exception queue |
| `step7_test_client.py` | Tests the MCP server directly |
| `step9_agent.py` | The agent, using invoice and policy tools |
| `invoices/`, `policies/` | Fictional sample invoices and AP policy |

## Running it

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Add your Anthropic API key to a .env file:
# ANTHROPIC_API_KEY=your-key-here

python3 step3_setup_db.py        # create sample POs
python3 build_policy_index.py    # load the AP policy into ChromaDB
python3 step6_run.py             # process invoices and log results
python3 step6_report.py          # summary and exception queue
python3 step9_agent.py           # ask the agent questions
```

## Sample results

| Invoice | Result | Reason |
| --- | --- | --- |
| INV-5001 | Approved | Within 2% tolerance |
| INV-7788 | Exception | Invoice differs from PO by +5.00% |
| INV-3310 | Exception | 5,110 USD = 7,296.06 CAD at 1.4278; +4.23% vs. PO |
| INV-2290 | Exception | PO-1099 not found in PO list |
| INV-0421 | Exception | No PO number on invoice |

Asked *"INV-7788 was flagged. What should AP do next?"*, the agent looks up the invoice and PO, searches the policy, and answers that a 2–10% variance needs AP Manager review after confirming the difference with the requester, citing the policy section. Asked to approve an invoice, it refuses, since no approval tool exists.

## Problems I ran into

- **Unsupported model setting:** the model didn't allow changing `temperature`, so consistency comes from structured output and deterministic rules instead.
- **Structured output method:** the default method wasn't supported by the model; switched to `method="json_schema"`.
- **Network certificate error:** diagnosed as a network issue rather than disabling SSL verification.
- **Breaking library change:** MCP's Python SDK released v2, which renamed a core class; pinned to v1 and recorded versions in `requirements.txt`.
- **Tool design limits the agent:** the exception queue tool originally didn't return converted amounts, so the agent couldn't fully explain a USD invoice. Adding the fields fixed it.
- **Imperfect retrieval:** the right policy section sometimes ranked second, so the search returns the top 3 and the agent picks the relevant one.

## What I'd do next

- Replace SQLite with ERP APIs (for example Oracle or NetSuite), and the public FX API with the company's official rate table.
- Send exceptions to Slack for a reviewer to approve or reject (human-in-the-loop).
- Line-item three-way matching against goods receipts, not just invoice totals.
- Vendor name normalization and mismatch checks.
- Store money as `Decimal` instead of `float`.
- Authentication and role-based access on the MCP server, so the agent only sees what the user is allowed to see.