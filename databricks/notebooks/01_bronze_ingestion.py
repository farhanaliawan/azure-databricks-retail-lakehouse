# Databricks notebook source
# 01_bronze_ingestion
#
# Purpose:
#   Read one ADF landing batch from ADLS Gen2 and append it to Bronze Delta tables.
#
# Important:
#   This notebook is idempotent for a batch_id. If the same batch already exists
#   in a Bronze table, it skips that table instead of duplicating rows.

from pyspark.sql import functions as F


dbutils.widgets.text("batch_id", "")
batch_id = dbutils.widgets.get("batch_id").strip()

if not batch_id:
    raise ValueError("batch_id is required. Example: batch_005")

print(f"Running Bronze ingestion for batch_id = {batch_id}")

landing_base = "abfss://landing@retaillhr25fh9.dfs.core.windows.net/wwi"
source_system = "wwi_azuresql"

tables = [
    "customers",
    "orders",
    "order_lines",
    "invoices",
    "invoice_lines",
    "stock_items",
]


def table_exists(table_name: str) -> bool:
    try:
        spark.table(table_name).limit(1).count()
        return True
    except Exception:
        return False


for table in tables:
    source_path = f"{landing_base}/{table}/batch_id={batch_id}"
    target_table = f"retail_dev.bronze.{table}"

    print(f"\nProcessing Bronze table: {target_table}")
    print(f"Reading from: {source_path}")

    raw_df = spark.read.format("parquet").load(source_path)

    bronze_df = (
        raw_df
        .withColumn("_batch_id", F.lit(batch_id))
        .withColumn("_ingested_at", F.current_timestamp())
        .withColumn("_source_system", F.lit(source_system))
        .withColumn("_source_path", F.col("_metadata.file_path"))
    )

    batch_rows = bronze_df.count()

    if table_exists(target_table):
        existing_rows = (
            spark.table(target_table)
            .filter(F.col("_batch_id") == batch_id)
            .count()
        )

        if existing_rows > 0:
            total_rows = spark.table(target_table).count()
            print(
                f"Skipping append for {target_table}: "
                f"batch_id={batch_id} already exists with {existing_rows} rows"
            )
            print(
                f"Done: {target_table}, batch_rows={batch_rows}, "
                f"total_rows={total_rows}"
            )
            continue

        write_mode = "append"
    else:
        write_mode = "overwrite"

    (
        bronze_df.write
        .format("delta")
        .mode(write_mode)
        .option("mergeSchema", "true")
        .saveAsTable(target_table)
    )

    total_rows = spark.table(target_table).count()

    print(
        f"Done: {target_table}, batch_rows={batch_rows}, "
        f"total_rows={total_rows}"
    )
