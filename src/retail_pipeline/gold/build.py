from __future__ import annotations

from pyspark.sql import SparkSession

from retail_pipeline.common.config import Settings
from retail_pipeline.gold.scd2 import apply_customer_scd2


def run(spark: SparkSession, settings: Settings) -> None:
    apply_customer_scd2(
        spark,
        spark.table(settings.table("silver", "customers")),
        settings.table("gold", "dim_customer"),
        ["CustomerName", "CustomerCategoryID"],
    )
    spark.sql(f"""
        CREATE OR REPLACE TABLE {settings.table('gold', 'fact_sales')} AS
        SELECT il.InvoiceLineID AS invoice_line_id, il.InvoiceID AS invoice_id,
               il.StockItemID AS stock_item_id, i.CustomerID AS customer_id,
               i.InvoiceDate AS invoice_date, il.Quantity AS quantity,
               il.UnitPrice AS unit_price,
               CAST(il.Quantity * il.UnitPrice AS DECIMAL(18,2)) AS revenue
        FROM {settings.table('silver', 'invoice_lines')} il
        JOIN {settings.table('silver', 'invoices')} i ON il.InvoiceID = i.InvoiceID
    """)
    spark.sql(f"""
        CREATE OR REPLACE TABLE {settings.table('gold', 'dim_date')} AS
        SELECT explode(sequence(to_date('2010-01-01'), to_date('2035-12-31'), interval 1 day)) AS date
    """)


if __name__ == "__main__":
    run(SparkSession.getActiveSession() or SparkSession.builder.getOrCreate(), Settings.from_env())

