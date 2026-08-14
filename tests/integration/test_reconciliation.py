from decimal import Decimal

import pytest

pytestmark = [pytest.mark.spark, pytest.mark.integration]


def test_exact_revenue_reconciliation(spark, monkeypatch):
    from retail_pipeline.common.config import Settings
    from retail_pipeline.gold.reconcile import reconcile_sales

    settings = Settings("test", "spark_catalog", "x", "y")
    spark.sql("CREATE SCHEMA IF NOT EXISTS silver")
    spark.sql("CREATE SCHEMA IF NOT EXISTS gold")
    spark.createDataFrame([(2, Decimal("10.50")), (1, Decimal("3.00"))],
                          "Quantity int, UnitPrice decimal(18,2)").write.mode("overwrite").saveAsTable(
                              "spark_catalog.silver.invoice_lines")
    spark.createDataFrame([(Decimal("21.00"),), (Decimal("3.00"),)],
                          "revenue decimal(18,2)").write.mode("overwrite").saveAsTable(
                              "spark_catalog.gold.fact_sales")
    assert reconcile_sales(spark, settings) == (Decimal("24.00"), Decimal("24.00"))

