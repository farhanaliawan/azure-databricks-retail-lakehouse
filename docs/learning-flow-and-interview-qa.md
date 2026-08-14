# Project 1 Learning Guide: Flow, Tool Roles, And Interview Q&A

## 1. The Big Idea

This project builds a production-style Azure Databricks lakehouse for retail analytics.

The data starts in an operational SQL database, lands in Azure storage as files, becomes Delta tables
in Databricks, is cleaned into Silver, modeled into Gold, and is finally consumed by Power BI.

In one line:

```text
Azure SQL source -> ADF copy -> ADLS Gen2 files -> Databricks Delta tables -> Power BI reports
```

## 2. Full Flow Diagram

```mermaid
flowchart TD
  subgraph Source["Source System"]
    SQL["Azure SQL Database\nWide World Importers\nOrders, OrderLines, Invoices,\nInvoiceLines, Customers, StockItems"]
    CTL["dbo.IngestionControl\nmetadata table\nwatermark per source table"]
  end

  subgraph Security["Security And Secrets"]
    KV["Azure Key Vault\nstores SQL connection string"]
    MI["Managed Identity\nADF identity for secure access"]
  end

  subgraph Ingestion["Ingestion Layer"]
    ADF["Azure Data Factory\nmetadata-driven pipeline"]
    CPY["ADF Copy Activity\nreads SQL tables\nwrites Parquet files"]
  end

  subgraph Storage["Cloud Data Lake Storage"]
    ADLS["ADLS Gen2\nphysical data lake storage"]
    LAND["Landing zone\nraw Parquet files\nbatch_id folders"]
    CHK["Checkpoint storage\nSpark/Auto Loader state"]
  end

  subgraph Databricks["Azure Databricks Lakehouse"]
    UC["Unity Catalog\ncatalog, schemas, permissions, lineage"]
    JOB["Databricks Job\norchestrates pipeline tasks"]
    BRONZE["Bronze Delta Tables\nraw-ish data + ingest metadata"]
    SILVER["Silver Delta Tables\ncleaned, deduped, quality checked"]
    QUAR["Silver Quarantine Table\nbad records + failed rules"]
    AUDIT["Silver Audit Log\nrow counts, rejected rows, run status"]
    GOLD["Gold Delta Tables\nfact_sales, dim_customer, dim_date"]
    RECON["Reconciliation Check\nSilver revenue = Gold revenue"]
    SQLWH["Databricks SQL Warehouse\nserves BI queries"]
  end

  subgraph Consumption["Business Consumption"]
    PBI["Power BI\nsemantic model and dashboards"]
    USERS["Business users / hiring portfolio evidence"]
  end

  subgraph DevOps["Engineering And Deployment"]
    TF["Terraform\ncreates Azure resources"]
    DAB["Databricks Asset Bundles\ndeploys Databricks job"]
    GHA["GitHub Actions\nlint, tests, deploy checks"]
    PY["Python package\nPySpark pipeline code"]
  end

  CTL --> ADF
  KV --> ADF
  MI --> ADF
  SQL --> CPY
  ADF --> CPY
  CPY --> LAND
  ADLS --> LAND
  ADLS --> CHK

  DAB --> JOB
  PY --> JOB
  JOB --> BRONZE
  LAND --> BRONZE
  CHK --> BRONZE
  UC --> BRONZE
  BRONZE --> SILVER
  SILVER --> QUAR
  SILVER --> AUDIT
  SILVER --> GOLD
  GOLD --> RECON
  GOLD --> SQLWH
  SQLWH --> PBI
  PBI --> USERS

  TF --> SQL
  TF --> ADF
  TF --> ADLS
  TF --> KV
  TF --> UC
  GHA --> PY
  GHA --> DAB
```

## 3. What Each Tool Is

| Tool | What it is | What we use it for |
|---|---|---|
| Azure SQL | Source database | Stores the original retail operational data |
| Azure Data Factory | Data movement/orchestration service | Copies tables from Azure SQL to ADLS Gen2 |
| ADLS Gen2 | Cloud data lake storage | Physically stores raw files and checkpoints |
| Azure Databricks | Spark/lakehouse platform | Runs PySpark and creates Bronze, Silver, Gold tables |
| PySpark | Python API for Apache Spark | Transformation code |
| Delta Lake | Reliable table format on files | Gives ACID transactions, MERGE, history, schema handling |
| Unity Catalog | Governance/catalog layer | Organizes tables and manages permissions/lineage |
| Databricks SQL Warehouse | SQL query compute | Lets Power BI query Gold Delta tables |
| Power BI | BI/reporting tool | Dashboards and semantic model |
| Terraform | Infrastructure as code | Creates Azure resources consistently |
| Databricks Asset Bundles | Databricks deployment config | Deploys jobs and code to Databricks |
| GitHub Actions | CI/CD automation | Runs tests/linting and can deploy |
| Key Vault | Secret manager | Stores SQL connection string safely |

## 4. Important Concepts

### Data Lake

A data lake is storage for raw or semi-processed data files.

In this project:

```text
ADLS Gen2 = data lake
```

It stores files like Parquet and Delta files.

### Delta Lake

Delta Lake is not a separate storage account. It is a table format placed on top of data lake files.

It adds:

```text
ACID transactions
MERGE support
schema evolution
time travel
transaction log
reliable table behavior
```

In this project:

```text
Delta Lake = format used for Bronze/Silver/Gold tables
```

### Data Warehouse

A data warehouse is a structured analytics system optimized for reporting.

It usually contains cleaned and modeled data, often facts and dimensions.

In this project, the Gold layer behaves like the warehouse-style serving model:

```text
gold.fact_sales
gold.dim_customer
gold.dim_date
```

### Lakehouse

A lakehouse combines data lake storage with data warehouse-style tables and governance.

In this project:

```text
ADLS Gen2 + Delta Lake + Databricks + Unity Catalog = lakehouse
```

### Databricks Tables

Databricks tables are logical table names registered in a catalog.

The actual data is still stored as files, usually in cloud storage.

Example:

```text
Table name:
retail_dev.gold.fact_sales

Physical data:
Delta files in ADLS-managed or Databricks-managed storage
```

## 5. Where Data Comes From And Where It Goes

1. Data begins in Azure SQL.
2. ADF reads source tables from Azure SQL.
3. ADF writes Parquet files into ADLS Gen2 landing folders.
4. Databricks reads those files into Bronze Delta tables.
5. Databricks cleans Bronze into Silver Delta tables.
6. Databricks models Silver into Gold Delta tables.
7. Power BI queries Gold through Databricks SQL Warehouse.

## 6. Why Make Tables?

Files are good for storage, but tables are better for analytics.

Tables give us:

```text
SQL access
schema
permissions
lineage
history
MERGE/upsert
Power BI connectivity
easier testing
```

Instead of asking Power BI to read random Parquet files, we give it clean Gold tables.

## 7. Interview Questions And Answers

### 1. What is the goal of this project?

The goal is to build a production-style Azure Databricks lakehouse that ingests retail data from
Azure SQL, lands it in ADLS Gen2, transforms it through Bronze, Silver, and Gold Delta tables, and
serves business-ready data to Power BI.

### 2. Where does the data come from?

The data comes from the Wide World Importers sample database in Azure SQL. It represents a realistic
operational retail source system.

### 3. Why use Azure SQL as the source?

Because many companies store operational data in relational databases. Using Azure SQL makes the
project more realistic than directly uploading a CSV.

### 4. What does Azure Data Factory do in this project?

ADF copies data from Azure SQL into ADLS Gen2. It handles metadata-driven ingestion, source
connections, scheduling, and watermark-based incremental loading.

### 5. Is ADF a data lake?

No. ADF is not storage. ADF is a data movement and orchestration service.

### 6. Is ADF Delta Lake?

No. Delta Lake is a table format. ADF is a service that moves data.

### 7. Why use ADF instead of loading directly from Databricks?

ADF is commonly used in Azure for source extraction and copy pipelines. Databricks is better used
for scalable transformations, data quality, Delta MERGE, and Gold modeling.

### 8. What is ADLS Gen2?

ADLS Gen2 is Azure Data Lake Storage. It is where the data files physically live.

### 9. Is ADLS Gen2 a data warehouse?

No. ADLS Gen2 is data lake storage. A warehouse is a structured analytics layer or system built for
reporting.

### 10. Why not store everything only inside Databricks?

Databricks usually uses cloud storage underneath. In Azure projects, ADLS Gen2 is the standard
storage layer because it separates storage from compute and integrates well with Azure security,
ADF, and Databricks.

### 11. What is Delta Lake?

Delta Lake is a storage table format that adds reliability to data lake files. It supports ACID
transactions, MERGE, schema enforcement, schema evolution, and time travel.

### 12. Is Delta Lake the same as a data lake?

No. A data lake is the storage area. Delta Lake is a table format used on top of files in the data
lake.

### 13. What is a lakehouse?

A lakehouse combines low-cost data lake storage with warehouse-style tables, governance, and
analytics performance. In this project, ADLS Gen2 plus Delta Lake plus Databricks forms the
lakehouse.

### 14. What is Bronze?

Bronze is the raw ingestion layer. It stores source data with technical metadata such as batch ID,
ingestion timestamp, source system, and source file.

### 15. Why not clean data directly in Bronze?

Bronze should preserve the original landed data as much as possible. This helps with replay,
debugging, lineage, and auditability.

### 16. What is Silver?

Silver is the cleaned and validated layer. It deduplicates records, applies quality rules, merges
latest records, and quarantines invalid rows.

### 17. What is Gold?

Gold is the business-ready layer. It contains modeled tables such as facts and dimensions that are
easy for Power BI and analysts to use.

### 18. Why make fact and dimension tables?

Fact and dimension tables make reporting easier, faster, and clearer. Facts store business events
like sales. Dimensions store descriptive context like customers and dates.

### 19. What is fact_sales?

`fact_sales` is the main Gold table for sales analytics. It contains invoice line data, quantities,
unit prices, dates, customers, products, and calculated revenue.

### 20. What is dim_customer?

`dim_customer` is a customer dimension table. It stores customer attributes and tracks customer
changes over time using SCD Type 2 logic.

### 21. What is SCD Type 2?

SCD Type 2 keeps historical versions of dimension records. If a customer changes category, we keep
the old version and add a new current version.

### 22. Why is SCD Type 2 useful?

It lets reports answer historical questions correctly. For example, what was revenue when the
customer belonged to their old category?

### 23. What is Unity Catalog?

Unity Catalog is Databricks governance. It manages catalogs, schemas, tables, permissions, and
lineage.

### 24. What is a catalog?

A catalog is the top-level namespace for Databricks data objects. A table name like
`retail_dev.gold.fact_sales` means catalog `retail_dev`, schema `gold`, table `fact_sales`.

### 25. What is Databricks SQL Warehouse?

