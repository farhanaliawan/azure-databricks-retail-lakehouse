# ADF artifacts are deployed through ARM-compatible AzAPI resources so pipeline JSON remains
# source-controlled and Terraform owns creation/update/deletion.
resource "azapi_resource" "linked_kv" {
  type      = "Microsoft.DataFactory/factories/linkedservices@2018-06-01"
  name      = "ls_key_vault"
  parent_id = azurerm_data_factory.this.id
  body = { properties = { type = "AzureKeyVault", typeProperties = {
    baseUrl = azurerm_key_vault.this.vault_uri
  } } }
}

resource "azapi_resource" "linked_sql" {
  type      = "Microsoft.DataFactory/factories/linkedservices@2018-06-01"
  name      = "ls_wwi_azure_sql"
  parent_id = azurerm_data_factory.this.id
  body = { properties = { type = "AzureSqlDatabase", typeProperties = {
    connectionString = { type = "AzureKeyVaultSecret", store = {
      referenceName = azapi_resource.linked_kv.name, type = "LinkedServiceReference"
    }, secretName = "wwi-sql-connection-string" }
  } } }
}

resource "azapi_resource" "linked_adls" {
  type      = "Microsoft.DataFactory/factories/linkedservices@2018-06-01"
  name      = "ls_retail_adls"
  parent_id = azurerm_data_factory.this.id
  body = { properties = { type = "AzureBlobFS", typeProperties = {
    url = azurerm_storage_account.adls.primary_dfs_endpoint
  }, annotations = ["Authentication: managed identity"] } }
}

resource "azapi_resource" "dataset_sql" {
  type      = "Microsoft.DataFactory/factories/datasets@2018-06-01"
  name      = "ds_wwi_table"
  parent_id = azurerm_data_factory.this.id
  body = { properties = {
    linkedServiceName = { referenceName = azapi_resource.linked_sql.name, type = "LinkedServiceReference" }
    parameters        = { schema = { type = "String" }, table = { type = "String" } }
    type              = "AzureSqlTable"
    typeProperties = {
      schema = { value = "@dataset().schema", type = "Expression" }
      table  = { value = "@dataset().table", type = "Expression" }
    }
  } }
}

resource "azapi_resource" "dataset_parquet" {
  type      = "Microsoft.DataFactory/factories/datasets@2018-06-01"
  name      = "ds_landing_parquet"
  parent_id = azurerm_data_factory.this.id
  body = { properties = {
    linkedServiceName = { referenceName = azapi_resource.linked_adls.name, type = "LinkedServiceReference" }
    parameters        = { table = { type = "String" }, batch_id = { type = "String" } }
    type              = "Parquet"
    typeProperties = { location = { type = "AzureBlobFSLocation", fileSystem = "landing",
      folderPath = { value = "@concat('wwi/',dataset().table,'/batch_id=',dataset().batch_id)", type = "Expression" }
    }, compressionCodec = "snappy" }
  } }
}

resource "azapi_resource" "pipeline_incremental" {
  type       = "Microsoft.DataFactory/factories/pipelines@2018-06-01"
  name       = "pl_metadata_incremental_copy"
  parent_id  = azurerm_data_factory.this.id
  body       = { properties = jsondecode(file("${path.module}/../../adf/pipeline_metadata_incremental.json")) }
  depends_on = [azapi_resource.dataset_sql, azapi_resource.dataset_parquet]
}
