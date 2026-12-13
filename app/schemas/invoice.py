from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from app.data.normalize import parse_money

class Item(BaseModel):
    model_config = ConfigDict(extra="ignore")

    description: str = ""
    quantity: str = ""
    total_price: str = ""

    def qty(self) -> Decimal | None:
        return parse_money(self.quantity)

    def total(self) -> Decimal | None:
        return parse_money(self.total_price)

class InvoiceHeader(BaseModel):
    model_config = ConfigDict(extra="ignore")

    client_name: str
    client_address: str
    seller_name: str
    seller_address: str
    invoice_number: str
    invoice_date: str
    due_date: str = ""

class Subtotal(BaseModel):
    model_config = ConfigDict(extra="ignore")

    tax: str
    total: str
    discount: str = ""

    def tax_amount(self) -> Decimal | None:
        return parse_money(self.tax)

    def total_amount(self) -> Decimal | None:
        return parse_money(self.total)

class PaymentInstructions(BaseModel):
    model_config = ConfigDict(extra="ignore")

    due_date: str = ""
    bank_name: str = ""
    account_number: str = ""
    payment_method: str = ""

class Invoice(BaseModel):
    model_config = ConfigDict(extra="ignore")

    invoice: InvoiceHeader
    items: list[Item] = Field(default_factory=list)
    subtotal: Subtotal
    payment_instructions: PaymentInstructions = Field(default_factory=PaymentInstructions)

    # extra fields the model may extract but labels rarely contain
    seller_tax_id: str = ""
    client_tax_id: str = ""
    iban: str = ""

    # set by the validator in step 1.4, never by the LLM
    needs_review: bool = False
    flags: list[str] = Field(default_factory=list)