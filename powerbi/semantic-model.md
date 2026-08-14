# Power BI semantic model contract

Import the `retail_dev.gold` tables through a Databricks SQL Warehouse.
Relationships are single-direction, one-to-many from dimensions to facts.

Final model:

- `dim_customer[customer_id]` → `fact_sales[customer_id]`
- `dim_date[date]` → `fact_sales[invoice_date]`

Power BI report scope:

- Complete years only: 2013, 2014, 2015
- 2016 is excluded because the source data only contains January–May 2016.
- This avoids presenting a partial year as a real revenue decline.

```DAX
Total Revenue = SUM(fact_sales[revenue])
Total Orders = DISTINCTCOUNT(fact_sales[invoice_id])
Total Quantity = SUM(fact_sales[quantity])
Average Order Value = DIVIDE([Total Revenue], [Total Orders])
Total Customers = DISTINCTCOUNT(dim_customer[customer_id])
```

Current report page:

- Retail Sales Lakehouse Dashboard
- KPI cards
- Monthly Revenue and AOV Pattern
- Revenue by Year
- Top 10 Customers by Revenue
- Sales Transaction Detail
- Year and Customer slicers

Future Power BI improvements:

- Publish to Power BI Service.
- Add Row-Level Security if multiple users need restricted views.
- Add extra report pages for product, geography, and data reliability.
