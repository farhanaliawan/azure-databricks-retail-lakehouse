/*
Incremental source-change demo for Project 1.

Purpose:
- Touch one existing row in each enabled ingestion entity so ADF watermark logic copies only the
  changed rows into a new ADLS batch.
- Make one clearly visible 2015 invoice-line revenue change so Power BI moves after refresh.
- Add one intentionally bad Sales.OrderLines record with negative UnitPrice so the Silver layer can
  quarantine it.

Run against the disposable Azure SQL WideWorldImporters copy only.
*/

SET XACT_ABORT ON;
BEGIN TRANSACTION;

DECLARE @demo_time datetime2(7) = SYSUTCDATETIME();
DECLARE @customer_id int = (SELECT MIN(CustomerID) FROM Sales.Customers);
DECLARE @order_id int = (SELECT MIN(OrderID) FROM Sales.Orders);
DECLARE @order_line_id int = (SELECT MIN(OrderLineID) FROM Sales.OrderLines);
DECLARE @invoice_id int = (SELECT MIN(InvoiceID) FROM Sales.Invoices);
DECLARE @invoice_line_id int = (SELECT MIN(InvoiceLineID) FROM Sales.InvoiceLines);
DECLARE @visible_invoice_line_id int = (
    SELECT TOP (1) il.InvoiceLineID
    FROM Sales.InvoiceLines il
    INNER JOIN Sales.Invoices i
        ON il.InvoiceID = i.InvoiceID
    WHERE i.InvoiceDate >= '20150101'
      AND i.InvoiceDate < '20160101'
    ORDER BY il.InvoiceLineID
);
DECLARE @stock_item_id int = (SELECT MIN(StockItemID) FROM Warehouse.StockItems);
DECLARE @person_id int = (SELECT MIN(PersonID) FROM Application.People WHERE IsEmployee = 1);
DECLARE @package_type_id int = (
    SELECT UnitPackageID
    FROM Warehouse.StockItems
    WHERE StockItemID = @stock_item_id
);

/* Customers and StockItems use temporal ValidFrom as their watermark in our control table.
   We update normal business columns; SQL Server updates ValidFrom automatically for the current row. */
UPDATE Sales.Customers
SET PhoneNumber = CONCAT('555-', RIGHT(CAST(DATEDIFF(second, '20000101', @demo_time) AS varchar(20)), 4)),
    LastEditedBy = @person_id
WHERE CustomerID = @customer_id;

UPDATE Warehouse.StockItems
SET UnitPrice = UnitPrice + 0.01,
    LastEditedBy = @person_id
WHERE StockItemID = @stock_item_id;

/* These tables use LastEditedWhen as their watermark. */
UPDATE Sales.Orders
SET LastEditedWhen = @demo_time,
    LastEditedBy = @person_id
WHERE OrderID = @order_id;

UPDATE Sales.OrderLines
SET Quantity = Quantity + 1,
    LastEditedWhen = @demo_time,
    LastEditedBy = @person_id
WHERE OrderLineID = @order_line_id;

UPDATE Sales.Invoices
SET LastEditedWhen = @demo_time,
    LastEditedBy = @person_id
WHERE InvoiceID = @invoice_id;

UPDATE Sales.InvoiceLines
SET UnitPrice = UnitPrice + 0.01,
    LastEditedWhen = @demo_time,
    LastEditedBy = @person_id
WHERE InvoiceLineID = @invoice_line_id;

/* Visible dashboard demo: this changes a complete-year (2015) invoice line enough that
   the Power BI revenue KPI and yearly/monthly charts can visibly change after refresh. */
UPDATE Sales.InvoiceLines
SET UnitPrice = UnitPrice + 1000.00,
    LastEditedWhen = @demo_time,
    LastEditedBy = @person_id
WHERE InvoiceLineID = @visible_invoice_line_id;

/* Bad record demo: ADF should land it, Bronze should preserve it, Silver should quarantine it. */
INSERT Sales.OrderLines(
    OrderID,
    StockItemID,
    Description,
    PackageTypeID,
    Quantity,
    UnitPrice,
    TaxRate,
    PickedQuantity,
    PickingCompletedWhen,
    LastEditedBy,
    LastEditedWhen
)
SELECT
    @order_id,
    @stock_item_id,
    'BAD DEMO ROW',
    @package_type_id,
    1,
    -1.00,
    TaxRate,
    0,
    NULL,
    @person_id,
    @demo_time
FROM Warehouse.StockItems
WHERE StockItemID = @stock_item_id;

COMMIT;

SELECT
    'Demo source changes created' AS status,
    @demo_time AS demo_watermark_time,
    @customer_id AS changed_customer_id,
    @order_id AS changed_order_id,
    @order_line_id AS changed_order_line_id,
    @invoice_id AS changed_invoice_id,
    @invoice_line_id AS changed_invoice_line_id,
    @visible_invoice_line_id AS visible_dashboard_invoice_line_id,
    @stock_item_id AS changed_stock_item_id;
