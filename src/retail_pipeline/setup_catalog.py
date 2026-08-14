from pyspark.sql import SparkSession

from retail_pipeline.common.config import Settings


def run(spark: SparkSession, settings: Settings) -> None:
    spark.sql(f"CREATE CATALOG IF NOT EXISTS `{settings.catalog}`")
    for schema in ("bronze", "silver", "gold"):
        spark.sql(f"CREATE SCHEMA IF NOT EXISTS `{settings.catalog}`.`{schema}`")


if __name__ == "__main__":
    run(SparkSession.getActiveSession() or SparkSession.builder.getOrCreate(), Settings.from_env())