Databricks SQL Warehouse is compute for SQL queries. Power BI can connect to it to query Gold Delta
tables.

### 26. Why use Power BI only after Gold?

Power BI should use clean business-ready data. Bronze is too raw, and Silver is still more of an
engineering layer. Gold is designed for reporting.

### 27. Why use Terraform?

Terraform creates cloud resources in a repeatable way. Instead of manually clicking everything in
Azure, we define infrastructure as code.

### 28. Why use Databricks Asset Bundles?

Databricks Asset Bundles deploy the Databricks job and related configuration from the repo. This is
more professional than manually creating jobs in the UI.

### 29. Why use Python scripts instead of Databricks notebooks?

Python scripts are easier to test, package, version control, and deploy as jobs. Notebooks are good
for exploration, but scripts are stronger for production-style pipelines.

### 30. Are we mixing too many tools?

No. Each tool has a clear role: Azure SQL is the source, ADF moves data, ADLS stores data, Databricks
transforms data, Delta Lake makes reliable tables, Unity Catalog governs data, Power BI reports data,
Terraform deploys infrastructure, and GitHub Actions validates code.

## 8. Living Study Notes From Our Walkthrough

This section is updated as we learn the project step by step.

### Source, Storage, And Pipeline Direction

```text
Azure SQL -> ADF -> ADLS Gen2 -> Bronze -> Silver -> Gold -> Power BI
```

Data does not move backward from Gold to Silver or Bronze. When new source data arrives, the pipeline
runs forward again.

### Azure SQL

Azure SQL is the operational source database for this project. It is where the company application
would already store business transactions such as orders, invoices, customers, and products.

We do not use Azure SQL as the analytics layer because heavy reporting can slow the operational
database, operational schemas are not designed for BI, and we often need cleaned historical reporting
tables outside the source system.

### ADLS Gen2

ADLS Gen2 is the cloud data lake storage. It physically stores files.

It can store raw files such as Parquet, CSV, JSON, logs, images, and also Delta table files. ADLS is
storage, not compute.

### Azure Data Factory

ADF is the data movement and orchestration service. In this project it copies new or changed rows
from Azure SQL to ADLS Gen2.

ADF is not a data lake, not Delta Lake, and not a compute engine for PySpark transformations. Its job
is ingestion.

### Watermark

Watermark is used on the ADF/Azure SQL side.

It answers:

```text
Which source rows are new or changed since the last successful copy?
```

Example:

```text
last_watermark = 2026-07-23 01:00
ADF copies rows where LastEditedWhen > 2026-07-23 01:00
```

Watermark tracks source database progress. It does not track Spark file processing.

### Batch ID

A batch ID groups one pipeline run.

Example:

```text
batch_id=2026-07-23T01:00:00Z
```

Each batch can have a different number of rows because each day or hour may have a different amount
of source activity. That is normal.

### Checkpoint

Checkpoint is used on the Databricks/Spark side.

It answers:

```text
Which ADLS files has Spark already processed?
```

Checkpoint is pipeline memory for Spark/Auto Loader. It helps avoid reprocessing the same files after
a rerun or failure.

Simple difference:

```text
Watermark tracks database rows.
Checkpoint tracks lake files/Spark progress.
```

### Bronze Layer

Bronze reads landed files from ADLS and writes raw-ish Delta tables with technical metadata.

Bronze adds columns such as:

```text
_ingest_ts
_batch_id
_source_system
_source_file
```

Bronze is useful for traceability, replay, debugging, and audit.

### Silver Layer

Silver reads Bronze for the current batch, deduplicates records, applies quality rules, quarantines
bad rows, and upserts valid rows into clean Delta tables.

Silver usually cleans each entity separately. A Delta MERGE in Silver means upsert into the same
target table, not joining all source tables together.

### Business Key

A business key identifies a real business record.

Examples:

```text
CustomerID identifies a customer.
OrderID identifies an order.
InvoiceID identifies an invoice.
```

A primary key is a database constraint. A business key is the real-world identifier used by the
pipeline to match records.

### Gold Layer

Gold reads clean Silver tables and creates business-friendly reporting tables.

In this project Gold creates:

```text
gold.dim_customer
gold.fact_sales
gold.dim_date
```

Gold is the layer Power BI should use.

### Fact Table

A fact table stores business events and measurements.

Example:

```text
fact_sales = invoice line sale events, quantity, unit price, revenue
```

### Dimension Table

A dimension table stores descriptive context used to filter or explain facts.

Examples:

```text
dim_customer = customer name/category/history
dim_date = date/month/year filters
```

Simple BI idea:

```text
Fact gives the numbers.
Dimensions explain or slice the numbers.
```

### SCD Type 2

SCD Type 2 keeps historical versions of dimension rows.

If a customer changes category, Gold does not simply overwrite the old row. It expires the old row
and inserts a new current row.

This helps historical reporting stay accurate.

### Delta Lake

Delta Lake is not a separate storage service.

Delta Lake is a table format on top of data lake files. A Delta table is made of:

```text
Parquet data files
_delta_log transaction log
```

Delta Lake adds warehouse-style reliability to data lake files:

```text
ACID transactions
MERGE/update/delete
schema enforcement
schema evolution
time travel
consistent reads
```

### Lakehouse

A lakehouse is an architecture, not one physical storage box.

In this project:

```text
ADLS Gen2 + Delta Lake + Databricks + Unity Catalog = lakehouse
```

The lakehouse uses cheap/flexible data lake storage but adds reliable table behavior and BI-friendly
access.

### Databricks

Databricks is the platform/engine that runs Spark, writes Delta tables, manages jobs, and provides
SQL access for BI.

Databricks is compute and platform. The table data is stored as files in cloud storage or
Databricks-managed cloud storage.

### Databricks Cluster

A cluster is the compute that runs Databricks code.

It contains the Spark runtime plus machines with CPU and memory.

Simple version:

```text
Cluster = rented computers that run Spark/PySpark/SQL jobs.
```

Cost rule:

```text
Cluster running = compute cost.
Cluster stopped = no cluster compute cost.
```

### Blob

Blob means Binary Large Object. In Azure, Blob Storage means object/file storage.

ADLS Gen2 is built on Azure Blob Storage with data lake features such as hierarchical namespace.

Simple version:

```text
Azure Blob Storage = general file/object storage.
ADLS Gen2 = Blob Storage with data lake features.
```

### Terraform

Terraform is infrastructure as code. It creates cloud resources from code instead of manual clicking.

Terraform is not storage and not a transformation engine. It is a provisioning tool.

### Resource Group

A resource group is a project container/folder in Azure.

For this project, it contains resources such as storage, SQL, ADF, Key Vault, Databricks, monitoring,
and alerts.

### Terraform Variables

The file `terraform.tfvars` fills in values Terraform needs.

Examples:

```text
subscription_id = which Azure subscription to use
environment = dev/test/prod label
location = Azure region such as eastus
expires_on = cleanup tracking tag
sql_admin_login = SQL admin username
alert_email = where operational alerts go
```

The SQL password is not stored in `terraform.tfvars`; it should be passed as a secret environment
variable.

### Azure Resources In This Project

```text
Resource Group
  contains project resources

Azure SQL Server + WideWorldImporters
  stores source retail data

Key Vault
  stores SQL connection secret

ADF
  reads SQL secret from Key Vault
  copies SQL data into ADLS landing

ADLS landing container
  stores raw copied Parquet files

ADLS checkpoints container
  stores Spark progress

Databricks
  reads landing files
  writes Bronze/Silver/Gold Delta tables

Log Analytics
  stores ADF logs

ADF failure alert
  emails us if ingestion fails
```

### Azure Resource Providers

Azure resource providers are service namespaces that must be registered in a subscription before
Azure can create certain resource types.

Examples:

```text
Microsoft.Compute
Microsoft.Storage
Microsoft.Sql
Microsoft.DataFactory
Microsoft.Databricks
Microsoft.KeyVault
Microsoft.OperationalInsights
Microsoft.Insights
```

When Terraform plans or applies Azure infrastructure, it may need these providers registered first.
Registering a provider does not create billable resources by itself; it enables the subscription to
use that Azure service.

### Region Restrictions On Free/New Subscriptions

New or free Azure subscriptions can be restricted from creating certain services in some regions.

In this project, Azure SQL Server creation was blocked in several regions with a
`ProvisioningDisabled` error. The rest of the platform was created in `eastus`, but Azure SQL worked
in `canadacentral`, so the SQL source database is in Canada Central while the lakehouse platform
resources remain in East US.

This is acceptable for a practice project. In a real production project, teams usually keep related
resources in the same region unless there is a deliberate cross-region design.

### ETL Or ELT

This project is mostly ELT:

```text
Extract = ADF reads Azure SQL
Load = ADF writes raw data to ADLS
Transform = Databricks builds Bronze/Silver/Gold
```

Do not say ETL is simply old. Better interview wording:

```text
This project follows an ELT lakehouse pattern because raw data is landed first and transformed later
in Databricks.
```

## 9. Extra Practice Questions

### 31. What is the difference between ADLS Gen2, Delta Lake, and Databricks?

ADLS Gen2 is the storage where files live. Delta Lake is the reliable table format on top of those
files. Databricks is the compute/platform that reads, writes, transforms, and queries the data.

### 32. What is the difference between watermark and checkpoint?

Watermark tracks source database progress for ADF, usually by `LastEditedWhen`. Checkpoint tracks
Spark/Auto Loader progress over files in ADLS.

### 33. Does Bronze move data out of ADLS?

No. Bronze reads/copies from ADLS landing files and writes Bronze Delta tables. The original landing
files remain.

### 34. Where are Databricks tables stored?

Databricks tables have logical names in the catalog, but their data is stored physically as files in
cloud storage or Databricks-managed cloud storage. Delta tables are Parquet files plus `_delta_log`.

### 35. Why do we create tables instead of only keeping files?

Tables provide schema, SQL access, governance, lineage, MERGE/upsert support, history, and BI
connectivity.

### 36. What does a Databricks cluster do?

A cluster provides compute resources to run Spark, PySpark, Spark SQL, Delta operations, notebooks,
and jobs.

### 37. Is ADLS Gen2 compute or storage?

ADLS Gen2 is storage. It stores files. It does not execute PySpark transformations by itself.

### 38. Why not connect Power BI directly to Azure SQL?

Direct reporting on an operational database can hurt application performance, expose source systems
too broadly, and make analytics harder because operational schemas are not designed for reporting.

### 39. What does Gold add that Silver does not?

Gold turns clean data into business-ready models such as facts, dimensions, KPIs, and BI-friendly
tables.

### 40. What is the difference between a fact and a dimension?

A fact table stores business events and measurements. A dimension table stores descriptive context
used to filter or explain the facts.

### 41. What is an Azure resource provider?

