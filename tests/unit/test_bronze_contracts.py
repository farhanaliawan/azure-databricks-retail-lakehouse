from retail_pipeline.common.schemas import EXPECTED_BRONZE_COLUMNS


def test_six_wwi_entities_have_contracts():
    assert set(EXPECTED_BRONZE_COLUMNS) == {
        "orders", "order_lines", "invoices", "invoice_lines", "customers", "stock_items"
    }


def test_every_contract_has_watermark_and_business_columns():
    assert all("LastEditedWhen" in columns for columns in EXPECTED_BRONZE_COLUMNS.values())
    assert all(len(columns) >= 4 for columns in EXPECTED_BRONZE_COLUMNS.values())

