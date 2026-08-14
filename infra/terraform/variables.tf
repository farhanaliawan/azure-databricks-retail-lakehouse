variable "subscription_id" {
  type = string
}
variable "location" {
  type    = string
  default = "eastus"
}
variable "sql_location" {
  type    = string
  default = "eastus2"
}
variable "sql_region_code" {
  type    = string
  default = "e2"
}
variable "environment" {
  type    = string
  default = "dev"
}
variable "project" {
  type    = string
  default = "retail-lakehouse"
}
variable "expires_on" {
  type        = string
  description = "ISO date used for cleanup tracking"
}
variable "sql_admin_login" {
  type    = string
  default = "sqladminuser"
}
variable "sql_admin_password" {
  type      = string
  sensitive = true
}
variable "alert_email" {
  type = string
}

locals {
  suffix = random_string.suffix.result
  tags   = { project = var.project, environment = var.environment, expires_on = var.expires_on }
}