An Azure resource provider is a namespace that enables a subscription to create a category of Azure
resources. For example, `Microsoft.Storage` enables storage accounts and `Microsoft.Databricks`
enables Azure Databricks workspaces.

### 42. Does registering an Azure resource provider create cost?

No. Registration only enables the service type in the subscription. Cost starts when actual resources
such as storage accounts, SQL databases, or Databricks clusters are created and used.

### 43. Why did Azure SQL use Canada Central while other resources used East US?

The free/new Azure subscription restricted SQL Server provisioning in several tested regions. Canada
Central allowed SQL provisioning, so we used it for the Azure SQL source database while keeping the
rest of the platform resources in East US.

## 10. Deployed Azure Resources Cheat Sheet

### Resource Group: `rg-retail-lakehouse-dev`

The project container in Azure. It groups the project's storage, ADF, Databricks, SQL, Key Vault,
monitoring, and alert resources so they are easy to find, manage, and destroy later.

### Storage Account / ADLS Gen2: `retaillhr25fh9`

The cloud data lake storage. It stores files for the lakehouse, including raw landing files and Spark
checkpoint files.

### ADLS Containers: `landing`, `checkpoints`

`landing` stores raw Parquet files copied by ADF from Azure SQL.

`checkpoints` stores Spark/Auto Loader progress so Databricks knows which files it already processed.

### Data Factory: `adf-retail-dev-r25fh9`

The ingestion/orchestration service. It contains the metadata-driven pipeline that copies changed
rows from Azure SQL into ADLS.

### Databricks Workspace: `dbw-retail-dev-r25fh9`

The Databricks environment where Spark jobs, clusters, Unity Catalog tables, and SQL access will
live.

### Databricks URL: `adb-7405615278903169.9.azuredatabricks.net`

The web address for opening the Databricks workspace.

### Key Vault: `retail-lh-kv-r25fh9`

The secret store. It will hold the SQL connection string so ADF can connect to Azure SQL without
hardcoding a password in pipeline code.

### SQL Server: `sql-retail-cc-r25fh9.database.windows.net`

The Azure SQL logical server. It hosts the source database for this project.

### SQL Database: `WideWorldImporters`

The source retail database for this project. It was created first as an empty shell by Terraform,
then populated by importing Microsoft's WideWorldImporters BACPAC sample database.

### Log Analytics: `law-retail-dev-r25fh9`

The central log store for operational monitoring. ADF logs are sent here.

### ADF Failure Alert: `adf-pipeline-failure`

An Azure Monitor alert that checks for failed ADF pipeline runs and sends an email if ingestion
fails.

### Cost Notes

The biggest project cost risks are Databricks compute/SQL warehouses and Azure SQL while it exists.
The Databricks workspace by itself is not the same as a running cluster, but clusters and SQL
warehouses must be stopped when not in use. ADLS and Key Vault are usually low cost for this project,
but they are still Azure resources.

## 11. Source Database Import Checkpoint

### 44. What did we just import into Azure SQL?

We imported the WideWorldImporters sample database into our Azure SQL database. This gives the
project a realistic operational retail source system with schemas such as `Sales`, `Warehouse`,
`Purchasing`, and `Application`.

### 45. Why did we import a BACPAC file?

A BACPAC is a portable package containing a database schema plus data. Instead of manually creating
tables and inserting rows, we used SqlPackage to restore a ready-made sample operational database
into Azure SQL.

### 46. Did this create Bronze tables?

No. These are source-system tables inside Azure SQL. Bronze tables will be created later in
Databricks/Delta Lake after ADF copies source data into ADLS landing.

### 47. Why did the import take so long?

We used a low-cost Azure SQL tier to protect credits. Importing a database creates schemas, loads
rows, and rebuilds indexes/constraints. A bigger SQL tier would be faster but would cost more while
it is running.

### 48. What tables did we verify after the import?

We confirmed these source tables have data:

- `Sales.Customers`: 663 rows
- `Sales.Orders`: 73,595 rows
- `Sales.OrderLines`: 231,412 rows
- `Sales.Invoices`: 70,510 rows
- `Sales.InvoiceLines`: 228,265 rows
- `Warehouse.StockItems`: 227 rows

### 49. Why do we need these source tables if we will make Bronze tables later?

Azure SQL represents the company's operational system. Bronze represents the first lakehouse copy
of that operational data after ingestion. In real companies, we avoid running heavy analytics
directly on operational databases because it can affect applications, security, and performance.

## 12. ADF Control Table Checkpoint

### 50. What is `dbo.IngestionControl`?

`dbo.IngestionControl` is a metadata/control table inside Azure SQL. It tells ADF which source
tables to copy, what primary key each table has, which watermark column to use, and where to write
the copied files in ADLS landing.

### 51. Why do we use a control table instead of hardcoding table names in ADF?

A control table makes the pipeline metadata-driven. Instead of building one separate pipeline for
every source table, ADF can read this table and loop through the enabled rows. This is closer to how
real engineering teams build scalable ingestion pipelines.

### 52. Which source tables are enabled for ingestion?

The current enabled source entities are:

- `Sales.Customers` -> `customers`
- `Sales.Orders` -> `orders`
- `Sales.OrderLines` -> `order_lines`
- `Sales.Invoices` -> `invoices`
- `Sales.InvoiceLines` -> `invoice_lines`
- `Warehouse.StockItems` -> `stock_items`

### 53. Why is `last_watermark` currently `1900-01-01`?

That old date means "copy everything newer than the beginning." The first ADF run will act like an
initial full-ish load. After a successful run, the watermark moves forward so the next run only
copies newer or changed rows.

### 54. What is `dbo.AdvanceIngestionWatermark`?

It is a stored procedure that updates `last_watermark` after a table has been copied successfully.
This prevents the next run from copying the same old rows again.

### 55. How exactly does ADF use the control table in this project?

ADF uses the control table in this order:

1. `Lookup enabled entities` reads enabled rows from `dbo.IngestionControl`.
2. `For each entity` loops through those rows.
3. `Copy incremental batch` builds a query for each table using its schema, table name, and
   watermark column.
4. The copied rows are written as Parquet files into ADLS `landing`.
5. `Advance watermark after success` runs `dbo.AdvanceIngestionWatermark` only after that table copy
   succeeds.

### 56. What SQL query does ADF create from the control table?

For a row like `Sales.Orders`, ADF builds a query like:

```sql
SELECT *
FROM [Sales].[Orders]
WHERE [LastEditedWhen] > '1900-01-01'
```

After the first successful copy, `last_watermark` moves forward. The next run uses the newer
watermark instead of `1900-01-01`.

### 57. Where can I see the ADF control-table logic in the project files?

The SQL table/procedure logic is here:

`C:\Users\Ali\Desktop\Databricks projects\project 1\sql\control_table.sql`

The ADF pipeline logic that reads this control table is here:

`C:\Users\Ali\Desktop\Databricks projects\project 1\adf\pipeline_metadata_incremental.json`

### 58. Is `dbo.IngestionControl` business data?

No. It is operational metadata for the pipeline. Business data is things like customers, orders, and
invoices. Pipeline metadata is data about the ingestion process itself.

## 13. Key Vault and Secret Permissions Checkpoint

### 59. Why do we store the SQL password in Key Vault instead of directly in ADF?

Because the ADF pipeline should contain logic, not secrets. If the password is hardcoded in ADF,
anyone who can view/export the pipeline definition could accidentally see or leak it. With Key
Vault, the password is stored separately and ADF reads it securely at runtime.

### 60. What secret does ADF expect in this project?

ADF expects a Key Vault secret named:

`wwi-sql-connection-string`

The ADF linked service `ls_wwi_azure_sql` reads that secret from Key Vault and uses it to connect to
the `WideWorldImporters` Azure SQL database.

### 61. Why can I own the Azure resources but still not view/create Key Vault secrets?

Key Vault has a separate data-plane permission model. Being able to manage the Key Vault resource
does not automatically mean you can list, read, create, or edit the secrets inside it. For that, the
user needs a Key Vault secret role such as `Key Vault Secrets Officer`.

### 62. Which Key Vault role is useful for this learning project?

For managing secrets manually in the portal, use `Key Vault Secrets Officer` on the project Key
Vault. ADF only needs `Key Vault Secrets User`, because it should read secrets but not manage them.

## 14. Beginner Operator Manual: How to Navigate This Kind of Azure/Data Project

This section is a practical manual for building similar projects manually before fully relying on
Terraform. The goal is to understand what each screen is for, what buttons matter, and what a normal
data engineering project flow looks like.

### 63. What is the usual project flow in Azure + ADF + Databricks?

A common beginner-friendly flow is:

1. Create a resource group to hold the project.
2. Create or connect to a source system, such as Azure SQL Database.
3. Create storage, usually ADLS Gen2, for the data lake.
4. Create containers/folders inside ADLS, such as `landing`, `bronze`, `silver`, `gold`, and
   `checkpoints`.
5. Create Key Vault for secrets such as database connection strings.
6. Create ADF for ingestion/orchestration.
7. In ADF, create linked services to connect to SQL, ADLS, and Key Vault.
8. In ADF, create datasets that describe source/sink data shapes or locations.
9. In ADF, create pipelines to move/copy data into ADLS.
10. Create/open Databricks workspace.
11. Create Databricks compute/cluster only when needed.
12. In Databricks, read landing files and create Bronze Delta tables.
13. Clean/validate data into Silver Delta tables.
14. Model business/reporting tables into Gold Delta tables.
15. Connect Power BI or Databricks SQL to Gold tables.
16. Add monitoring, alerts, schedules, documentation, and cleanup/cost controls.

### 64. What is a resource group and why do we start there?

A resource group is the project folder in Azure. It does not store data itself. It groups related
resources so you can find, monitor, tag, and delete them together.

For this project:

`rg-retail-lakehouse-dev`

Inside it we keep SQL, ADLS, ADF, Databricks, Key Vault, monitoring, and alerts.

### 65. What should I usually check inside a resource group?

Open the resource group and check:

- `Overview`: list of all resources in the project.
- `Activity log`: who/what changed resources.
- `Access control (IAM)`: permissions and roles.
- `Deployments`: Terraform/ARM deployment history.
- Individual resources: SQL, Storage, ADF, Key Vault, Databricks, Log Analytics.

If something is missing, the resource group is the first place to look.

### 66. How do I navigate Azure SQL in the portal?

Usual path:

1. Azure Portal
2. Resource group
3. SQL database, for example `WideWorldImporters`
4. `Query editor`
5. Login using SQL authentication
6. Open schemas/tables in the left Explorer
7. Run small test queries

Useful beginner queries:

```sql
SELECT TOP 10 *
FROM Sales.Customers;

SELECT COUNT(*)
FROM Sales.Orders;

SELECT *
FROM dbo.IngestionControl;
```

### 67. What is the difference between SQL Server and SQL Database in the portal?

