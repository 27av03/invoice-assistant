from typing import Optional

from dotenv import load_dotenv
from pydantic import BaseModel, Field
from langchain_anthropic import ChatAnthropic
from langchain_core.prompts import ChatPromptTemplate

load_dotenv()


class Invoice(BaseModel):
    invoice_number: str = Field(description="The invoice number or ID, e.g. INV-5001")
    vendor: str = Field(description="The name of the company that sent the invoice")
    po_number: Optional[str] = Field(
        default=None,
        description="The purchase order number, e.g. PO-1001. Null if the invoice has no PO number.",
    )
    total: float = Field(
        description="The final total amount due, as a plain number with no symbols or commas"
    )
    currency: str = Field(
        description="Three-letter currency code, e.g. CAD or USD. Use CAD if none is stated."
    )


prompt = ChatPromptTemplate.from_messages([
    (
        "system",
        "You extract data from vendor invoices for an accounts payable team. "
        "Only use information that appears in the invoice. "
        "Never guess or invent a PO number.",
    ),
    ("human", "Extract the fields from this invoice:\n\n{invoice_text}"),
])

llm = ChatAnthropic(model="claude-sonnet-5-5")
extractor = prompt | llm.with_structured_output(Invoice, method="json_schema")


def extract_invoice(invoice_text):
    """Read an invoice's text and return an Invoice with clean fields."""
    return extractor.invoke({"invoice_text": invoice_text})
