# Later Improvements Backlog

This file tracks improvements we intentionally postpone while learning the basics manually.

## 1. Auto-generate ADF batch IDs

Current learning behavior:

- We manually type `batch_001`, `batch_002`, etc. when triggering the ADF pipeline.

Why this is okay for now:

- It makes the first few runs easy to understand.
- We can clearly see which ADLS folders came from which run.

Later improvement:

- Change the ADF pipeline so `batch_id` is generated automatically using `@pipeline().RunId` or a timestamp such as `@formatDateTime(utcNow(),'yyyyMMdd_HHmmss')`.

Why improve it:

- Production pipelines should not depend on humans typing the correct next batch number.
- Automatic IDs avoid duplicates and make scheduled runs safer.

## 2. Fully automated orchestration

Completed project behavior:

- ADF is the orchestrator.
- ADF copies SQL changes into ADLS.
- ADF then calls the Databricks notebooks in order:
  - Bronze ingestion
  - Silver transform
  - Gold build
  - Validation

Remaining future improvement:

- Add an ADF schedule trigger if we want the pipeline to run daily/hourly without manual clicking.
- Do not leave frequent triggers enabled during a free-credit practice project unless you are actively testing.

Possible future upgrade:

- Replace the scheduled Databricks notebook step with Auto Loader for streaming/file-event-based
  ingestion from ADLS.
