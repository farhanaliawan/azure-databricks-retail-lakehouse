IF OBJECT_ID('dbo.IngestionControl', 'U') IS NULL
BEGIN
  CREATE TABLE dbo.IngestionControl (
    source_schema sysname NOT NULL,
    source_table sysname NOT NULL,
    sink_path nvarchar(300) NOT NULL,
    primary_key sysname NOT NULL,
    watermark_column sysname NOT NULL,
    last_watermark datetime2(7) NOT NULL CONSTRAINT DF_IngestionControl_Watermark DEFAULT '1900-01-01',
    load_type varchar(20) NOT NULL CONSTRAINT CK_IngestionControl_LoadType CHECK (load_type IN ('full','incremental')),
    enabled bit NOT NULL CONSTRAINT DF_IngestionControl_Enabled DEFAULT 1,
    CONSTRAINT PK_IngestionControl PRIMARY KEY (source_schema, source_table)
  );
END;
GO

CREATE OR ALTER VIEW dbo.vw_Ingest_Customers AS
SELECT
  CustomerID,
  CustomerName,
  BillToCustomerID,
  CustomerCategoryID,
  BuyingGroupID,
  PrimaryContactPersonID,
  AlternateContactPersonID,
  DeliveryMethodID,
  DeliveryCityID,
  PostalCityID,
  CreditLimit,
  AccountOpenedDate,
  StandardDiscountPercentage,
  IsStatementSent,
  IsOnCreditHold,
  PaymentDays,
  PhoneNumber,
  FaxNumber,
  DeliveryRun,
  RunPosition,
  WebsiteURL,
  DeliveryAddressLine1,
  DeliveryAddressLine2,
  DeliveryPostalCode,
  PostalAddressLine1,
  PostalAddressLine2,
  PostalPostalCode,
  LastEditedBy,
  ValidFrom,
  ValidTo
FROM Sales.Customers;
GO

MERGE dbo.IngestionControl AS t
USING (VALUES
 ('Sales','Orders','orders','OrderID','LastEditedWhen'),
 ('Sales','OrderLines','order_lines','OrderLineID','LastEditedWhen'),
 ('Sales','Invoices','invoices','InvoiceID','LastEditedWhen'),
 ('Sales','InvoiceLines','invoice_lines','InvoiceLineID','LastEditedWhen'),
 ('dbo','vw_Ingest_Customers','customers','CustomerID','ValidFrom'),
 ('Warehouse','StockItems','stock_items','StockItemID','ValidFrom')
) AS s(source_schema,source_table,sink_path,primary_key,watermark_column)
ON t.source_schema=s.source_schema AND t.source_table=s.source_table
WHEN NOT MATCHED THEN INSERT(source_schema,source_table,sink_path,primary_key,watermark_column,load_type)
VALUES(s.source_schema,s.source_table,s.sink_path,s.primary_key,s.watermark_column,'incremental')
WHEN MATCHED THEN UPDATE SET
  sink_path = s.sink_path,
  primary_key = s.primary_key,
  watermark_column = s.watermark_column,
  load_type = 'incremental',
  enabled = 1;
GO

CREATE OR ALTER PROCEDURE dbo.AdvanceIngestionWatermark
  @source_schema sysname,
  @source_table sysname
AS
BEGIN
  SET NOCOUNT ON;
  DECLARE @watermark_column sysname, @sql nvarchar(max), @new_watermark datetime2(7);
  SELECT @watermark_column=watermark_column FROM dbo.IngestionControl WITH (UPDLOCK, HOLDLOCK)
   WHERE source_schema=@source_schema AND source_table=@source_table AND enabled=1;
  IF @watermark_column IS NULL THROW 50001, 'Unknown or disabled ingestion entity', 1;
  SET @sql=N'SELECT @result=MAX('+QUOTENAME(@watermark_column)+N') FROM '+QUOTENAME(@source_schema)+N'.'+QUOTENAME(@source_table)+N';';
  EXEC sp_executesql @sql, N'@result datetime2(7) OUTPUT', @result=@new_watermark OUTPUT;
  UPDATE dbo.IngestionControl SET last_watermark=CASE WHEN @new_watermark>last_watermark THEN @new_watermark ELSE last_watermark END
   WHERE source_schema=@source_schema AND source_table=@source_table;
END;
GO