SQL Server is the logical host/address. It controls networking, firewall rules, admin login, and can
host multiple databases.

SQL Database is the actual database containing tables, schemas, views, and stored procedures.

In this project:

- SQL Server: `sql-retail-cc-r25fh9.database.windows.net`
- SQL Database: `WideWorldImporters`

### 68. What SQL screens do I usually use?

Common SQL database screens:

- `Overview`: status, server name, pricing tier.
- `Query editor`: inspect/query tables.
- `Connection strings`: copy connection string template.
- `Firewall/networking`: usually on the SQL Server, allows your laptop/ADF/services to connect.
- `Metrics`: CPU, DTU/vCore, storage, connections.

### 69. How do I navigate ADLS/storage in the portal?

Usual path:

1. Resource group
2. Storage account / ADLS Gen2
3. `Data storage`
4. `Containers`
5. Open containers such as `landing` or `checkpoints`
6. Browse folders/files

In this project:

- Storage account: `retaillhr25fh9`
- `landing`: ADF writes copied Parquet files here.
- `checkpoints`: Databricks stores streaming/Auto Loader progress here.

### 70. What are containers and folders in ADLS?

A container is a top-level storage area, like a bucket.

A folder is a path inside that container.

Example:

`landing/wwi/orders/batch_id=batch_001/`

Here:

- `landing` = container
- `wwi/orders/batch_id=batch_001/` = folder path
- Parquet files live inside that folder

### 71. How do I navigate Key Vault in the portal?

Usual path:

1. Resource group
2. Key Vault
3. `Objects`
4. `Secrets`
5. `Generate/Import` to create a secret
6. `Access control (IAM)` if you need RBAC permissions

In this project:

- Key Vault: `retail-lh-kv-r25fh9`
- Secret: `wwi-sql-connection-string`

### 72. What Key Vault buttons/screens matter most?

Useful Key Vault screens:

- `Secrets`: create/view versions of secret values.
- `Access control (IAM)`: assign roles like `Key Vault Secrets Officer`.
- `Access policies`: older permission model; not used here because this vault uses RBAC.
- `Activity log`: see permission/resource changes.

### 73. How do I navigate ADF Studio?

Usual path:

1. Resource group
2. Data Factory
3. Click `Launch studio`

Main ADF Studio buttons on the left:

- `Author` pencil icon: build/edit pipelines, datasets, data flows.
- `Monitor` graph icon: see pipeline runs, activity runs, errors, durations.
- `Manage` toolbox icon: linked services, integration runtimes, triggers, global parameters.

### 74. What is `Author` in ADF Studio?

`Author` is where you build pipeline logic.

Common things inside Author:

- `Pipelines`: workflows such as `pl_metadata_incremental_copy`.
- `Datasets`: reusable source/sink definitions such as SQL table or Parquet landing files.
- `Data flows`: visual transformations; we are not mainly using these because Databricks will do
  transformation.

Use Author when you want to edit or manually trigger a pipeline.

### 75. What is `Manage` in ADF Studio?

`Manage` is where you configure connections and runtime settings.

Common things inside Manage:

- `Linked services`: connections to SQL, ADLS, Key Vault, APIs, etc.
- `Integration runtimes`: compute/network bridge used by ADF to move data.
- `Triggers`: schedules or event-based starts.

In this project, the important linked services are:

- `ls_key_vault`
- `ls_wwi_azure_sql`
- `ls_retail_adls`

### 76. What is `Monitor` in ADF Studio?

`Monitor` is where you check what happened after a pipeline runs.

Common things to inspect:

- Pipeline status: `Succeeded`, `Failed`, `In progress`.
- Activity status: which exact activity failed or succeeded.
- Input/output details: row counts, file paths, error messages.
- Duration: how long each activity took.

When something fails, `Monitor` is usually the first place to debug.

### 77. What is a linked service in ADF?

A linked service is a connection definition. It tells ADF how to connect to another system.

Examples:

- Azure SQL linked service = how to connect to source database.
- ADLS linked service = how to write files to the data lake.
- Key Vault linked service = where to retrieve secrets from.

Linked services answer: "Where is the system and how do I authenticate?"

### 78. What is a dataset in ADF?

A dataset describes data inside a linked service.

If linked service is the building address, dataset is the room/table/file path inside that building.

Examples:

- `ds_wwi_table`: a parameterized Azure SQL table.
- `ds_landing_parquet`: parameterized Parquet location in ADLS.

Datasets answer: "Which table or file path are we reading/writing?"

### 79. What is a pipeline in ADF?

A pipeline is the workflow. It connects activities together in order.

In this project:

`pl_metadata_incremental_copy`

This pipeline:

1. Reads `dbo.IngestionControl`.
2. Loops through each enabled source table.
3. Copies changed rows from Azure SQL.
4. Writes Parquet files into ADLS landing.
5. Advances the watermark after successful copy.

### 80. What is `Trigger now` in ADF?

`Trigger now` manually starts a pipeline run. It is useful while developing/testing.

Later, a production pipeline usually uses a scheduled trigger, for example daily at 1 AM, or an
event trigger when files arrive.

For this project, the first manual run uses:

`batch_id = batch_001`

### 81. What should I check after running an ADF pipeline?

Check in this order:

1. ADF Studio -> `Monitor` -> pipeline run status.
2. Open the pipeline run and inspect activity statuses.
3. Check copy activity output for row counts.
4. Check ADLS `landing` container to confirm Parquet files were created.
5. Check `dbo.IngestionControl` to confirm watermarks moved forward.

### 82. How do I navigate Databricks workspace?

Usual path:

1. Resource group
2. Azure Databricks workspace
3. `Launch workspace`

Common Databricks areas:

- `Workspace`: notebooks, repos, project files.
- `Compute`: clusters/SQL warehouses.
- `Catalog`: Unity Catalog schemas, tables, volumes.
- `Workflows`: jobs/pipelines scheduled inside Databricks.
- `SQL`: SQL editor, dashboards, queries.

### 83. What is Databricks Compute?

Compute is the machine power that runs code. In Databricks this usually means clusters or SQL
warehouses.

Important: the Databricks workspace existing does not mean compute is running. Cost increases when
clusters/warehouses run.

### 84. What is Databricks Catalog?

Catalog is where Databricks organizes governed data objects: catalogs, schemas, tables, views, and
volumes.

Common hierarchy:

`catalog.schema.table`

Example later:

`retail_dev.bronze.orders`

### 85. What will we do in Databricks after ADF lands files?

After ADF writes Parquet files into ADLS landing, Databricks will:

1. Read landing files.
2. Create Bronze Delta tables.
3. Clean/deduplicate into Silver Delta tables.
4. Build Gold fact/dimension tables.
5. Make data ready for SQL/Power BI reporting.

### 86. Why learn the portal/manual way before Terraform?

Manual practice teaches what the resources actually are and where to debug them. Terraform teaches
how to recreate the same resources consistently with code.

Best learning order:

1. Build manually once to understand the screens and concepts.
2. Read the Terraform and connect it to what you saw manually.
3. Use Terraform for repeatable professional deployments.
4. Keep using the portal for inspection, monitoring, and debugging.

### 87. Why are we typing `batch_001` manually right now?

We are manually entering `batch_001` because this is our first learning run. It makes the output
easy to recognize in ADLS:

`landing/wwi/orders/batch_id=batch_001/`

This helps us connect the ADF pipeline run to the files it created.

### 88. Should batch IDs be manual in a real project?

Usually no. In a real automated pipeline, ADF should generate a unique batch ID automatically using
something like the pipeline run ID or current timestamp.

Examples:

- `@pipeline().RunId`
- `@formatDateTime(utcNow(),'yyyyMMdd_HHmmss')`

Manual batch IDs are good for learning, but automatic batch IDs are better for production because
humans should not need to remember whether the next run is `batch_002` or `batch_003`.

### 89. What improvement should we make later?

Later, after we understand the full pipeline manually, update the ADF pipeline so `batch_id` is
generated automatically instead of typed manually during `Trigger now`.

## 15. First ADF Failure and Debugging Checkpoint

### 90. Why did the first ADF pipeline run fail?

The pipeline failed because the control table said every source table used `LastEditedWhen` as its
watermark column, but two source tables did not have that column:

- `Sales.Customers`
- `Warehouse.StockItems`

ADF generated a query using `LastEditedWhen`, SQL rejected it, and the copy activity failed with:

`Invalid column name 'LastEditedWhen'`

### 91. Was this an ADF connection problem?

No. The ADF connections were working. The failure happened after ADF connected successfully and tried
to run a SQL query with a wrong column name.

### 92. How did we diagnose it?

We checked the actual source table columns in Azure SQL and compared them with the metadata in
`dbo.IngestionControl`.

The fix was:

- use `ValidFrom` for `Sales.Customers`
- use `ValidFrom` for `Warehouse.StockItems`
- keep `LastEditedWhen` for orders, order lines, invoices, and invoice lines

### 93. What happened because the pipeline partially failed?

ADF copied some tables successfully before one inner copy activity failed. Those successful table
copies advanced their watermarks, while the failed tables stayed at the old watermark.

That creates an inconsistent first run, so we reset all watermarks back to `1900-01-01` before
rerunning the pipeline cleanly.

### 94. What should we remember about metadata-driven pipelines?

Metadata-driven pipelines are powerful, but the metadata must match the real source schema. A wrong
table name, primary key, or watermark column can break the pipeline even if all connections are
successful.

### 95. What should a production pipeline do after partial failure?

A production-grade pipeline should track batch status per table, avoid advancing watermarks until a
safe point, and make retries/idempotency clear. For learning, we manually reset watermarks and clean
or ignore the failed batch output before rerunning.

### 96. Why did we create `dbo.vw_Ingest_Customers`?

`Sales.Customers` contains a SQL Server `geography` column named `DeliveryLocation`. Some tools and
file formats do not handle SQL spatial types cleanly during generic SQL-to-Parquet copy operations.

To make ingestion safer, we created a source view:

`dbo.vw_Ingest_Customers`

The view keeps the useful customer columns but excludes `DeliveryLocation`. ADF now copies from the
view while still writing the output to the `customers` landing folder.

### 97. Is using a source view a bad shortcut?

No. Source views are common in data engineering. They let us shape source data for ingestion without
changing the original operational table. A view can exclude unsupported columns, rename fields,
standardize types, or apply safe filters before data lands in the lake.

### 98. What did we reset before rerunning the pipeline?

Because the earlier run partially succeeded, we reset all `dbo.IngestionControl.last_watermark`
values back to `1900-01-01`. This makes the next run behave like a clean first ingestion run again.

## 16. First Successful ADF Ingestion Checkpoint

### 99. What happened in the first successful ADF pipeline run?

The ADF pipeline `pl_metadata_incremental_copy` succeeded. It copied the enabled source entities
from Azure SQL into ADLS landing as Parquet files and then advanced their watermarks.

