from __future__ import annotations

EXPECTED_BRONZE_COLUMNS = {
    "orders": {
        "OrderID", "CustomerID", "OrderDate", "ExpectedDeliveryDate", "LastEditedWhen"
    },
    "order_lines": {
        "OrderLineID", "OrderID", "StockItemID", "Quantity", "UnitPrice", "LastEditedWhen"
    },
    "invoices": {"InvoiceID", "CustomerID", "OrderID", "InvoiceDate", "LastEditedWhen"},
    "invoice_lines": {
        "InvoiceLineID", "InvoiceID", "StockItemID", "Quantity", "UnitPrice", "LastEditedWhen"
    },
    "customers": {"CustomerID", "CustomerName", "CustomerCategoryID", "LastEditedWhen"},
    "stock_items": {"StockItemID", "StockItemName", "UnitPrice", "LastEditedWhen"},
}

AUDIT_COLUMNS = [
    "project", "run_id", "pipeline", "table_name", "batch_id", "status",
    "input_rows", "accepted_rows", "rejected_rows", "rejected_pct",
    "started_at", "completed_at", "failed_at", "error_summary",
]

