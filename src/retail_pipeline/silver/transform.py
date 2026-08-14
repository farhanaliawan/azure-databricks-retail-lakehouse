from __future__ import annotations

import argparse
import uuid
from dataclasses import dataclass

from delta.tables import DeltaTable
from pyspark.sql import Column, DataFrame, SparkSession, Window, functions as F

from retail_pipeline.common.audit import audit_row
from retail_pipeline.common.config import Settings
from retail_pipeline.common.logging import get_logger

LOGGER = get_logger(__name__)

ENTITY_KEYS = {
    "orders": "OrderID", "order_lines": "OrderLineID", "invoices": "InvoiceID",
    "invoice_lines": "InvoiceLineID", "customers": "CustomerID", "stock_items": "StockItemID",
}


@dataclass(frozen=True)
class QualityRule:
    name: str
    condition: Column


def rules_for(table_name: str) -> list[QualityRule]:
    key = ENTITY_KEYS[table_name]
    rules = [
        QualityRule("business_key_not_null", F.col(key).isNotNull()),
        QualityRule("last_edited_not_null", F.col("LastEditedWhen").isNotNull()),
    ]
    if table_name in {"order_lines", "invoice_lines"}:
        rules.extend([
            QualityRule("quantity_positive", F.col("Quantity") > 0),
            QualityRule("unit_price_non_negative", F.col("UnitPrice") >= 0),
            QualityRule("stock_item_not_null", F.col("StockItemID").isNotNull()),
        ])
    if table_name == "orders":
        rules.append(QualityRule("customer_not_null", F.col("CustomerID").isNotNull()))
    return rules


def deduplicate_latest(df: DataFrame, key: str) -> DataFrame:
    window = Window.partitionBy(key).orderBy(
        F.col("LastEditedWhen").desc(), F.col("_ingest_ts").desc(), F.col("_source_file").desc()
    )
    return df.withColumn("_row_number", F.row_number().over(window)).filter(
        F.col("_row_number") == 1
    ).drop("_row_number")


def split_quality(df: DataFrame, table_name: str) -> tuple[DataFrame, DataFrame]:
    rules = rules_for(table_name)
    failures = F.array(*[F.when(~r.condition, F.lit(r.name)) for r in rules])
    checked = df.withColumn("_failed_rules", F.filter(failures, lambda x: x.isNotNull()))
    valid = checked.filter(F.size("_failed_rules") == 0).drop("_failed_rules")
    quarantine = (
        checked.filter(F.size("_failed_rules") > 0)
        .withColumn("rule_name", F.concat_ws(",", "_failed_rules"))
        .withColumn("failed_at", F.current_timestamp())
        .withColumn("source_table", F.lit(table_name))
        .drop("_failed_rules")
    )
    return valid, quarantine


def ensure_target(spark: SparkSession, target_name: str, source: DataFrame) -> None:
    if not spark.catalog.tableExists(target_name):
        source.limit(0).write.format("delta").mode("overwrite").saveAsTable(target_name)


def merge_latest(spark: SparkSession, target_name: str, source: DataFrame, key: str) -> None:
    ensure_target(spark, target_name, source)
    target = DeltaTable.forName(spark, target_name)
    (
        target.alias("t").merge(source.alias("s"), f"t.`{key}` = s.`{key}`")
        .whenMatchedUpdateAll(condition="s.LastEditedWhen >= t.LastEditedWhen")
        .whenNotMatchedInsertAll()
        .execute()
    )


def run(spark: SparkSession, settings: Settings, table_name: str, batch_id: str) -> None:
    key = ENTITY_KEYS[table_name]
    run_id = str(uuid.uuid4())
    bronze = spark.table(settings.table("bronze", table_name)).filter(F.col("_batch_id") == batch_id)
    deduped = deduplicate_latest(bronze, key)
    valid, quarantine = split_quality(deduped, table_name)
    input_rows, accepted_rows, rejected_rows = bronze.count(), valid.count(), quarantine.count()
    if rejected_rows:
        quarantine.write.format("delta").mode("append").option("mergeSchema", "true").saveAsTable(
            settings.table("silver", "quarantine")
        )
    merge_latest(spark, settings.table("silver", table_name), valid, key)
    audit_row(
        spark, run_id=run_id, pipeline="silver_transform", table_name=table_name,
        batch_id=batch_id, status="SUCCEEDED", input_rows=input_rows,
        accepted_rows=accepted_rows, rejected_rows=rejected_rows,
    ).write.format("delta").mode("append").option("mergeSchema", "true").saveAsTable(
        settings.table("silver", "audit_log")
    )
    LOGGER.info("Silver complete table=%s input=%d accepted=%d rejected=%d",
                table_name, input_rows, accepted_rows, rejected_rows)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--table", required=True, choices=sorted(ENTITY_KEYS))
    parser.add_argument("--batch-id", required=True)
    args = parser.parse_args()
    run(SparkSession.getActiveSession() or SparkSession.builder.getOrCreate(), Settings.from_env(),
        args.table, args.batch_id)


if __name__ == "__main__":
    main()

