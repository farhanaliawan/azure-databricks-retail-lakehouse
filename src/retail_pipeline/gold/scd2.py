from __future__ import annotations

from delta.tables import DeltaTable
from pyspark.sql import DataFrame, SparkSession, functions as F


def changed_customer_condition(attributes: list[str]) -> str:
    return " OR ".join([f"NOT (t.`{name}` <=> s.`{name}`)" for name in attributes])


def prepare_customer_versions(
    source: DataFrame, *, effective_from_column: str = "LastEditedWhen"
) -> DataFrame:
    return (
        source.withColumn("customer_sk", F.sha2(F.concat_ws("|", F.col("CustomerID").cast("string"),
                                                             F.col(effective_from_column).cast("string")), 256))
        .withColumn("effective_from", F.col(effective_from_column).cast("timestamp"))
        .withColumn("effective_to", F.lit(None).cast("timestamp"))
        .withColumn("is_current", F.lit(True))
    )


def apply_customer_scd2(
    spark: SparkSession,
    source: DataFrame,
    target_name: str,
    tracked_attributes: list[str],
) -> None:
    staged = prepare_customer_versions(source)
    if not spark.catalog.tableExists(target_name):
        staged.write.format("delta").mode("overwrite").saveAsTable(target_name)
        return

    current = spark.table(target_name).filter("is_current = true").alias("t")
    incoming = staged.alias("s")
    changed = (
        incoming.join(current, F.col("s.CustomerID") == F.col("t.CustomerID"), "left")
        .filter(F.col("t.CustomerID").isNull() | F.expr(changed_customer_condition(tracked_attributes)))
        .select("s.*")
    )
    if changed.rdd.isEmpty():
        return

    change_keys = changed.select("CustomerID", F.col("effective_from").alias("new_effective_from"))
    target = DeltaTable.forName(spark, target_name)
    (
        target.alias("t").merge(change_keys.alias("s"),
            "t.CustomerID = s.CustomerID AND t.is_current = true")
        .whenMatchedUpdate(set={
            "is_current": "false",
            "effective_to": "s.new_effective_from - INTERVAL 1 MICROSECOND",
        })
        .execute()
    )
    changed.write.format("delta").mode("append").saveAsTable(target_name)

