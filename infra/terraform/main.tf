data "azurerm_client_config" "current" {}

resource "random_string" "suffix" {
  length  = 6
  upper   = false
  special = false
}

resource "azurerm_resource_group" "this" {
  name     = "rg-retail-lakehouse-${var.environment}"
  location = var.location
  tags     = local.tags
}

resource "azurerm_storage_account" "adls" {
  name                            = "retaillh${local.suffix}"
  resource_group_name             = azurerm_resource_group.this.name
  location                        = azurerm_resource_group.this.location
  account_tier                    = "Standard"
  account_replication_type        = "LRS"
  is_hns_enabled                  = true
  min_tls_version                 = "TLS1_2"
  allow_nested_items_to_be_public = false
  shared_access_key_enabled       = true
  tags                            = local.tags
}

resource "azurerm_storage_data_lake_gen2_filesystem" "containers" {
  for_each           = toset(["landing", "checkpoints"])
  name               = each.value
  storage_account_id = azurerm_storage_account.adls.id
}

resource "azurerm_key_vault" "this" {
  name                       = "retail-lh-kv-${local.suffix}"
  location                   = azurerm_resource_group.this.location
  resource_group_name        = azurerm_resource_group.this.name
  tenant_id                  = data.azurerm_client_config.current.tenant_id
  sku_name                   = "standard"
  rbac_authorization_enabled = true
  purge_protection_enabled   = true
  soft_delete_retention_days = 7
  tags                       = local.tags
}

resource "azurerm_databricks_workspace" "this" {
  name                        = "dbw-retail-${var.environment}-${local.suffix}"
  resource_group_name         = azurerm_resource_group.this.name
  location                    = azurerm_resource_group.this.location
  sku                         = "premium"
  managed_resource_group_name = "rg-dbw-retail-managed-${var.environment}-${local.suffix}"
  tags                        = local.tags
}

resource "azurerm_mssql_server" "this" {
  name                         = "sql-retail-${var.sql_region_code}-${local.suffix}"
  resource_group_name          = azurerm_resource_group.this.name
  location                     = var.sql_location
  version                      = "12.0"
  administrator_login          = var.sql_admin_login
  administrator_login_password = var.sql_admin_password
  minimum_tls_version          = "1.2"
  tags                         = local.tags
}

resource "azurerm_mssql_database" "wwi" {
  name        = "WideWorldImporters"
  server_id   = azurerm_mssql_server.this.id
  sku_name    = "S0"
  max_size_gb = 10
  tags        = local.tags
  lifecycle { prevent_destroy = false }
}

resource "azurerm_data_factory" "this" {
  name                = "adf-retail-${var.environment}-${local.suffix}"
  location            = azurerm_resource_group.this.location
  resource_group_name = azurerm_resource_group.this.name
  identity { type = "SystemAssigned" }
  tags = local.tags
}

resource "azurerm_role_assignment" "adf_storage" {
  scope                = azurerm_storage_account.adls.id
  role_definition_name = "Storage Blob Data Contributor"
  principal_id         = azurerm_data_factory.this.identity[0].principal_id
}

resource "azurerm_role_assignment" "adf_key_vault" {
  scope                = azurerm_key_vault.this.id
  role_definition_name = "Key Vault Secrets User"
  principal_id         = azurerm_data_factory.this.identity[0].principal_id
}