### 100. Which source entities succeeded?

All 6 enabled ingestion entities succeeded:

- `dbo.vw_Ingest_Customers` -> `customers`
- `Sales.Orders` -> `orders`
- `Sales.OrderLines` -> `order_lines`
- `Sales.Invoices` -> `invoices`
- `Sales.InvoiceLines` -> `invoice_lines`
- `Warehouse.StockItems` -> `stock_items`

### 101. How do we know the ingestion really succeeded?

We checked two signals:

1. ADF Monitor showed the pipeline status as `Succeeded`.
2. `dbo.IngestionControl.last_watermark` moved forward for all 6 entities.

The watermarks after success were:

- `customers`: `2016-05-07T00:00:00`
- `invoice_lines`: `2016-05-31T12:00:00`
- `invoices`: `2016-05-31T12:00:00`
- `order_lines`: `2016-05-31T12:00:00`
- `orders`: `2016-05-31T12:00:00`
- `stock_items`: `2016-05-31T23:12:00`

### 102. What should we check after ADF succeeds?

After ADF succeeds, check ADLS landing to confirm the Parquet output folders exist. The expected path
pattern is:

`landing/wwi/<table_folder>/batch_id=<batch_id>/`

Example:

`landing/wwi/orders/batch_id=batch_002/`

This proves the source data has physically landed in the data lake.

## 17. Databricks Access to ADLS Checkpoint

### 103. Why did we create a Databricks Access Connector in Azure?

ADF and Databricks are different services. ADF already had permission to write files into ADLS, but
Databricks also needs its own Azure identity before it can read/write those files.

The Azure Databricks Access Connector gives Databricks a managed identity in Azure.

In this project:

`ac-dbw-retail-dev-r25fh9`

### 104. What permission did we give the Access Connector?

We gave the Access Connector this Azure role on the ADLS storage account:

`Storage Blob Data Contributor`

Storage account:

`retaillhr25fh9`

This allows Databricks, through that connector identity, to read and write files in the data lake.

### 105. What is a Databricks storage credential?

A storage credential is a Unity Catalog object that tells Databricks which cloud identity to use
when accessing cloud storage.

In this project:

`cred_retail_adls`

It points to the Azure Access Connector resource ID:

`/subscriptions/b7f77bca-f438-4ac5-997a-6cccac194c4f/resourceGroups/rg-retail-lakehouse-dev/providers/Microsoft.Databricks/accessConnectors/ac-dbw-retail-dev-r25fh9`

### 106. Is the storage credential the storage itself?

No. ADLS is the storage. The storage credential is the permission/identity object Databricks uses
to access that storage.

Simple mental model:

- ADLS = the locked warehouse where files live.
- Access Connector = Databricks' Azure identity card.
- Azure IAM role = permission written on the warehouse door.
- Storage Credential = Databricks registering that identity card inside Unity Catalog.

### 107. What comes after a storage credential?

After creating the storage credential, we create an external location. The external location maps a
Databricks name to a real ADLS path, such as:

`abfss://landing@retaillhr25fh9.dfs.core.windows.net/wwi`

The storage credential answers: "Who can access storage?"

The external location answers: "Which storage path are we talking about?"

### 108. What is `extloc_retail_landing`?

`extloc_retail_landing` is a Unity Catalog external location that points to our ADF landing folder
in ADLS:

`abfss://landing@retaillhr25fh9.dfs.core.windows.net/wwi`

It uses the storage credential:

`cred_retail_adls`

This means Databricks can access the landing files using governed Unity Catalog permissions instead
of unmanaged ad-hoc storage access.

### 109. What does the external location validation test?

Databricks checks whether it can:

- read the path
- list files/folders
- write test data
- delete test data
- confirm the path exists
- confirm ADLS hierarchical namespace is enabled

If these pass, Databricks has the basic storage access it needs.

### 110. What does "File Events Permissions Not Verified" mean?

File events are optional Azure/Event Grid resources that help Databricks Auto Loader discover new
files more efficiently. They can reduce storage listing work and improve ingestion performance for
large production workloads.

In our project, the basic read/list/write/delete checks passed, but the managed identity did not
have all extra permissions needed to provision file events.

### 111. Is it okay to force-create the external location without file events?

Yes, for this learning project. Databricks can still read the landing files by listing the directory.
That is slower than file events at large scale, but totally fine for our small practice dataset.

Later improvement: add the extra file-events roles if we want to make the ingestion setup more
production-like.

## 18. Restart Recap After Break

### 112. Where is the project currently?

We have completed the source-to-landing ingestion part of the project:

`Azure SQL -> ADF -> ADLS landing`

The next phase is:

`ADLS landing -> Databricks Bronze Delta tables`

### 113. What Azure resources already exist?

The main resource group is:

`rg-retail-lakehouse-dev`

Important resources:

- Azure SQL source server: `sql-retail-cc-r25fh9.database.windows.net`
- Azure SQL database: `WideWorldImporters`
- Storage account / ADLS: `retaillhr25fh9`
- ADLS containers: `landing`, `checkpoints`
- Data Factory: `adf-retail-dev-r25fh9`
- Key Vault: `retail-lh-kv-r25fh9`
- Databricks workspace: `dbw-retail-dev-r25fh9`
- Databricks Access Connector: `ac-dbw-retail-dev-r25fh9`
- Log Analytics workspace: `law-retail-dev-r25fh9`
- ADF failure alert: `adf-pipeline-failure`

### 114. What data has landed in ADLS?

ADF successfully copied 6 source entities into ADLS landing as Parquet files:

- `customers`
- `orders`
- `order_lines`
- `invoices`
- `invoice_lines`
- `stock_items`

Expected path pattern:

`landing/wwi/<table_folder>/batch_id=batch_002/`

### 115. What Databricks storage-access objects did we create?

We created the clean Unity Catalog storage access chain:

1. Azure Access Connector: `ac-dbw-retail-dev-r25fh9`
2. Azure role on ADLS: `Storage Blob Data Contributor`
3. Databricks storage credential: `cred_retail_adls`
4. Databricks external location: `extloc_retail_landing`

The external location points to:

`abfss://landing@retaillhr25fh9.dfs.core.windows.net/wwi`

### 116. What is the next step?

Next we create the Databricks project catalog and schemas:

- `retail_dev`
- `retail_dev.bronze`
- `retail_dev.silver`
- `retail_dev.gold`

After that, we run the Bronze ingestion code to turn ADLS landing Parquet files into Bronze Delta
tables.

## 19. Databricks Catalog Creation Checkpoint

### 117. Why did `CREATE CATALOG retail_dev` fail the first time?

Databricks returned:

`Metastore storage root URL does not exist`

This means the Unity Catalog metastore did not have a default managed storage root configured.
Managed catalogs/tables need a physical storage location where Delta table files can be written.

### 118. How did we fix catalog creation?

We created the catalog with an explicit managed location:

```sql
CREATE CATALOG IF NOT EXISTS retail_dev
MANAGED LOCATION 'abfss://landing@retaillhr25fh9.dfs.core.windows.net/wwi/_managed/retail_dev';
```

Then we created schemas:

```sql
CREATE SCHEMA IF NOT EXISTS retail_dev.bronze;
CREATE SCHEMA IF NOT EXISTS retail_dev.silver;
CREATE SCHEMA IF NOT EXISTS retail_dev.gold;
```

### 119. What is a managed location?

A managed location is the cloud storage path where Databricks stores files for managed tables.
The table appears in Unity Catalog, but the underlying Delta files still live in ADLS.

### 120. Why did we use `_managed/retail_dev`?

We used:

`abfss://landing@retaillhr25fh9.dfs.core.windows.net/wwi/_managed/retail_dev`

This keeps Databricks-managed table files separate from raw ADF landing files. The underscore helps
signal that `_managed` is a system/project storage area, not a source table folder.

## 20. Bronze Layer Checkpoint

### 121. What did Bronze ingestion do?

Bronze ingestion read the ADF-landed Parquet files from ADLS and wrote them as Delta tables in Unity
Catalog.

Source path pattern:

`abfss://landing@retaillhr25fh9.dfs.core.windows.net/wwi/<table>/batch_id=batch_002`

Target table pattern:

`retail_dev.bronze.<table>`

### 122. Which Bronze tables were created?

Bronze tables created:

- `retail_dev.bronze.customers`: 663 rows
- `retail_dev.bronze.orders`: 73,595 rows
- `retail_dev.bronze.order_lines`: 231,412 rows
- `retail_dev.bronze.invoices`: 70,510 rows
- `retail_dev.bronze.invoice_lines`: 228,265 rows
- `retail_dev.bronze.stock_items`: 227 rows

### 123. What metadata columns did we add in Bronze?

We added:

- `_ingest_ts`: when Databricks ingested the row
- `_batch_id`: which ADF batch/run the row came from
- `_source_system`: source system label, `wwi_azuresql`
- `_source_file`: exact source file path in ADLS

### 124. Why did the first Bronze path fail?

The first path used:

`.../customers/batch_002`

But ADF wrote partition-style folders:

`.../customers/batch_id=batch_002`

So the correct path includes `batch_id=`.

### 125. Why did `input_file_name()` fail?

Unity Catalog does not support `input_file_name()` in this context. Databricks recommends using the
file metadata column:

`_metadata.file_path`

So Bronze uses `_metadata.file_path` to populate `_source_file`.

## 21. Silver Layer Checkpoint

### 126. What did Silver transformation do?

Silver transformation read Bronze Delta tables, deduplicated records by business key, applied basic
quality rules, and wrote clean Delta tables into:

`retail_dev.silver`

### 127. Which Silver tables were created?

Silver tables created:

- `retail_dev.silver.customers`: 663 accepted, 0 rejected
- `retail_dev.silver.orders`: 73,595 accepted, 0 rejected
- `retail_dev.silver.order_lines`: 231,412 accepted, 0 rejected
- `retail_dev.silver.invoices`: 70,510 accepted, 0 rejected
- `retail_dev.silver.invoice_lines`: 228,265 accepted, 0 rejected
- `retail_dev.silver.stock_items`: 227 accepted, 0 rejected

### 128. What quality checks did Silver apply?

Silver checked basic rules such as:

- business key is not null
- watermark column is not null
- quantity is positive for line tables
- unit price is not negative for line tables
- stock item is not null for line tables
- customer is not null for orders

### 129. What is quarantine?

Quarantine is where bad/rejected rows would go if quality rules failed. In this run, rejected rows
were 0, so the quarantine table may be empty or not created yet.

### 130. What is the audit log?

The audit log records operational stats for each Silver table run: input rows, accepted rows,
rejected rows, batch ID, status, and timestamp.

## 22. Gold Layer Checkpoint

### 131. What did Gold build?

Gold built business/reporting tables from the clean Silver layer.

Gold tables created:

