# Project 1 — Omnichannel Retail Lakehouse (Final, with step-by-step commands)

## Portfolio position

An enterprise-style **batch + incremental** data platform for a wholesale retailer: Azure SQL OLTP source → metadata-driven ADF ingestion → governed Bronze/Silver/Gold Delta lakehouse (Databricks) → star schema → Power BI. This is Project 1 because it teaches the core skills (incremental loading, idempotency, dimensional modeling, governance, CI/CD) that Projects 2 and 3 both assume you already have.

**Time box:** Days 1–10 of a 30-day plan, ~3–3.5 hrs/day.

**Why this scenario, not a CSV upload:** Wide World Importers on Azure SQL gives you a real normalized OLTP schema (Orders, OrderLines, Customers, StockItems...) with a `LastEditedWhen` watermark column already built in — that's exactly the incremental-load pattern real jobs test for, and you can't fake it convincingly with a flat file.

---

## Day-by-day execution guide

### Day 1 — Scope, accounts, repo skeleton

**Do this:**
1. Create Azure free account (portal.azure.com) → set a **budget alert** immediately:
   ```
   Cost Management + Billing → Budgets → Create budget → $20 threshold → email alert at 80%/100%
   ```
2. Create a resource group: `az group create --name rg-retail-lakehouse --location eastus`
3. Create the repo:
   ```
   git init retail-lakehouse
   cd retail-lakehouse
   mkdir -p .github/workflows infra/terraform resources src/retail_pipeline/{bronze,silver,gold,common} \
            sql adf powerbi tests/unit tests/integration docs/screenshots
   ```
4. Write `docs/decisions.md` — one paragraph per architectural choice (why ADF not just Databricks Workflows for ingestion; why Databricks not Synapse for transforms) — you will be asked this in interviews, write it down now while it's fresh.

### Day 2 — Infrastructure as code

Write minimal Terraform (or Bicep) for: storage account with ADLS Gen2 hierarchical namespace enabled, Key Vault, and a Databricks workspace.

```hcl
# infra/terraform/main.tf (excerpt)
resource "azurerm_storage_account" "adls" {
  name                     = "retaillakehousedl"
  resource_group_name      = azurerm_resource_group.rg.name
  location                 = azurerm_resource_group.rg.location
  account_tier             = "Standard"
  account_replication_type = "LRS"
  is_hns_enabled           = true   # this is what makes it ADLS Gen2, not blob storage
}

resource "azurerm_key_vault" "kv" {
  name                = "retail-lh-kv"
  location            = azurerm_resource_group.rg.location
  resource_group_name = azurerm_resource_group.rg.name
  sku_name            = "standard"
  tenant_id           = data.azurerm_client_config.current.tenant_id
}
```
Tag every resource: `project=retail-lakehouse environment=dev expires_on=<date>`. Run `terraform init && terraform plan && terraform apply`. Commit the `.tf` files, never the `.tfstate` (add to `.gitignore`).

### Day 3 — Deploy Wide World Importers + first ADF copy

1. Deploy WWI to Azure SQL: follow Microsoft's own [sample deployment guide](https://learn.microsoft.com/en-us/sql/samples/sql-samples-where-are) — easiest path is restoring the WWI `.bacpac` to an Azure SQL Database via the portal's "Import Database" wizard.
2. In ADF Studio, create Linked Services: Azure SQL Database (source) and ADLS Gen2 (sink), both using **Key Vault-backed** connection strings, not inline secrets.
3. Build the **control table** (a small table in Azure SQL or a Delta table) with columns: `source_schema, source_table, sink_path, primary_key, watermark_column, last_watermark, load_type, enabled`.
4. Build ONE parameterized pipeline: `Lookup` (read control table) → `ForEach` (loop over enabled rows) → `Copy Activity` (parameterized source query + sink path) inside the loop. This single pattern replaces N hand-built pipelines — the actual "metadata-driven" proof point.
5. Run it once for a full load of at least 6 tables: Orders, OrderLines, Invoices, InvoiceLines, Customers, StockItems.

### Day 4 — Incremental watermark load + controlled change test

1. Extend the Copy Activity source query to: `SELECT * FROM {table} WHERE LastEditedWhen > '{last_watermark}'`.
2. After a successful copy, add a **Stored Procedure/Script activity** that updates `last_watermark` in the control table to `MAX(LastEditedWhen)` from the just-copied batch — only update it *after* the sink write succeeds, never before.
3. Write `sql/source_change_demo.sql`: insert 1 new order, update 1 customer record, and insert 1 deliberately invalid row (e.g., negative `UnitPrice`). Label this file clearly as "simulated source changes for demo purposes."
4. Run the incremental pipeline. Confirm only the changed rows land in a new Bronze batch folder. Kill the pipeline mid-run once on purpose and re-run it — confirm no duplicate rows or corrupted watermark (this is your first "recovery" proof point for the acceptance checklist).

