resource "azurerm_log_analytics_workspace" "this" {
  name                = "law-retail-${var.environment}-${local.suffix}"
  location            = azurerm_resource_group.this.location
  resource_group_name = azurerm_resource_group.this.name
  sku                 = "PerGB2018"
  retention_in_days   = 30
  tags                = local.tags
}

resource "azurerm_monitor_diagnostic_setting" "adf" {
  name                       = "send-to-log-analytics"
  target_resource_id         = azurerm_data_factory.this.id
  log_analytics_workspace_id = azurerm_log_analytics_workspace.this.id
  enabled_log { category_group = "allLogs" }
  enabled_metric { category = "AllMetrics" }
}

resource "azurerm_monitor_action_group" "this" {
  name                = "ag-retail-${var.environment}"
  resource_group_name = azurerm_resource_group.this.name
  short_name          = "retaillh"
  email_receiver {
    name          = "owner"
    email_address = var.alert_email
  }
  tags = local.tags
}

resource "azurerm_monitor_scheduled_query_rules_alert_v2" "adf_failure" {
  name                 = "adf-pipeline-failure"
  resource_group_name  = azurerm_resource_group.this.name
  location             = azurerm_resource_group.this.location
  scopes               = [azurerm_log_analytics_workspace.this.id]
  evaluation_frequency = "PT5M"
  window_duration      = "PT5M"
  severity             = 2
  criteria {
    query                   = "ADFPipelineRun | where Status == 'Failed'"
    time_aggregation_method = "Count"
    threshold               = 0
    operator                = "GreaterThan"
    failing_periods {
      minimum_failing_periods_to_trigger_alert = 1
      number_of_evaluation_periods             = 1
    }
  }
  action { action_groups = [azurerm_monitor_action_group.this.id] }
  tags = local.tags
}
