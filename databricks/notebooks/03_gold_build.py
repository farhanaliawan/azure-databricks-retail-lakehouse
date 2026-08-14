# Databricks notebook source
# 03_gold_build
#
# Purpose:
#   Build business-ready Gold tables for reporting.

from pyspark.sql import functions as F


print("Building Gold tables")

# Customer dimension
customers = spark.table("retail_dev.silver.customers")

dim_customer = (
    customers
    .select(
        F.col("CustomerID").alias("customer_id"),
        F.col("CustomerName").alias("customer_name"),
        F.col("CustomerCategoryID").alias("customer_category_id"),
        F.col("BuyingGroupID").alias("buying_group_id"),
        F.col("AccountOpenedDate").alias("account_opened_date"),
        F.col("ValidFrom").cast("timestamp").alias("effective_from"),
        F.col("ValidTo").cast("timestamp").alias("effective_to"),
    )
    .withColumn("customer_sk", F.sha2(F.col("customer_id").cast("string"), 256))
    .withColumn("is_current", F.lit(True))
)

(
    dim_customer.write
    .format("delta")
    .mode("overwrite")
    .option("overwriteSchema", "true")
    .saveAsTable("retail_dev.gold.dim_customer")
)

print(f"Created retail_dev.gold.dim_customer, rows={dim_customer.count()}")


# Sales fact table
invoice_lines = spark.table("retail_dev.silver.invoice_lines")
invoices = spark.table("retail_dev.silver.invoices")

fact_sales = (
    invoice_lines.alias("il")
    .join(invoices.alias("i"), F.col("il.InvoiceID") == F.col("i.InvoiceID"), "inner")
    .select(
        F.col("il.InvoiceLineID").alias("invoice_line_id"),
        F.col("il.InvoiceID").alias("invoice_id"),
        F.col("il.StockItemID").alias("stock_item_id"),
        F.col("i.CustomerID").alias("customer_id"),
        F.col("i.InvoiceDate").alias("invoice_date"),
        F.col("il.Quantity").alias("quantity"),
        F.col("il.UnitPrice").alias("unit_price"),
        (F.col("il.Quantity") * F.col("il.UnitPrice"))
        .cast("decimal(18,2)")
        .alias("revenue"),
    )
)

(
    fact_sales.write
    .format("delta")
    .mode("overwrite")
    .option("overwriteSchema", "true")
    .saveAsTable("retail_dev.gold.fact_sales")
)

print(f"Created retail_dev.gold.fact_sales, rows={fact_sales.count()}")


# Date dimension
dim_date = (
    spark.sql("""
        SELECT explode(
            sequence(to_date('2010-01-01'), to_date('2035-12-31'), interval 1 day)
        ) AS date
    """)
    .withColumn("date_key", F.date_format("date", "yyyyMMdd").cast("int"))
    .withColumn("year", F.year("date"))
    .withColumn("quarter", F.quarter("date"))
    .withColumn("month", F.month("date"))
    .withColumn("day", F.dayofmonth("date"))
    .withColumn("day_of_week", F.date_format("date", "EEEE"))
)

(
    dim_date.write
    .format("delta")
    .mode("overwrite")
    .option("overwriteSchema", "true")
    .saveAsTable("retail_dev.gold.dim_date")
)

print(f"Created retail_dev.gold.dim_date, rows={dim_date.count()}")
