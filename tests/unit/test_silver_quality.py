from datetime import datetime, timezone

import pytest

pytestmark = pytest.mark.spark


def test_dedup_and_quarantine_bad_order_line(spark):
    from retail_pipeline.silver.transform import deduplicate_latest, split_quality

    rows = [
        (1, 10, 100, 2, 5.0, datetime(2026, 1, 1, tzinfo=timezone.utc), "b1", "a"),
        (1, 10, 100, 2, 7.0, datetime(2026, 1, 2, tzinfo=timezone.utc), "b1", "b"),
        (2, 10, 100, 1, -1.0, datetime(2026, 1, 2, tzinfo=timezone.utc), "b1", "c"),
    ]
    df = spark.createDataFrame(rows, ["OrderLineID", "OrderID", "StockItemID", "Quantity",
                                      "UnitPrice", "LastEditedWhen", "_batch_id", "_source_file"])
    df = df.withColumn("_ingest_ts", df.LastEditedWhen)
    valid, quarantine = split_quality(deduplicate_latest(df, "OrderLineID"), "order_lines")
    assert valid.count() == 1
    assert valid.first().UnitPrice == 7.0
    assert quarantine.count() == 1
    assert "unit_price_non_negative" in quarantine.first().rule_name

