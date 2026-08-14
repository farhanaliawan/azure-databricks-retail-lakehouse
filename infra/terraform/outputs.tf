output "resource_group_name" { value = azurerm_resource_group.this.name }
output "storage_account_name" { value = azurerm_storage_account.adls.name }
output "data_factory_name" { value = azurerm_data_factory.this.name }
output "databricks_workspace_url" { value = azurerm_databricks_workspace.this.workspace_url }
output "key_vault_name" { value = azurerm_key_vault.this.name }
output "sql_server_fqdn" { value = azurerm_mssql_server.this.fully_qualified_domain_name }