- `retail_dev.gold.dim_customer`: 663 rows
- `retail_dev.gold.fact_sales`: 228,265 rows
- `retail_dev.gold.dim_date`: 9,496 rows

### 132. What is `dim_customer`?

`dim_customer` is a dimension table. It describes customers with useful attributes such as customer
name, customer category, buying group, account opened date, and current/effective flags.

### 133. What is `fact_sales`?

`fact_sales` is a fact table. It stores measurable sales events at invoice-line grain.

Important measures/fields:

- invoice line ID
- invoice ID
- customer ID
- stock item ID
- invoice date
- quantity
- unit price
- revenue

Revenue is calculated as:

`Quantity * UnitPrice`

### 134. What is `dim_date`?

`dim_date` is a calendar dimension table. It gives reporting tools a clean way to group facts by
date, year, quarter, month, day, and day of week.

### 135. Why is Gold different from Silver?

Silver is clean source-shaped data. Gold is business-shaped reporting data. Gold usually joins,
aggregates, renames, and models data for analytics users and BI tools.

## 23. Final Validation Checkpoint

### 136. What validation did we run?

We checked row counts across Bronze, Silver, and Gold tables and reconciled revenue between Silver
and Gold.

### 137. What were the final row counts?

Bronze:

- `retail_dev.bronze.customers`: 663
- `retail_dev.bronze.orders`: 73,595
- `retail_dev.bronze.order_lines`: 231,412
- `retail_dev.bronze.invoices`: 70,510
- `retail_dev.bronze.invoice_lines`: 228,265
- `retail_dev.bronze.stock_items`: 227

Silver:

- `retail_dev.silver.customers`: 663
- `retail_dev.silver.orders`: 73,595
- `retail_dev.silver.order_lines`: 231,412
- `retail_dev.silver.invoices`: 70,510
- `retail_dev.silver.invoice_lines`: 228,265
- `retail_dev.silver.stock_items`: 227

Gold:

- `retail_dev.gold.dim_customer`: 663
- `retail_dev.gold.fact_sales`: 228,265
- `retail_dev.gold.dim_date`: 9,496

### 138. What revenue reconciliation passed?

Silver revenue from `retail_dev.silver.invoice_lines`:

`172,261,341.20`

Gold revenue from `retail_dev.gold.fact_sales`:

`172,261,341.20`

The numbers matched, so reconciliation passed.

### 139. What does reconciliation prove?

It proves our Gold `fact_sales` table did not lose or duplicate revenue compared with the Silver
invoice-line source used to build it. This is an important data engineering validation step before
trusting reporting tables.

## 24. Workspace vs Catalog Checkpoint

### 140. Are Bronze/Silver/Gold in Workspace and Catalog the same thing?

No. They are related, but they are not the same.

Workspace is where code lives. Catalog is where data tables live.

### 141. What is Databricks Workspace?

Workspace is the area for notebooks, folders, repos, and scripts. It stores the code/recipes used to
process data.

Examples:

- `01_bronze_ingestion`
- `02_silver_transform`
- `03_gold_build`
- `04_validation`

These notebooks create or validate the data layers, but they are not the data tables themselves.

### 142. What is Databricks Catalog?

Catalog is Unity Catalog's governed data area. It stores metadata for catalogs, schemas, tables, and
views.

Examples:

- `retail_dev.bronze.orders`
- `retail_dev.silver.orders`
- `retail_dev.gold.fact_sales`

These are actual queryable Delta tables.

### 143. What is the relationship between Workspace, Catalog, and ADLS?

Mental model:

- Workspace = code/notebooks
- Catalog = table names, schemas, governance, permissions
- ADLS = physical storage files behind the tables

Example:

`01_bronze_ingestion` in Workspace reads ADLS landing files and creates
`retail_dev.bronze.orders` in Catalog. The table appears in Catalog, but the underlying Delta files
are stored in ADLS.

### 144. Simple analogy for Workspace vs Catalog

Workspace is the kitchen and recipe book.

Catalog is the labeled pantry/menu of finished data tables.

ADLS is the physical warehouse where the files actually sit.

## 25. Scheduler / Automation Plan

### 145. Should ADF automatically run when new SQL rows appear?

Not directly by default.

Azure SQL rows do not automatically notify ADF every time a new row appears unless we build a more
advanced event/CDC pattern. For this project, the practical production-style approach is a scheduled
batch pipeline:

- ADF runs on a schedule, for example daily or hourly.
- ADF checks the watermark in the control table.
- ADF copies only rows newer than the previous watermark.
- ADF writes those rows to a new ADLS batch folder.
- Then ADF triggers the Databricks Bronze/Silver/Gold notebooks.

So the automation trigger is time-based, while the data selection is watermark-based.

### 146. Why not run the pipeline every minute?

Running too frequently can waste money and create tiny random batch files. For analytics projects,
daily or hourly batches are usually enough unless the business needs near-real-time reporting.

For this practice project, daily or manual-on-demand is safer because we are using Azure free credit.

### 147. Should Databricks automatically run when new files land in ADLS?

There are two options:

- Learning/project option: ADF calls Databricks after the copy finishes.
- More advanced option: Databricks Auto Loader watches the ADLS folder and processes new files.

For this project, ADF calling Databricks is simpler and easier to explain:

`ADF schedule -> SQL incremental copy -> ADLS landing batch -> Databricks Bronze -> Silver -> Gold -> Power BI`

### 148. What are we trying to prove with the next incremental demo?

We want to prove the pipeline is not duplicating data.

The demo flow:

- Insert or update source rows in Azure SQL.
- Rerun ADF with a new batch ID.
- Confirm ADLS receives only new or changed rows in that new batch.
- Run Bronze/Silver/Gold again.
- Confirm Silver and Gold totals do not double-count old data.

### 149. What is the portfolio-friendly automation story for this project?

The clean story is:

"This project uses metadata-driven scheduled ingestion. ADF uses a control table and watermarks to
copy only changed source records into ADLS. After ingestion, Databricks transforms the new landing
batch through Bronze, Silver, and Gold Delta tables. Gold tables are then consumed by Power BI."

### 150. What source changes did we create for the incremental demo?

We ran `sql/source_change_demo.sql` against the disposable Azure SQL `WideWorldImporters` database.

The script:

- updated 1 customer;
- updated 1 order;
- updated 1 existing order line;
- inserted 1 bad order line with negative `UnitPrice`;
- updated 1 invoice;
- updated 1 invoice line;
- updated 1 stock item.

Expected ADF incremental pickup before rerun:

- `customers`: 1 row
- `orders`: 1 row
- `order_lines`: 2 rows
- `invoices`: 1 row
- `invoice_lines`: 1 row
- `stock_items`: 1 row

The `order_lines` count is 2 because one row is a normal changed row and one row is an intentional
bad-quality row for the Silver quarantine demo.

### 151. What happened when we processed Bronze batch_003?

Databricks read only the new ADLS folders for `batch_id=batch_003` and appended them to the Bronze
Delta tables.

Results:

- `retail_dev.bronze.customers`: batch rows 1, total rows 664
- `retail_dev.bronze.orders`: batch rows 1, total rows 73,596
- `retail_dev.bronze.order_lines`: batch rows 2, total rows 231,414
- `retail_dev.bronze.invoices`: batch rows 1, total rows 70,511
- `retail_dev.bronze.invoice_lines`: batch rows 1, total rows 228,266
- `retail_dev.bronze.stock_items`: batch rows 1, total rows 228

This proves Bronze is storing raw batch history instead of replacing the old batch.

### 152. Why does Bronze append but Silver merge?

Bronze is a raw/audit/history layer, so appending new landing batches is correct.

Silver is the cleaned business layer, so it should not blindly append changed business rows. If the
same business key appears again in a later batch, Silver should update that row or quarantine it,
not create duplicate business records.

### 153. What happened when we processed Silver batch_003?

Silver processed only the Bronze rows where `_batch_id = 'batch_003'`.

Results:

- `customers`: input 1, good 1, bad 0, final rows 663
- `orders`: input 1, good 1, bad 0, final rows 73,595
- `order_lines`: input 2, good 1, bad 1, final rows 231,412
- `invoices`: input 1, good 1, bad 0, final rows 70,510
- `invoice_lines`: input 1, good 1, bad 0, final rows 228,265
- `stock_items`: input 1, good 1, bad 0, final rows 227

This proves Silver used merge/upsert behavior instead of duplicating changed business rows.

### 154. What did the bad `order_lines` row prove?

The intentionally bad row had a negative `UnitPrice`.

Bronze accepted it because Bronze preserves raw source history.

Silver rejected/quarantined it because Silver applies quality rules:

- `Quantity > 0`
- `UnitPrice >= 0`
- required business keys are not null

This is a strong portfolio point because it shows the pipeline can keep bad data out of trusted
analytics tables while still preserving the raw record for investigation.

### 155. What happened after rebuilding Gold from the updated Silver tables?

Gold rebuilt successfully from Silver:

- `retail_dev.gold.dim_customer`: 663 rows
- `retail_dev.gold.fact_sales`: 228,265 rows
- `retail_dev.gold.dim_date`: 9,496 rows

Gold row counts stayed stable because Silver did not duplicate changed business records.

### 156. What did the final validation counts show after batch_003?

Bronze counts increased:

- `retail_dev.bronze.customers`: 664
- `retail_dev.bronze.orders`: 73,596
- `retail_dev.bronze.order_lines`: 231,414
- `retail_dev.bronze.invoices`: 70,511
- `retail_dev.bronze.invoice_lines`: 228,266
- `retail_dev.bronze.stock_items`: 228

Silver counts stayed stable:

- `retail_dev.silver.customers`: 663
- `retail_dev.silver.orders`: 73,595
- `retail_dev.silver.order_lines`: 231,412
- `retail_dev.silver.invoices`: 70,510
- `retail_dev.silver.invoice_lines`: 228,265
- `retail_dev.silver.stock_items`: 227

Gold counts stayed stable:

- `retail_dev.gold.dim_customer`: 663
- `retail_dev.gold.fact_sales`: 228,265
- `retail_dev.gold.dim_date`: 9,496

### 157. Why did Bronze counts increase but Silver/Gold counts stay mostly the same?

Bronze is a raw landing history layer. It stores every batch that lands from ADF, including changed
copies of existing business records and rejected records.

Silver is a cleaned business layer. It merges/upserts by business key, so changed rows update the
existing record instead of creating duplicates.

Gold is built from Silver, so if Silver does not duplicate rows, Gold does not duplicate facts.

### 158. What does "no duplicate totals" mean in this project?

It means rerunning the pipeline with changed source rows did not double-count old sales.

For example, after batch_003:

- Bronze `invoice_lines` increased from 228,265 to 228,266 because it stored the changed batch row.
- Silver `invoice_lines` stayed at 228,265 because it updated the existing `InvoiceLineID` row.
- Gold `fact_sales` stayed at 228,265 because it was rebuilt from the deduplicated Silver table.

