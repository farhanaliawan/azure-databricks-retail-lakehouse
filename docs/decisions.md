# Architecture decisions

## Terraform across the platform

Terraform is used for all three projects because its Azure, Databricks, and CI workflows can share
variables and state conventions. State must be moved to an Azure Storage backend before teamwork;
the local backend is retained only for the first disposable deployment.

## ADF for source ingestion

ADF owns Azure SQL extraction because the portfolio goal explicitly demonstrates metadata-driven
copy and Key Vault integration. Databricks owns medallion transformations and orchestration after
landing. This boundary avoids duplicating transformation logic across services.

## Batch identifiers and watermark safety

ADF writes each copy to `batch_id=<id>`. It advances a table watermark only after the copy succeeds.
Bronze Auto Loader checkpoints make file discovery replay-safe, while Silver merges by business key
and `LastEditedWhen`. A failed run can therefore repeat a batch without inflating Silver or Gold.

## SCD2 intervals

Customer versions use the source `LastEditedWhen` as `effective_from`; an expired row ends one
microsecond before the new version. The surrogate key hashes customer ID plus effective timestamp,
making retries deterministic.

## Compute and secrets

Jobs use a one-worker job cluster with 15-minute termination by default. OAuth service principals are
preferred for CI. The ADF SQL connection string is injected into Key Vault after provisioning and is
never accepted as a committed Terraform variable.

