# Operations runbook

## Failed ADF copy

1. Inspect `ADFPipelineRun` and the failed activity output in Log Analytics.
2. Confirm `dbo.IngestionControl.last_watermark` did not advance for that entity.
3. Correct the transient source/sink issue and rerun with the same batch ID.
4. Confirm Bronze checkpoint progress and run the Silver key-uniqueness and revenue reconciliation.

## Cleanup

Stop active Databricks jobs first, preserve screenshots/test evidence, then run `terraform destroy`.
Key Vault purge protection intentionally means the vault name remains reserved during retention; this
is safer than making demo cleanup silently destroy secrets. Confirm the Databricks managed resource
group is deleted. Cost figures must be copied from Azure Cost Management after an actual run—none are
invented here.

