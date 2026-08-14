# Validated and cloud-only boundaries

- Pure Python configuration and repository checks can run locally.
- Spark/Delta tests require Java 17 and download the Delta Lake runtime. CI provides Java 17.
- Azure provisioning, the WWI bacpac import, managed-identity access, Unity Catalog grants, ADF copy,
  Databricks job execution, and Azure Monitor alerts require the owner's Azure/Databricks credentials.
- Power BI artifacts are provided as a semantic-model contract because a `.pbix` cannot be generated
  or honestly verified without Power BI Desktop/Fabric access.
- Unity Catalog metastore assignment is account-level and deliberately not automated here: an account
  admin must assign an existing metastore or create one for the region before the bundle runs.