That is exactly what we want in an incremental lakehouse pipeline.

### 159. What is the validation notebook doing?

The validation notebook checks whether the pipeline output is trustworthy.

It does two main things:

1. Counts rows in Bronze, Silver, and Gold tables.
2. Compares revenue from Silver invoice lines to revenue from Gold fact sales.

This catches common pipeline problems like:

- missing rows;
- duplicate rows;
- Gold logic dropping records;
- Gold logic multiplying revenue after joins.

### 160. What does reconciliation mean?

Reconciliation means comparing two independent calculations that should match.

In this project:

- Silver revenue is calculated from `retail_dev.silver.invoice_lines`.
- Gold revenue is calculated from `retail_dev.gold.fact_sales`.

After batch_003:

- Silver invoice-lines revenue: `172,261,341.30`
- Gold fact-sales revenue: `172,261,341.30`

They matched, so reconciliation passed.

### 161. Why did revenue change from the earlier validation?

Earlier revenue was:

`172,261,341.20`

After the incremental demo, revenue became:

`172,261,341.30`

This happened because the source-change demo updated one invoice line by increasing its `UnitPrice`
slightly. The important point is not that the number changed; the important point is that Silver and
Gold changed consistently and still matched each other.

### 162. What does idempotent Bronze mean?

Idempotent means the same operation can run more than once without creating a different result after
the first successful run.

We updated the Bronze notebook so it checks whether a `_batch_id` already exists before appending.

When rerunning `batch_003`, Bronze printed:

- customers: skipped because `batch_003` already existed with 1 row
- orders: skipped because `batch_003` already existed with 1 row
- order_lines: skipped because `batch_003` already existed with 2 rows
- invoices: skipped because `batch_003` already existed with 1 row
- invoice_lines: skipped because `batch_003` already existed with 1 row
- stock_items: skipped because `batch_003` already existed with 1 row

This protects the pipeline if ADF or Databricks retries a notebook after a partial failure.

### 163. What does idempotent Silver mean?

Silver is idempotent because rerunning the same `batch_id` does not duplicate clean business rows.

When we reran Silver for `batch_003`, final row counts stayed stable:

- customers: 663
- orders: 73,595
- order_lines: 231,412
- invoices: 70,510
- invoice_lines: 228,265
- stock_items: 227

The bad `order_lines` row was still rejected, and the good changed row was merged/upserted into the
existing Silver table.

This matters because production pipelines can retry. A retry should not create duplicate sales,
customers, orders, or revenue.

### 164. Why did Databricks show "Create job", "ETL pipeline", and "Ingestion pipeline"?

Databricks uses the word "pipeline" for multiple features, so the UI can be confusing.

For our project, choose **Create job**.

Reason:

- We already built the ETL logic in notebooks.
- We need Databricks to run those notebooks in order.
- A Databricks Job is the correct task runner for that.

The options mean:

- **Create job**: runs notebooks/scripts/tasks in a controlled order. This is what we need.
- **ETL pipeline with SQL and Python**: a Databricks-native way to build a new managed ETL pipeline.
- **Ingestion pipeline**: a Databricks-native way to ingest data directly into Databricks.

In our architecture:

- ADF pipeline = orchestrates the full process and copies SQL data to ADLS.
- Databricks Job = runs Bronze, Silver, Gold, and Validation notebooks.
- Databricks pipeline feature = another way to build ETL, but not needed for this project.

Simple rule:

If the logic is already in notebooks and we need to run them in order, use a Databricks Job.

### 165. Why are we creating Databricks Job tasks?

We are creating tasks because each notebook is one step in the lakehouse pipeline.

Our notebooks are:

- `01_bronze_ingestion`
- `02_silver_transform`
- `03_gold_build`
- `04_validation`

The Databricks Job lets us run them in the correct order:

`Bronze -> Silver -> Gold -> Validation`

This is better than clicking notebooks manually because the job becomes repeatable, testable, and
ready to be called by ADF.

### 166. Why do tasks have dependencies?

Dependencies tell Databricks which task must finish before another task starts.

For this project:

- Silver depends on Bronze.
- Gold depends on Silver.
- Validation depends on Gold.

This prevents a downstream layer from running too early.

Example problem without dependencies:

Gold could start before Silver has finished updating, causing wrong dashboard numbers.

### 167. Why are we using `retail-dev-single-node` compute?

`retail-dev-single-node` is our Databricks cluster/compute resource. It runs the notebook code.

We use it because:

- it already works with Unity Catalog;
- it can access our ADLS external location;
- it has enough power for this practice project;
- it has auto-termination, so it stops after inactivity;
- it is easier to understand than serverless/job-cluster options while learning.

Simple mental model:

Notebook = code.

Compute = engine that runs the code.

### 168. Why are there multiple compute options in Databricks Jobs?

Databricks Jobs can run on different compute types:

- Existing all-purpose cluster: a cluster we created manually, like `retail-dev-single-node`.
- Job cluster: a temporary cluster created only for one job run, then terminated.
- Serverless compute: Databricks-managed compute that starts/stops automatically if enabled.
- SQL warehouse: compute for SQL queries and BI workloads, not ideal for PySpark notebooks.

For production, a job cluster or serverless job compute is often cleaner.

For this learning project, using our existing `retail-dev-single-node` cluster is simpler and easier
to debug.

### 169. What are task parameters?

Task parameters are values passed from the Databricks Job into the notebook.

In our project, we pass:

`batch_id = batch_003`

The Bronze and Silver notebooks read it using:

`dbutils.widgets.get("batch_id")`

This lets the same notebook process different batches without editing code.

Example:

- test run: `batch_id = batch_003`
- final demo run: `batch_id = batch_004`
- future run: `batch_id = batch_005`

### 170. Why do Bronze and Silver need `batch_id`, but Gold and Validation do not?

Bronze and Silver process one specific incoming batch from ADLS/Bronze.

Gold reads the full trusted Silver tables and rebuilds dashboard-ready tables, so it does not need a
batch ID.

Validation checks final tables and reconciliation, so it also does not need a batch ID.

### 171. What other Databricks Job options are we not using right now?

Common options include:

- Notifications: email/alert when a job succeeds or fails.
- Retries: automatically rerun a failed task.
- Timeout: stop a task if it runs too long.
- Dependent libraries: install packages needed by a notebook.
- Parameters: pass values like `batch_id`.
- Schedule/trigger: run the job automatically.
- Run as: choose the identity/user that runs the job.
- Permissions: control who can run/edit/manage the job.

We are keeping the first version simple, then we can add retries/notifications later.

### 172. What is "Add trigger" in Databricks Jobs?

`Add trigger` lets Databricks start the job automatically.

Trigger examples:

- schedule trigger: run every day/hour;
- file arrival trigger: run when files arrive in a monitored external location.

We are not using a Databricks trigger as the main trigger because our chosen architecture uses ADF as
the orchestrator.

ADF will trigger the ingestion and then call Databricks. This keeps the full pipeline under one boss.

### 173. Why not use both an ADF trigger and a Databricks trigger?

Using two separate triggers can create timing problems.

Example:

- ADF starts copying files.
- Databricks file trigger starts too early.
- Databricks reads partial or unfinished landing data.

For this project, the safer design is:

`ADF trigger -> ADF copy -> Databricks Job -> Power BI`

One orchestrator means fewer race conditions.

### 174. What happened when we tested the Databricks Job?

We created a Databricks Job:

`retail_lakehouse_bronze_silver_gold`

It runs four notebook tasks in order:

`01_bronze_ingestion -> 02_silver_transform -> 03_gold_build -> 04_validation`

Test result:

- Job status: succeeded
- Total duration: about 10 minutes 58 seconds
- `01_bronze_ingestion`: about 8 minutes 18 seconds
- `02_silver_transform`: about 1 minute 31 seconds
- `03_gold_build`: about 36 seconds
- `04_validation`: about 31 seconds

Bronze took the longest because the cluster had to start/wake up before notebook execution.

### 175. What does the successful Databricks Job prove?

It proves we no longer need to manually open four notebooks and run them one by one.

The Databricks Job now executes the lakehouse transformation chain automatically:

- Bronze reads the landing batch.
- Silver merges/cleans/quarantines.
- Gold rebuilds reporting tables.
- Validation confirms reconciliation.

This job is now ready to be called by ADF after SQL-to-ADLS ingestion succeeds.

## 26. Power BI Reporting Layer

### 176. What are we using Power BI for in this project?

Power BI is the reporting and dashboard layer.

Our engineering pipeline creates trusted Gold tables in Databricks:

- `retail_dev.gold.dim_customer`
- `retail_dev.gold.dim_date`
- `retail_dev.gold.fact_sales`

Power BI connects to those Gold tables and turns them into business visuals such as revenue cards,
sales trends, customer analysis, and KPI dashboards.

### 177. How did Power BI connect to Databricks?

We used Power BI Desktop:

`Get data -> Azure Databricks`

Then we pasted the Databricks SQL Warehouse connection details:

- Server hostname
- HTTP path

These came from:

`Databricks -> SQL Warehouses -> Serverless Starter Warehouse -> Connection details`

Power BI then connected to Databricks and showed the Gold tables in the Navigator.

### 178. Why did we choose "Azure Databricks" instead of "Databricks"?

Our Databricks workspace is deployed on Microsoft Azure.

So the correct Power BI connector is:

`Azure Databricks`

The generic `Databricks` connector can be used for other Databricks clouds or generic Databricks
connections. Since our workspace URL is an Azure Databricks workspace, the Azure Databricks connector
matches our setup.

### 179. Why did we use the SQL Warehouse instead of the Spark cluster?

Power BI is a BI/reporting tool, so it should connect to SQL-serving compute.

In our project:

- `retail-dev-single-node` cluster runs PySpark notebooks and engineering jobs.
- `Serverless Starter Warehouse` serves SQL queries to tools like Power BI.

Simple rule:

Use Spark clusters for data engineering code.

Use SQL Warehouses for BI/reporting connections.

### 180. Why did we use a Personal Access Token?

Power BI authentication using the Microsoft/Azure Active Directory option was blocked because the
local Power BI app wanted a work/school account and did not accept the personal Microsoft/Gmail
account flow.

So we used a Databricks Personal Access Token for BI tools.

A token is like a temporary password that Power BI can use to connect to Databricks.

Important safety rules:

- Do not share the token.
- Use a short lifetime, such as 1 day.
- Delete/revoke it when done if needed.

### 181. What did the authentication options mean?

Common options:

- Azure Active Directory / Microsoft Entra ID: sign in with a Microsoft work/school identity.
- Personal Access Token: use a Databricks-generated token instead of interactive Microsoft login.
- Username/password or basic auth: older/simple auth style; usually not preferred for cloud BI.

