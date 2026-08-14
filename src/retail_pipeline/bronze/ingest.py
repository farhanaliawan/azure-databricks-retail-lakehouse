from __future__ import annotations

import argparse
from datetime import datetime, timezone

from pyspark.sql import DataFrame, SparkSession, functions as F

from retail_pipeline.common.config import Settings
from retail_pipeline.common.logging import get_logger

LOGGER = get_logger(__name__)


def enrich_bronze(df: DataFrame, *, batch_id: str, source_system: str) -> DataFrame:
    return (
        df.withColumn("_ingest_ts", F.current_timestamp())
        .withColumn("_batch_id", F.lit(batch_id))
        .withColumn("_source_system", F.lit(source_system))
        .withColumn("_source_file", F.input_file_name())
    )


def run(spark: SparkSession, settings: Settings, table_name: str, batch_id: str) -> None:
    source = f"{settings.landing_path}/{table_name}"
    checkpoint = f"{settings.checkpoint_path}/bronze/{table_name}"
    target = settings.table("bronze", table_name)
    LOGGER.info("Bronze ingestion source=%s target=%s batch=%s", source, target, batch_id)
    incoming = (
        spark.readStream.format("cloudFiles")
        .option("cloudFiles.format", "parquet")
        .option("cloudFiles.schemaLocation", f"{checkpoint}/schema")
        .option("cloudFiles.schemaEvolutionMode", "addNewColumns")
        .load(source)
    )
    (
        enrich_bronze(incoming, batch_id=batch_id, source_system=settings.source_system)
        .writeStream.format("delta")
        .option("checkpointLocation", f"{checkpoint}/state")
        .option("mergeSchema", "true")
        .outputMode("append")
        .trigger(availableNow=True)
        .toTable(target)
        .awaitTermination()
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--table", required=True)
    parser.add_argument("--batch-id", default=datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"))
    args = parser.parse_args()
    run(SparkSession.getActiveSession() or SparkSession.builder.getOrCreate(), Settings.from_env(),
        args.table, args.batch_id)


if __name__ == "__main__":
    main()

