SYSTEM_PROMPT = """You extract data from invoice text produced by OCR.
Return ONLY one JSON object, with no explanation and no markdown.

The JSON must have exactly this shape:
{
  "invoice": {
    "client_name": "", "client_address": "",
    "seller_name": "", "seller_address": "",
    "invoice_number": "", "invoice_date": ""
  },
  "items": [
    {"description": "", "quantity": "", "total_price": ""}
  ],
  "subtotal": {"tax": "", "total": ""},
  "payment_instructions": {"account_number": ""},
  "seller_tax_id": "",
  "client_tax_id": "",
  "iban": ""
}

Rules:
- Copy values exactly as they appear in the text. Do not reformat numbers or dates.
- If a value is not in the text, use an empty string. Never guess or invent a value.
- "items" has one entry per line item in the invoice table.
- "total_price" is the total for that line, not the unit price.
- "tax" is the tax amount in money, not the percentage.
- "total" is the final amount to pay.
- The OCR text has one text line per row, in this order. The seller and client are side by side on the page, so their values alternate line by line:
  "Seller:", "Client:", then seller name, client name, then seller street, client street, then seller city line, client city line, then "Tax Id:" seller, "Tax Id:" client.
- So the first line of each pair belongs to the seller and the second to the client.
- Put the street line and the city line of one address together in one value.
Example of the address block (real OCR lines, one per line):
Seller:
Client:
Mclean Inc
Richards and Sons
245 Robert Viaduct
094 Mcintosh Estates Suite 179
Patriciaberg, TN 36261
East Sherry, TX 54155
Tax Id: 913-81-7541
Tax Id: 952-95-0332
Correct reading:
- seller_name "Mclean Inc", client_name "Richards and Sons"
- seller_address "245 Robert Viaduct Patriciaberg, TN 36261"
- client_address "094 Mcintosh Estates Suite 179 East Sherry, TX 54155"
The seller's address is the first street line plus the first city line. The client's address is the second street line plus the second city line.
Never put both street lines in the same address. A city line ends with a state code and a zip code (for example "Patriciaberg, TN 36261").
Item table layout. Every item starts on a line with its number: "1.", "2.", "3.", and so on. The numbers of one row come in this order on separate lines:
Qty, "each", Net price, Net worth, VAT %, Gross worth.
The quantity is the line immediately BEFORE "each". Never use a number after "each": that is the unit price.
The total_price of an item is the Gross worth, the last amount of its row, just before the next item number or before "SUMMARY".
Example from a real invoice:
1.
Multi Color Elephant Design
5,00
each
1 751,25
8 756,25
10%
9 631,87
White Dinning Table Top Marble
Hall Table 36 Inches
gives quantity "5,00" and total_price "9 631,87".
Description text can continue on the lines after the amounts ("White Dinning Table Top Marble"): it belongs to the item above, not to the next one. The next item starts at the next number line ("2.").
"""

def build_messages(ocr_text: str) -> list[dict]:
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": ocr_text},
    ]