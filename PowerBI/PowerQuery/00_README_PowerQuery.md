# Power Query (M) scripts

How to use: in Power BI Desktop, Home > Transform data. For each file below,
create a Blank Query (Home > New Source > Blank Query), rename it to the file
name without the number prefix (for example `stg_orders`), open
Home > Advanced Editor, delete everything and paste the file content.

Build them in this order (later queries reference earlier ones):

| Order | File | Query name | Group | Enable load |
|---|---|---|---|---|
| 1 | 00_DataFolder.pq | DataFolder | 00 Parameters | n/a (parameter) |
| 2 | 01_stg_*.pq | stg_customers ... stg_category_translation | 01 Staging | OFF |
| 3 | 02_fn_CleanText.pq | fn_CleanText | 04 Helpers | OFF |
| 4 | 02_state_lookup.pq | state_lookup | 04 Helpers | OFF |
| 5 | 02_geo_by_zip.pq | geo_by_zip | 04 Helpers | OFF |
| 6 | 02_reviews_latest.pq | reviews_latest | 04 Helpers | OFF |
| 7 | 03_fact_orders.pq | fact_orders | 03 Facts | ON |
| 8 | 03_fact_order_items.pq | fact_order_items | 03 Facts | ON |
| 9 | 03_fact_payments.pq | fact_payments | 03 Facts | ON |
| 9b | 03_fact_reviews.pq | fact_reviews | 03 Facts | ON |
| 10 | 04_dim_customer.pq | dim_customer | 02 Dimensions | ON |
| 11 | 04_dim_seller.pq | dim_seller | 02 Dimensions | ON |
| 12 | 04_dim_product.pq | dim_product | 02 Dimensions | ON |
| 13 | 04_dim_payment_type.pq | dim_payment_type | 02 Dimensions | ON |
| 14 | 04_dim_order_status.pq | dim_order_status | 02 Dimensions | ON |

Your existing `stg_*` queries: replace their code with the 01_ files (they fix
types, keep zip prefixes as 5-digit text and rename typo columns), then
right-click each > untick "Enable load".

Why zip prefixes are text: they have leading zeros (e.g. "01037"). As numbers
they become 1037 and stop matching between customers, sellers and geolocation.

Why culture "en-US" in Table.TransformColumnTypes: the CSVs use "." as decimal
separator. If Windows in your VM uses a locale with "," as decimal separator,
prices like 58.90 would be read as 5890 without it.

Refresh time: fact_orders is referenced by several queries, so Power Query
evaluates it more than once. A full refresh of about 1.2M raw rows should take
1 to 3 minutes in a VM with 8 GB RAM. If it is much slower, give the VM more
RAM/cores (see the plan) before optimising the M code.

After Close & Apply, check row counts in Table view against Data_Quality/DQ_Report.md.
