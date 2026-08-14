# Retail Sales Lakehouse on Azure Databricks

An end-to-end data engineering portfolio project that moves retail source data through a modern lakehouse stack:

**Azure SQL → Azure Data Factory → ADLS Gen2 → Azure Databricks Bronze/Silver/Gold Delta tables → Power BI**

The project uses the Wide World Importers sample database as an operational source system and builds a governed analytics layer for retail sales reporting.

## Project outcome

This project proves a working batch/incremental lakehouse flow:

- Source data starts in Azure SQL.
- ADF reads a metadata control table and copies only new/changed rows into ADLS Gen2.
- Databricks processes the batch through Bronze, Silver, and Gold layers.
- Silver applies deduplication, business-key upserts, quality checks, and quarantine handling.
- Gold exposes a simple star schema for reporting.
- Power BI connects to Databricks and visualizes business KPIs.
- Validation reconciles Gold revenue back to accepted Silver data.

Latest validated reporting scope excludes partial-year 2016 data and uses complete years **2013–2015**.

## Final dashboard

The Power BI report includes:

- Total Revenue
- Total Orders
- Average Order Value
- Customer Accounts
- Monthly Revenue and AOV Pattern
- Revenue by Year
- Top 10 Customers by Revenue
- Sales Transaction Detail
- Year and Customer slicers

Screenshot placeholder:

```text
docs/screenshots/powerbi-dashboard.png
```

## Architecture

```mermaid
flowchart LR
    SQL["Azure SQL Database<br/>WideWorldImporters"] --> ADF["Azure Data Factory<br/>metadata-driven ingestion"]
    KV["Azure Key Vault<br/>connection secrets"] --> ADF
    ADF --> ADLS["ADLS Gen2<br/>landing/batch_id folders"]
    ADLS --> BRONZE["Databricks Bronze<br/>raw Delta tables + metadata"]
    BRONZE --> SILVER["Databricks Silver<br/>dedup, quality checks, upserts, quarantine"]
    SILVER --> GOLD["Databricks Gold<br/>dim_customer, dim_date, fact_sales"]
    GOLD --> PBI["Power BI Desktop<br/>semantic model + dashboard"]
    ADF --> DBXJOB["Databricks notebooks<br/>Bronze → Silver → Gold → Validation"]
    LOG["Log Analytics / ADF alerts"] -.monitoring.-> ADF
```

## Tech stack

- Azure SQL Database
- Azure Data Factory
- Azure Data Lake Storage Gen2
- Azure Key Vault
- Azure Databricks
- Unity Catalog
- Apache Spark / PySpark
- Delta Lake
- Power BI Desktop
- Terraform
- GitHub Actions
- Python / pytest / ruff

## Repository structure

```text
.
├── adf/                         # ADF pipeline and linked service JSON
├── databricks/notebooks/         # Exported Databricks notebook source files
├── docs/                        # Learning notes, runbook, decisions, GitHub checklist
├── infra/terraform/             # Terraform templates; local state is ignored
├── powerbi/                     # PBIX report, theme, semantic model notes
├── resources/                   # Databricks job/workflow definition
├── sql/                         # Control table and source change demo scripts
├── src/retail_pipeline/         # Reusable PySpark pipeline modules
├── tests/                       # Unit/integration tests for pipeline logic
├── databricks.yml               # Databricks Asset Bundle skeleton
├── pyproject.toml               # Python package/test/lint config
└── README.md
```

## Data flow

### 1. Source layer

Azure SQL hosts a disposable copy of Wide World Importers. This represents the operational database a company would use for day-to-day transactions.

### 2. Ingestion layer

ADF reads `dbo.IngestionControl` to know:

- which source tables are enabled,
- which watermark column to use,
- where each table should land in ADLS,
- what the last successful watermark was.

ADF writes Parquet files into ADLS paths like:

```text
landing/wwi/customers/batch_id=batch_005/
landing/wwi/orders/batch_id=batch_005/
```

### 3. Bronze layer

Bronze stores raw-ish ingested records as Delta tables and adds ingestion metadata such as batch ID and source path.

### 4. Silver layer

Silver keeps cleaned, deduplicated, business-ready tables. Bad records are sent to quarantine tables instead of silently disappearing.

