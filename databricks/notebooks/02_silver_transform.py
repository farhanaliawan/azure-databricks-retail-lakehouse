# Databricks notebook source
# 02_silver_transform
#
# Purpose:
#   Read the current Bronze batch, validate/deduplicate rows, quarantine bad rows,
#   and upsert good rows into Silver Delta tables.

from delta.tables import DeltaTable
from pyspark.sql import functions as F
from pyspark.sql.window import Window


dbutils.widgets.text("batch_id", "")
batch_id = dbutils.widgets.get("batch_id").strip()

if not batch_id:
    raise ValueError("batch_id is required. Example: batch_005")

print(f"Running Silver transform for batch_id = {batch_id}")

tables = {
    "customers": {
        "key": "CustomerID",
        "watermark": "ValidFrom",
        "rules": ["CustomerID IS NOT NULL"],
    },
    "orders": {
        "key": "OrderID",
        "watermark": "LastEditedWhen",
        "rules": ["OrderID IS NOT NULL", "CustomerID IS NOT NULL"],
    },
    "order_lines": {
        "key": "OrderLineID",
        "watermark": "LastEditedWhen",
        "rules": [
            "OrderLineID IS NOT NULL",
            "OrderID IS NOT NULL",
            "StockItemID IS NOT NULL",
            "Quantity > 0",
            "UnitPrice >= 0",
        ],
    },
    "invoices": {
        "key": "InvoiceID",
        "watermark": "LastEditedWhen",
        "rules": ["InvoiceID IS NOT NULL", "CustomerID IS NOT NULL"],
    },
    "invoice_lines": {
        "key": "InvoiceLineID",
        "watermark": "LastEditedWhen",
        "rules": [
            "InvoiceLineID IS NOT NULL",
            "InvoiceID IS NOT NULL",
            "StockItemID IS NOT NULL",
            "Quantity > 0",
            "UnitPrice >= 0",
        ],
    },
    "stock_items": {
        "key": "StockItemID",
        "watermark": "ValidFrom",
        "rules": ["StockItemID IS NOT NULL", "StockItemName IS NOT NULL"],
    },
}


def table_exists(table_name: str) -> bool:
    try:
        spark.table(table_name).limit(1).count()
        return True
    except Exception:
        return False


for table, cfg in tables.items():
    key = cfg["key"]
    watermark = cfg["watermark"]
    bronze_table = f"retail_dev.bronze.{table}"
    silver_table = f"retail_dev.silver.{table}"
    quarantine_table = f"retail_dev.silver.quarantine_{table}"

    print(f"\nProcessing Silver table: {silver_table}")

    batch_df = spark.table(bronze_table).filter(F.col("_batch_id") == batch_id)
    input_rows = batch_df.count()

    window_spec = Window.partitionBy(key).orderBy(F.col(watermark).desc_nulls_last())

    deduped_df = (
        batch_df
        .withColumn("_rn", F.row_number().over(window_spec))
        .filter(F.col("_rn") == 1)
        .drop("_rn")
    )

    quality_condition = " AND ".join(cfg["rules"])

    good_rows = (
        deduped_df
        .filter(F.expr(quality_condition))
        .withColumn("_silver_updated_at", F.current_timestamp())
    )

    bad_rows = (
        deduped_df
        .filter(~F.expr(quality_condition))
        .withColumn("_rejected_at", F.current_timestamp())
        .withColumn("_reject_reason", F.lit(f"Failed rules: {quality_condition}"))
    )

    good_count = good_rows.count()
    bad_count = bad_rows.count()

    if good_count > 0:
        if table_exists(silver_table):
            delta_target = DeltaTable.forName(spark, silver_table)

            (
                delta_target.alias("target")
                .merge(good_rows.alias("source"), f"target.{key} = source.{key}")
                .whenMatchedUpdateAll(
                    condition=f"source.{watermark} >= target.{watermark}"
                )
                .whenNotMatchedInsertAll()
                .execute()
            )
        else:
            (
                good_rows.write
                .format("delta")
                .mode("overwrite")
                .option("overwriteSchema", "true")
                .saveAsTable(silver_table)
            )

    if bad_count > 0:
        (
            bad_rows.write
            .format("delta")
            .mode("append")
            .option("mergeSchema", "true")
            .saveAsTable(quarantine_table)
        )

    final_count = spark.table(silver_table).count() if table_exists(silver_table) else 0

    print(
        f"Done: {silver_table}, input={input_rows}, good={good_count}, "
        f"bad={bad_count}, final_silver_rows={final_count}"
    )
