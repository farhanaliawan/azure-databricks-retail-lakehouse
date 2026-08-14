from __future__ import annotations

from decimal import Decimal

from pyspark.sql import SparkSession

from retail_pipeline.common.config import Settings


def reconcile_sales(spark: SparkSession, settings: Settings) -> tuple[Decimal, Decimal]:
    silver = spark.sql(f"""
        SELECT CAST(COALESCE(SUM(Quantity * UnitPrice), 0) AS DECIMAL(38,2)) AS amount
        FROM {settings.table('silver', 'invoice_lines')}
    """).first().amount
    gold = spark.sql(f"""
        SELECT CAST(COALESCE(SUM(revenue), 0) AS DECIMAL(38,2)) AS amount
        FROM {settings.table('gold', 'fact_sales')}
    """).first().amount
    if silver != gold:
        raise AssertionError(f"Revenue reconciliation failed: silver={silver}, gold={gold}")
    return silver, gold


if __name__ == "__main__":
    reconcile_sales(SparkSession.getActiveSession() or SparkSession.builder.getOrCreate(),
                    Settings.from_env())

