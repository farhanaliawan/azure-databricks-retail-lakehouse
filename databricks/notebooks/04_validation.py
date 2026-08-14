# Databricks notebook source
# 04_validation
#
# Purpose:
#   Print row counts for each Medallion layer and reconcile revenue between
#   Silver source detail and Gold reporting fact table.

from pyspark.sql import functions as F


tables_to_check = [
    "retail_dev.bronze.customers",
    "retail_dev.bronze.orders",
    "retail_dev.bronze.order_lines",
    "retail_dev.bronze.invoices",
    "retail_dev.bronze.invoice_lines",
    "retail_dev.bronze.stock_items",
    "retail_dev.silver.customers",
    "retail_dev.silver.orders",
    "retail_dev.silver.order_lines",
    "retail_dev.silver.invoices",
    "retail_dev.silver.invoice_lines",
    "retail_dev.silver.stock_items",
    "retail_dev.gold.dim_customer",
    "retail_dev.gold.fact_sales",
    "retail_dev.gold.dim_date",
]

for table in tables_to_check:
    count = spark.table(table).count()
    print(f"{table}: {count}")

silver_revenue = (
    spark.table("retail_dev.silver.invoice_lines")
    .select((F.col("Quantity") * F.col("UnitPrice")).alias("revenue"))
    .agg(F.round(F.sum("revenue"), 2).alias("amount"))
    .first()["amount"]
)

gold_revenue = (
    spark.table("retail_dev.gold.fact_sales")
    .agg(F.round(F.sum("revenue"), 2).alias("amount"))
    .first()["amount"]
)

print("\nRevenue reconciliation")
print(f"Silver invoice_lines revenue: {silver_revenue}")
print(f"Gold fact_sales revenue:      {gold_revenue}")

if silver_revenue == gold_revenue:
    print("✅ Reconciliation passed")
else:
    raise ValueError("❌ Reconciliation failed")
