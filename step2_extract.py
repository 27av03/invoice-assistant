from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
from pydantic import BaseModel, Field
from langchain_anthropic import ChatAnthropic
from langchain_core.prompts import ChatPromptTemplate

load_dotenv()


# 1. The template the AI must fill in.
#    Each field has a type (str, float) and a description that tells the AI
#    exactly what we mean. Clear descriptions = more accurate extraction.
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


# 2. The prompt template. The system message sets the AI's role and rules.
#    {invoice_text} is the blank that gets filled in for each invoice.
prompt = ChatPromptTemplate.from_messages([
    (
        "system",
        "You extract data from vendor invoices for an accounts payable team. "
        "Only use information that appears in the invoice. "
        "Never guess or invent a PO number.",
    ),
    ("human", "Extract the fields from this invoice:\n\n{invoice_text}"),
])

# 3. The model, told to return data that matches our Invoice template.
llm = ChatAnthropic(model="claude-sonnet-5-5")
structured_llm = llm.with_structured_output(Invoice, method="json_schema")

# 4. The chain: fill in the prompt, then send it to the model.
extractor = prompt | structured_llm

# 5. Run it on every invoice in the folder.
for path in sorted(Path("invoices").glob("*.txt")):
    invoice_text = path.read_text()
    invoice = extractor.invoke({"invoice_text": invoice_text})
    print(f"\n{path.name}")
    print(invoice.model_dump())