### Day 5 — Unity Catalog + Bronze ingestion in Databricks

1. In Databricks, set up Unity Catalog metastore (if not already), then:
   ```sql
   CREATE CATALOG IF NOT EXISTS retail_dev;
   CREATE SCHEMA IF NOT EXISTS retail_dev.bronze;
   CREATE SCHEMA IF NOT EXISTS retail_dev.silver;
   CREATE SCHEMA IF NOT EXISTS retail_dev.gold;
   ```
2. PySpark Autoloader-based Bronze ingestion (one notebook/job per entity, or a parameterized single notebook):
   ```python
   from pyspark.sql import functions as F

   df = (spark.readStream
         .format("cloudFiles")
         .option("cloudFiles.format", "parquet")
         .load(f"{landing_path}/{table_name}/"))

   df = (df.withColumn("_ingest_ts", F.current_timestamp())
           .withColumn("_batch_id", F.lit(batch_id))
           .withColumn("_source_system", F.lit("wwi_azuresql")))

   (df.writeStream
      .format("delta")
      .option("checkpointLocation", f"{checkpoint_path}/{table_name}/")
      .outputMode("append")
      .trigger(availableNow=True)
      .toTable(f"retail_dev.bronze.{table_name}"))
   ```
3. Write a `pytest` unit test asserting expected column count/schema for each Bronze table.

### Day 6 — Silver: MERGE, dedup, quarantine

1. Deduplicate by business key + latest `LastEditedWhen`:
   ```python
   from pyspark.sql.window import Window
   w = Window.partitionBy("OrderID").orderBy(F.col("LastEditedWhen").desc())
   deduped = bronze_df.withColumn("rn", F.row_number().over(w)).filter("rn = 1").drop("rn")
   ```
2. Split valid vs. quarantine using explicit rules, not silent drops:
   ```python
   quality_rules = (F.col("UnitPrice") >= 0) & (F.col("Quantity") > 0) & F.col("OrderID").isNotNull()
   valid_df = deduped.filter(quality_rules)
   quarantine_df = (deduped.filter(~quality_rules)
                    .withColumn("rule_name", F.lit("negative_price_or_qty"))
                    .withColumn("failed_at", F.current_timestamp()))
   quarantine_df.write.format("delta").mode("append").saveAsTable("retail_dev.silver.quarantine")
   ```
3. Upsert into Silver with `MERGE` (idempotent — safe to rerun):
   ```python
   from delta.tables import DeltaTable
   target = DeltaTable.forName(spark, "retail_dev.silver.orders")
   (target.alias("t").merge(valid_df.alias("s"), "t.OrderID = s.OrderID")
         .whenMatchedUpdateAll()
         .whenNotMatchedInsertAll()
         .execute())
   ```
4. Compute and log: rejected-row % per batch to an audit Delta table (`retail_dev.silver.audit_log`).

### Day 7 — Gold star schema + SCD Type 2

1. Build dimensions and facts:
   ```sql
   CREATE TABLE retail_dev.gold.dim_date AS SELECT ... ;
   CREATE TABLE retail_dev.gold.fact_sales AS
     SELECT il.InvoiceLineID, il.InvoiceID, il.StockItemID, i.CustomerID,
            il.Quantity, il.UnitPrice, il.Quantity * il.UnitPrice AS revenue
     FROM retail_dev.silver.invoice_lines il
     JOIN retail_dev.silver.invoices i ON il.InvoiceID = i.InvoiceID;
   ```
2. Implement **SCD Type 2** for `dim_customer` (surrogate key + `effective_from`, `effective_to`, `is_current`):
   ```python
   from delta.tables import DeltaTable
   dim = DeltaTable.forName(spark, "retail_dev.gold.dim_customer")
   updates = new_customer_df.withColumn("effective_from", F.current_timestamp()) \
                             .withColumn("effective_to", F.lit(None).cast("timestamp")) \
                             .withColumn("is_current", F.lit(True))
   # Step 1: expire changed current rows
   (dim.alias("t").merge(updates.alias("s"), "t.CustomerID = s.CustomerID AND t.is_current = true")
       .whenMatchedUpdate(condition="t.CustomerCategory <> s.CustomerCategory",
                          set={"is_current": "false", "effective_to": "current_timestamp()"})
       .execute())
   # Step 2: insert new versions for changed rows (append-only insert of the updates df where changed)
   ```
   Write a `pytest` that queries `dim_customer AS OF` a historical timestamp and confirms the old category is returned — this is your "historical lookup test."
3. Reconcile: `SUM(fact_sales.revenue)` must equal `SUM(accepted silver invoice_lines revenue)` — write this as an automated check, not a manual eyeball.

### Day 8 — Power BI semantic model

