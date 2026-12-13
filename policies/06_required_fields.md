# Required Invoice Fields

## RF-1.1 Mandatory fields
Every invoice must show: the seller name and address, the client name and address, the invoice number, the invoice date, the tax amount and the total amount.

## RF-1.2 Incomplete invoices
An invoice missing any mandatory field must be returned to the vendor and must not be approved.

## RF-1.3 Optional fields
The due date, bank name, account number and tax identifiers are optional. When present, they are checked against the vendor record.

## RF-1.4 Unreadable values
If an amount on the invoice cannot be read, the invoice must be sent for review with the flag amount_not_readable.