For this project, Personal Access Token was the fastest safe option because Microsoft login was not
working in Power BI Desktop.

### 182. Why did we choose Load instead of Transform Data?

We chose `Load` because the data was already transformed in Databricks Gold.

Databricks did:

- cleaning in Silver;
- business modeling in Gold;
- fact/dimension shaping before Power BI.

Power BI should not redo heavy transformations that belong in the lakehouse.

`Transform Data` opens Power Query and is useful when raw data still needs cleaning. In our project,
Power BI is mainly for modeling visuals and measures, not for core ETL.

### 183. What are the main Power BI views?

Power BI Desktop has several important views:

- Report view: where we build dashboard pages and visuals.
- Data/Table view: where we inspect loaded table rows and columns.
- Model view: where we define relationships between tables.
- DAX query view / TMDL view: advanced modeling and code-style views in newer Power BI versions.

For this project:

- Model view is used to connect Gold tables.
- Report view is used to build the dashboard.

### 184. What is Model view?

Model view is where Power BI understands how tables relate to each other.

It is similar to defining relationships in a database or star schema.

Power BI needs these relationships so filters flow correctly.

Example:

If a user filters `dim_customer.customer_name`, Power BI uses the relationship to filter matching
rows in `fact_sales`.

### 185. What relationships did we create?

We created:

- `fact_sales.customer_id -> dim_customer.customer_id`
- `fact_sales.invoice_date -> dim_date.date`

Both relationships are:

- Many to one (`*:1`)
- Single filter direction
- Active

### 186. Why are these relationships many-to-one?

`fact_sales` has many sales rows for the same customer and many sales rows for the same date.

`dim_customer` has one row per customer.

`dim_date` has one row per date.

So the relationship is:

- many fact rows;
- one matching dimension row.

That is why Power BI shows `*:1`.

### 187. What are fact tables and dimension tables?

A fact table stores business events or measurements.

Example:

`fact_sales` stores invoice-line sales events, quantities, prices, and revenue.

A dimension table stores descriptive context.

Examples:

- `dim_customer` describes customers.
- `dim_date` describes calendar dates.

Simple mental model:

Facts = numbers/events we analyze.

Dimensions = who/what/when/how we slice those numbers.

### 188. Why did we connect only two relationships?

Our current Gold model has one fact table and two useful dimensions:

- customer dimension;
- date dimension.

So we connect:

- sales to customers;
- sales to dates.

We do not randomly connect every column or every table. Relationships should represent real business
keys.

Connecting unnecessary columns can create ambiguous filters, wrong totals, or circular relationships.

### 189. Why not connect all lines/tables together?

Power BI models should be simple and intentional.

The best reporting model is usually a star schema:

`Dimensions -> Fact`

Not a spiderweb where everything connects to everything.

Too many relationships can cause:

- duplicate counting;
- ambiguous paths;
- slow reports;
- confusing filter behavior.

### 190. What will we do next in Power BI?

Next steps:

1. Save the `.pbix` file in the project folder.
2. Create DAX measures such as Total Revenue, Total Orders, Total Customers, and Average Order Value.
3. Build dashboard visuals:
   - KPI cards;
   - revenue trend by month;
   - revenue by customer;
   - quantity/revenue summary.
4. Run one final source change and pipeline refresh.
5. Refresh Power BI and show the dashboard numbers changing.

### 191. What did the first Power BI dashboard look like?

The first dashboard successfully connected to Databricks Gold tables and showed:

- year slicer;
- customer slicer;
- Total Revenue card;
- revenue by month line chart;
- top customers by revenue bar chart;
- sales detail table.

This proves the reporting layer is connected and working.

### 192. What needs polishing in the first dashboard?

The first version works, but it needs design cleanup:

- add the missing KPI cards for Total Orders and Average Order Value;
- align slicers and cards into a clean grid;
- rename fields so table headers do not show `Sum of year`, `Sum of month`, etc.;
- use `year` and `month` as category fields instead of summed numeric values;
- reduce the detail table size so it does not dominate the page;
- make titles business-friendly;
- apply a clean theme;
- format revenue as currency/millions.

### 193. Why is dashboard polish important for a portfolio project?

The engineering pipeline proves technical skill, but the dashboard is what recruiters and managers
see quickly.

A polished dashboard helps communicate:

- the project has a business outcome;
- Gold tables are usable;
- the pipeline can support reporting;
- the project is not just backend code.

### 194. Why did we filter out 2016 from the Power BI dashboard?

We checked the Gold fact table and found that 2016 only has data from `2016-01-01` to `2016-05-31`.

That means 2016 is a partial year. If we show it beside full years like 2013, 2014, and 2015, the
dashboard makes it look like revenue crashed, when really the year is incomplete.

For the executive dashboard, we kept complete years only:

- 2013
- 2014
- 2015

This is a real BI lesson: always check whether a period is complete before comparing it to other
periods.

### 195. Why did we change the monthly chart to show monthly revenue by year plus AOV?

The first monthly chart blended all years into one January-to-December line. That was misleading
because January was really January across multiple years combined.

The improved chart compares months across years:

- columns show monthly revenue by year;
- the line shows Average Order Value;
- month names are sorted properly from January to December.

This lets the business see seasonality and compare yearly patterns without mixing the time grain.

### 196. Why did we update `source_change_demo.sql` to make a bigger source change?

The earlier source-change demo changed only tiny values. Technically, the pipeline worked, but the
Power BI dashboard rounds revenue to millions, so a tiny change would not visibly move the KPI card.

We updated the script so it still tests the real incremental pipeline, but also changes one 2015
invoice line enough that the dashboard should visibly change after refresh.

This is important for a demo: the engineering proof should also be visible to the viewer.

### 197. Why did Azure CLI login fail earlier, and why did it work later?

Earlier, Azure CLI was failing because the login was going through the wrong/default tenant flow and
Azure security/MFA rules blocked it.

The fix was to log in using the exact tenant:

```powershell
az login --tenant 6e7c4587-c7fc-4512-bf1a-c7c24cc3af55
```

After that, `az account show --output table` confirmed the correct subscription was active:

- Subscription: `Azure subscription 1`
- Subscription ID: `b7f77bca-f438-4ac5-997a-6cccac194c4f`
- Tenant ID: `6e7c4587-c7fc-4512-bf1a-c7c24cc3af55`

Lesson: when an Azure account belongs to a specific tenant/directory, always confirm the tenant and
subscription before running automation.

### 198. What did we prove with `batch_004`?

We used CLI/API automation instead of clicking manually:

1. Updated source SQL data with a visible 2015 revenue change.
2. Ran ADF with parameter `batch_id = batch_004`.
3. ADF copied the incremental SQL changes into ADLS landing folders.
4. Reset the Databricks job task parameters from `batch_003` to `batch_004`.
5. Ran the Databricks job:
   - `01_bronze_ingestion`
   - `02_silver_transform`
   - `03_gold_build`
   - `04_validation`
6. The full Databricks job succeeded.

This proves the pipeline can process a new batch end-to-end:

```text
Azure SQL source
  -> ADF incremental copy
  -> ADLS landing batch_004
  -> Bronze append
  -> Silver merge/upsert
  -> Gold rebuild
  -> Validation
  -> Power BI refresh
```

### 199. What changed in the dashboard numbers after `batch_004`?

For complete years only, 2013-2015, the Databricks Gold table now returns:

- Revenue: `149,664,165.85`
- Orders: `61,320`
- Average Order Value: `2,440.71`
- Customer Accounts: `657`

In Power BI this should display approximately:

- Total Revenue: `149.66M`
- Total Orders: `61K`
- Average Order Value: `2.44K`
- Customer Accounts: `657`

This is our proof that the source change moved through the lakehouse and became visible in the
business dashboard.

### 200. Why did we need to reset the Databricks job parameters?

The Databricks job tasks were still hardcoded to `batch_003`.

When we tried to run the job with `batch_004`, the job-level override did not replace the task-level
notebook parameters. So we reset the job task settings so Bronze and Silver used:

```text
batch_id = batch_004
```

Short-term, this works for the demo.

Long-term, we should make the job accept `batch_id` dynamically from ADF, so we do not manually edit
the job every time.

### 201. What changed when ADF became the main orchestrator?

Before this step, the project was connected, but not fully automated:

```text
ADF copied SQL data to ADLS
then we manually ran Databricks notebooks/job
then we manually refreshed Power BI
```

Now ADF owns the lakehouse processing flow:

```text
ADF pipeline: pl_metadata_incremental_copy
  -> Lookup enabled source entities from dbo.IngestionControl
  -> Copy SQL changes into ADLS landing
  -> Advance SQL watermarks after successful copy
  -> Run Bronze ingestion notebook
  -> Run Silver transform notebook
  -> Run Gold build notebook
  -> Run Validation notebook
```

This is important because a real data engineering pipeline should have one main orchestrator that
controls the order of work and fails visibly if any step breaks.

### 202. Why did we create a Databricks linked service in ADF?

ADF cannot run a Databricks notebook unless it knows:

- which Databricks workspace to call,
- how to authenticate,
- which compute/cluster should run the notebook.

So we created:

```text
ADF linked service: ls_databricks_retail
Databricks workspace: adb-7405615278903169.9.azuredatabricks.net
Cluster: retail-dev-single-node
```

This linked service is the bridge between ADF and Databricks.

### 203. Why did we store the Databricks token in Key Vault?

The Databricks token is a secret, like a password.

We do not want to paste it directly inside the ADF pipeline JSON because:

- it could leak in screenshots,
- it could leak in source control,
- it would be harder to rotate later,
- it is a bad security habit.

Instead:

```text
Key Vault stores the Databricks token
ADF linked service reads the token from Key Vault
ADF uses it to call Databricks
```

This is the same pattern we used for the SQL connection secret.

### 204. What did we prove with `batch_005`?

We ran another source-change demo and launched ADF with:

```text
batch_id = batch_005
```

ADF successfully completed every step:

```text
Lookup enabled entities        Succeeded
For each entity                Succeeded
Copy incremental batch         Succeeded
Advance watermark after success Succeeded
Run Bronze ingestion           Succeeded
Run Silver transform           Succeeded
Run Gold build                 Succeeded
Run Validation                 Succeeded
```

This proves the full connected pipeline works:

```text
Azure SQL
  -> ADF incremental copy
  -> ADLS landing batch_005
  -> Databricks Bronze
  -> Databricks Silver
  -> Databricks Gold
  -> Databricks validation
  -> Power BI refresh
```

### 205. What should Power BI show after `batch_005`?

For complete years only, 2013-2015, the latest Gold result is approximately:

- Total Revenue: `149.70M`
- Total Orders: `61K`
- Average Order Value: `2.44K`
- Customer Accounts: `657`

The revenue moved slightly because our demo source SQL update increased a 2015 invoice line. The
change is small, but that is enough to prove the source-to-dashboard flow is alive.
