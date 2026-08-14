# GitHub Upload Checklist

Use this checklist before pushing the project publicly.

## Safe to commit

- `README.md`
- `src/retail_pipeline/**`
- `tests/**`
- `sql/control_table.sql`
- `sql/source_change_demo.sql`
- `adf/pipeline_metadata_incremental.json`
- `adf/linked_service_databricks.json`
- `resources/jobs.yml`
- `databricks.yml`
- `.github/workflows/validate-and-deploy.yml`
- `powerbi/semantic-model.md`
- `powerbi/retail_lakehouse_theme.json`
- `powerbi/retail_lakehouse_dashboard.pbix` if under GitHub's file-size limit
- `docs/**`

## Do not commit

- `.venv/`
- `.terraform/`
- `terraform.tfstate`
- `terraform.tfvars`
- `*.tfplan`
- `.env`
- Databricks personal access tokens
- SQL passwords
- Key Vault secret values
- `data/WideWorldImporters-Standard.bacpac`

## Recommended GitHub repo settings

- Repository name: `azure-databricks-retail-lakehouse`
- Visibility: Public, once secrets are checked
- Description: `Azure SQL → ADF → ADLS Gen2 → Databricks Medallion Lakehouse → Power BI retail analytics`
- Topics:
  - `azure`
  - `databricks`
  - `pyspark`
  - `delta-lake`
  - `adf`
  - `adls-gen2`
  - `powerbi`
  - `data-engineering`
  - `lakehouse`

## Screenshot checklist

Add images to `docs/screenshots/` before the final public push:

- `architecture.png`
- `adf-success-run.png`
- `databricks-job-success.png`
- `powerbi-dashboard.png`

The README already has a section where these screenshots can be linked.

## Local validation note

- `ruff check src tests` passes.
- PySpark integration tests require a local Windows Spark/Hadoop helper setup (`HADOOP_HOME` / `winutils.exe`) if they are run outside Databricks. If that is not configured, Spark can fail before the test logic starts.