1. Connect Power BI Desktop to Databricks SQL Warehouse (Get Data → Databricks) or set up a OneLake shortcut if you have Fabric capacity.
2. Mark `dim_date` as the official Date table. Build relationships (all facts → dims, one-to-many).
3. Core DAX measures:
   ```
   Revenue = SUM(fact_sales[revenue])
   Gross Margin % = DIVIDE([Revenue] - SUM(fact_sales[cost]), [Revenue])
   On-Time Delivery % = DIVIDE([OnTimeOrders], [TotalOrders])
   ```
4. Add Row-Level Security: create a role filtered by `dim_geography[Territory] = USERNAME()` pattern (or a mapping table), test with "View As Role."
5. Build the 5 pages listed in acceptance criteria, including a "Data Reliability" page pulling from your audit_log table.

### Day 9 — CI/CD + monitoring

1. `databricks.yml` (Asset Bundle) defining your jobs so `databricks bundle deploy` recreates the whole workflow from code.
2. `.github/workflows/validate-and-deploy.yml`:
   ```yaml
   name: validate-and-deploy
   on: [push, pull_request]
   jobs:
     validate:
       runs-on: ubuntu-latest
       steps:
         - uses: actions/checkout@v4
         - run: pip install databricks-cli pytest
         - run: pytest tests/unit
         - run: databricks bundle validate
     deploy:
       if: github.ref == 'refs/heads/main'
       needs: validate
       runs-on: ubuntu-latest
       steps:
         - uses: actions/checkout@v4
         - run: databricks bundle deploy --target dev
   ```
   Store the Databricks auth as a GitHub Actions secret (`DATABRICKS_TOKEN`), never hardcoded.
3. Add an Azure Monitor / Log Analytics alert rule for ADF pipeline failure and ADF freshness breach (a metric alert is enough; you don't need a live Teams webhook, but document how you'd wire one).

### Day 10 — Perf/cost check, demo, writeup

1. Run the `terraform destroy` / cluster auto-termination check to confirm nothing idles overnight; note the approximate $/month for your setup in `docs/runbook.md`.
2. Record a 3–5 min demo following the script below.
3. Write the README (architecture, setup steps, test evidence screenshots, limitations, cost, demo link).

## Demo script
1. Show architecture + source tables. 2. Run initial load, show audit counts. 3. Run the change-demo SQL (insert/update/bad row). 4. Run incremental pipeline, show watermark move + quarantine + SCD history. 5. Rerun — prove totals don't change. 6. Trace a Power BI measure back to Gold → Silver → Unity Catalog lineage. 7. State one limitation and the next production improvement.

## Acceptance criteria
- [ ] Environment provisioned from Terraform/documented commands
- [ ] 6+ OLTP tables ingested incrementally via watermark
- [ ] Rerun produces no duplicate keys / inflated totals
- [ ] 6+ quality rules enforced, quarantine demonstrated
- [ ] SCD Type 2 dimension passes historical lookup test
- [ ] Gold facts reconcile to accepted Silver records
- [ ] A failed task is retried/recovered and logged in the runbook
- [ ] Power BI: star schema, 8+ measures, RLS, freshness indicator
- [ ] GitHub CI passes, no secrets committed
- [ ] README has architecture, setup, evidence, limitations, cost, demo

## Honest CV bullets (fill in your real measured numbers)
- Engineered a metadata-driven Azure retail lakehouse ingesting `[N]` records across `[N]` Azure SQL entities via ADF/ADLS Gen2 into governed Delta tables in Databricks.
- Implemented idempotent Delta `MERGE`, SCD Type 2 dimensions, `[N]` data-quality rules with quarantine, and automated source-to-Gold reconciliation.
- Deployed via GitHub Actions + Databricks Asset Bundles, with Unity Catalog access control/lineage and a Power BI semantic model with RLS.

Say "production-style," not "production-grade," unless you can defend every control under questioning.

## Three courses
1. [Prepare and process data with Azure Databricks](https://learn.microsoft.com/en-us/training/paths/azure-databricks-data-engineer-prepare-process-data/)
2. [Data integration at scale with Azure Data Factory or Azure Synapse Pipeline](https://learn.microsoft.com/en-us/training/paths/data-integration-scale-azure-data-factory/)
3. [Model data with Power BI](https://learn.microsoft.com/en-us/training/paths/model-data-power-bi/)

## Key references
- [Azure Databricks medallion architecture](https://learn.microsoft.com/en-us/azure/databricks/lakehouse/medallion)
- [Unity Catalog overview](https://learn.microsoft.com/en-us/azure/databricks/data-governance/unity-catalog/)
- [Declarative Automation Bundles](https://learn.microsoft.com/en-us/azure/databricks/dev-tools/bundles/)
- [Wide World Importers samples](https://github.com/microsoft/sql-server-samples/tree/master/samples/databases/wide-world-importers)