### 5. Gold layer

Gold creates reporting-friendly tables:

- `retail_dev.gold.dim_customer`
- `retail_dev.gold.dim_date`
- `retail_dev.gold.fact_sales`

Power BI reads from this Gold layer.

## Orchestration

ADF is the main orchestrator.

The final flow is:

```text
ADF pipeline
  → Copy SQL changes to ADLS
  → Run 01_bronze_ingestion
  → Run 02_silver_transform
  → Run 03_gold_build
  → Run 04_validation
```

This means the pipeline can be run from ADF and it controls the downstream Databricks transformations.

## Validation evidence

The validation notebook checks:

- row counts across Bronze/Silver/Gold,
- accepted vs rejected rows,
- Silver revenue equals Gold revenue,
- rerunning the same batch does not duplicate Bronze/Silver/Gold output.

Latest complete-year Power BI refresh showed:

| Metric | Value |
|---|---:|
| Total Revenue | 149.66M+ |
| Total Orders | 61K+ |
| Average Order Value | 2.44K |
| Customer Accounts | 657 |

The final dashboard excludes 2016 because the source data only contains January–May 2016, so including it would create a misleading annual revenue drop.

## Power BI model

Power BI uses a star schema:

```text
dim_customer 1 ─── * fact_sales
dim_date     1 ─── * fact_sales
```

Main DAX measures:

```DAX
Total Revenue = SUM('retail_dev gold fact_sales'[revenue])
Total Orders = DISTINCTCOUNT('retail_dev gold fact_sales'[invoice_id])
Total Quantity = SUM('retail_dev gold fact_sales'[quantity])
Average Order Value = DIVIDE([Total Revenue], [Total Orders])
Total Customers = DISTINCTCOUNT('retail_dev gold dim_customer'[customer_id])
```

Exact table names may appear with backticks in Power BI depending on the Databricks connector import.

## Local validation

Prerequisites:

- Python 3.12
- Java 17

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e ".[dev]"
ruff check src tests
pytest -q
```

## GitHub Actions

The repository includes a GitHub Actions workflow for validation:

- installs Python,
- installs Java,
- runs linting,
- runs tests,
- validates the Databricks bundle when credentials are available.

Cloud deployment requires GitHub repository secrets/variables such as:

- `DATABRICKS_HOST`
- `DATABRICKS_CLIENT_ID`
- `DATABRICKS_CLIENT_SECRET`
- `RETAIL_LANDING_PATH`
- `RETAIL_CHECKPOINT_PATH`

Do not commit tokens, SQL passwords, Terraform state, or `.env` files.

## What I would improve next

This project is portfolio-ready, but these are realistic production upgrades:

- Add a schedule trigger for ADF.
- Auto-generate batch IDs instead of manually passing `batch_005`.
- Add Power BI Service refresh after publishing.
- Add Row-Level Security if publishing to multiple business users.
- Expand the dashboard into customer/product/geography pages.
- Replace personal tokens with service principal/OIDC for CI/CD.
- Add deeper monitoring around freshness and rejected-row percentage.

## Interview talking points

- Why use ADLS Gen2 as the data lake instead of querying Azure SQL directly?
- Why use ADF for ingestion and Databricks for transformation?
- What problem does Delta Lake solve on top of raw Parquet files?
- Why are Bronze/Silver/Gold layers useful?
- How does watermark-based incremental loading work?
- How does the project prevent duplicate data when rerun?
- Why did we exclude partial-year 2016 from the dashboard?
- How does Power BI use the Gold star schema?

## Portfolio summary

Built a production-style Azure retail lakehouse using Azure SQL, ADF, ADLS Gen2, Databricks, Delta Lake, Unity Catalog, and Power BI. Implemented metadata-driven incremental ingestion, medallion architecture, Delta upserts, data-quality quarantine, automated validation, and a Power BI executive sales dashboard.

## Suggested CV bullet

Engineered an Azure Databricks retail lakehouse ingesting Wide World Importers data from Azure SQL through ADF and ADLS Gen2 into Bronze/Silver/Gold Delta tables, with incremental batch processing, data-quality validation, and a Power BI dashboard reporting revenue, orders, AOV, and top customers.
