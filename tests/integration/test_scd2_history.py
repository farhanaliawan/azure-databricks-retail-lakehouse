from datetime import datetime, timezone
from uuid import uuid4

import pytest

pytestmark = [pytest.mark.spark, pytest.mark.integration]


def test_scd2_historical_lookup_returns_old_customer_category(spark):
    from retail_pipeline.gold.scd2 import apply_customer_scd2

    table = f"default.dim_customer_{uuid4().hex}"
    first = spark.createDataFrame(
        [(1, "Contoso", 10, datetime(2026, 1, 1, tzinfo=timezone.utc))],
        "CustomerID long, CustomerName string, CustomerCategoryID long, LastEditedWhen timestamp",
    )
    apply_customer_scd2(spark, first, table, ["CustomerName", "CustomerCategoryID"])
    second = spark.createDataFrame(
        [(1, "Contoso", 20, datetime(2026, 2, 1, tzinfo=timezone.utc))], first.schema
    )
    apply_customer_scd2(spark, second, table, ["CustomerName", "CustomerCategoryID"])

    historical = spark.sql(f"SELECT CustomerCategoryID FROM {table} VERSION AS OF 0 WHERE CustomerID=1")
    assert historical.first().CustomerCategoryID == 10
    current = spark.table(table).filter("CustomerID=1 AND is_current=true")
    assert current.first().CustomerCategoryID == 20
    assert spark.table(table).filter("CustomerID=1").count() == 2
    spark.sql(f"DROP TABLE {table}")

