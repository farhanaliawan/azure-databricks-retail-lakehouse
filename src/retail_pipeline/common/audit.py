from __future__ import annotations

from pyspark.sql import DataFrame, SparkSession, functions as F


def audit_row(
    spark: SparkSession,
    *,
    run_id: str,
    pipeline: str,
    table_name: str,
    batch_id: str,
    status: str,
    input_rows: int,
    accepted_rows: int,
    rejected_rows: int,
    error_summary: str | None = None,
) -> DataFrame:
    rejected_pct = (100.0 * rejected_rows / input_rows) if input_rows else 0.0
    row = [("retail-lakehouse", run_id, pipeline, table_name, batch_id, status,
            input_rows, accepted_rows, rejected_rows, rejected_pct, error_summary)]
    return (
        spark.createDataFrame(
            row,
            "project string, run_id string, pipeline string, table_name string, batch_id string, "
            "status string, input_rows long, accepted_rows long, rejected_rows long, "
            "rejected_pct double, error_summary string",
        )
        .withColumn("started_at", F.current_timestamp())
        .withColumn("completed_at", F.current_timestamp())
        .withColumn("failed_at", F.when(F.col("status") == "FAILED", F.current_timestamp()))
    )

