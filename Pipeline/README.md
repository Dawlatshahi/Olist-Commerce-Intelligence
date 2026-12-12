# Olist cleaning pipeline (Python)

One script, `olist_pipeline.py`, does all the cleaning that used to run in Power Query.
Power BI then loads finished, typed tables and only needs relationships and measures.
No Power Query steps, no heavy refresh, no RFM or geolocation work inside Power BI.

```
Data/Raw/ (9 Kaggle CSVs)  ->  olist_pipeline.py  ->  Data/Processed/parquet/*.parquet  ->  Power BI
                                                    ->  Data/Processed/csv/*.csv          (same tables, readable)
                                                    ->  Data/Processed/row_counts.csv     (count after every step)
                                                    ->  Data/Processed/pipeline_log.txt
```

## How to run

Two ways, same result. The notebook calls the functions in the script, so they never drift apart.

**A. Jupyter notebook (step by step):** open `Pipeline/olist_pipeline.ipynb` in VS Code, pick the Python kernel,
and click **Run All**. Each step shows its row counts and a preview of the table. The last cells show the
row-count comparison and the column types.

**B. Script (one command):**

1. Put the 9 Kaggle CSV files in `Data/Raw/` (list below). Do not edit them.
2. In the VS Code terminal, from the repo folder:

   ```
   pip install -r Pipeline/requirements.txt
   python Pipeline/olist_pipeline.py
   ```

3. The run takes about 10 to 30 seconds. The last line must say
   `Row counts different from the handoff: 0. Failed checks: 0.`

Other folders: `python Pipeline/olist_pipeline.py --raw "C:/path/to/csvs" --out "C:/path/to/output"`.

## Input files (`Data/Raw/`)

| File | Rows |
|---|---|
| olist_orders_dataset.csv | 99,441 |
| olist_order_items_dataset.csv | 112,650 |
| olist_order_payments_dataset.csv | 103,886 |
| olist_order_reviews_dataset.csv | 99,224 |
| olist_customers_dataset.csv | 99,441 |
| olist_sellers_dataset.csv | 3,095 |
| olist_products_dataset.csv | 32,951 |
| olist_geolocation_dataset.csv | 1,000,163 |
| product_category_name_translation.csv | 71 |

Also used: `Data/Reference/state_lookup.csv` (27 states with name and region).

## Output tables

| Table | Rows | Grain / key | Replaces |
|---|---|---|---|
| fact_orders | 99,441 | one row per order, `order_id` | 03_fact_orders.pq |
| fact_order_items | 112,650 | one row per order line, `order_line_id` | 03_fact_order_items.pq |
| fact_payments | 103,886 | one row per payment record | 03_fact_payments.pq |
| fact_reviews | 98,673 | one row per order (latest review), `order_id` | 03_fact_reviews.pq |
| dim_customer | 96,096 | `customer_unique_id`, with geography, cohort and RFM | 04_dim_customer.pq |
| dim_seller | 3,095 | `seller_id` | 04_dim_seller.pq |
| dim_product | 32,951 | `product_id`, English category names | 04_dim_product.pq |
| dim_order_status | 8 | `order_status` | 04_dim_order_status.pq |
| dim_payment_type | 5 | `payment_type` | 04_dim_payment_type.pq |
| dim_date | 1,096 | `Date`, 2016-01-01 to 2018-12-31 | DAX/dim_date.dax |
| dim_month_offset | 25 | `Month Offset` 0 to 24 | DAX/dim_month_offset.dax |
| state_lookup | 27 | `state` | 02_state_lookup.pq |
| geo_by_zip | 19,010 | `zip_prefix` (reference, no need to load in Power BI) | 02_geo_by_zip.pq |

Types are fixed in the files, so Power BI reads them as they are:

- Flags (`is_delivered`, `is_late`, `dq_date_issue`, `has_items`, `is_first_order`, `has_comment`, `Is Weekend`, `Is Analysis Window`) are **True/False**. `is_late` is blank for orders that were not delivered.
- Date columns (`purchase_date`, `delivered_date`, `estimated_date`, `review_date`, `Date`, ...) are **Date**. Timestamps (`order_purchase_timestamp`, review timestamps) are **Date/Time**.
- IDs and `zip_prefix` are **Text** (zip keeps its leading zero, for example `01001`).
- Money and durations are decimal numbers rounded to 2 places; counts and scores are whole numbers.

## Import into a new Power BI file

Use the **Parquet** files. They carry the column types, so there is nothing to fix after loading.
(The CSV versions lose the types: Power BI would guess, and would turn `zip_prefix` into a number.)

1. Open a new, empty Power BI Desktop file. Save it as `Olist_Commerce.pbix` (or PBIP) first.
2. File > Options > Current file > Data load: untick **Auto date/time**.
3. For each table below: **Get data > More... > Parquet > Connect**, paste the full file path
   (for example `C:\Users\Farzana\Desktop\PowerBI Projects\Olist-Commerce-Intelligence\Data\Processed\parquet\fact_orders.parquet`),
   then click **Load** (not Transform). Rename the query to the table name if Power BI names it differently.

   fact_orders, fact_order_items, fact_payments, fact_reviews, dim_customer, dim_seller, dim_product,
   dim_order_status, dim_payment_type, dim_date, dim_month_offset

   `state_lookup` and `geo_by_zip` are already merged into dim_customer and dim_seller; load them only if you want them.
4. No Power Query transforms are needed. Do not add steps.
5. dim_date: Table tools > **Mark as date table** (column `Date`). Sort `Month Name` by `Month Number`,
   `Year Month` by `Year Month Sort`, `Weekday Name` by `Weekday Number`.
6. Relationships (Model view > Manage relationships), all many-to-one, single direction:

   | From (many) | To (one) | Active |
   |---|---|---|
   | fact_orders[purchase_date] | dim_date[Date] | Yes |
   | fact_orders[delivered_date] | dim_date[Date] | **No** (inactive, used with USERELATIONSHIP) |
   | fact_orders[customer_unique_id] | dim_customer[customer_unique_id] | Yes |
   | fact_orders[order_status] | dim_order_status[order_status] | Yes |
   | fact_orders[months_since_first] | dim_month_offset[Month Offset] | Yes |
   | fact_order_items[purchase_date] | dim_date[Date] | Yes |
   | fact_order_items[customer_unique_id] | dim_customer[customer_unique_id] | Yes |
   | fact_order_items[product_id] | dim_product[product_id] | Yes |
   | fact_order_items[seller_id] | dim_seller[seller_id] | Yes |
   | fact_order_items[order_status] | dim_order_status[order_status] | Yes |
   | fact_payments[purchase_date] | dim_date[Date] | Yes |
   | fact_payments[payment_type] | dim_payment_type[payment_type] | Yes |
   | fact_payments[customer_unique_id] | dim_customer[customer_unique_id] | Yes |
   | fact_reviews[review_date] | dim_date[Date] | Yes |
   | fact_reviews[customer_unique_id] | dim_customer[customer_unique_id] | Yes |

   Power BI may create some of these on its own when names match. Check each one and delete any extra
   relationship it guessed (for example between two facts).
7. Add the measures from `DAX/Measures.dax` (DAX query view). The flags are real True/False now,
   so `= TRUE ()` and `= FALSE ()` work without changes.

When the data changes, re-run the script and press **Refresh** in Power BI.

## What the script does, in order

1. **Raw**: reads every file as text (nothing guessed), removes the byte-order mark from the translation file.
2. **Staging**: sets types once. Dates to Date/Time, numbers to numbers, IDs and zip prefixes to 5-character text.
   Empty strings become missing values (610 empty product categories, empty dates). Product column typos fixed
   (`lenght` to `length`). 2 missing category translations added (73 rows).
3. **Geography**: 261,831 exact duplicate geolocation rows removed (738,332 left), 33 points outside the
   Brazil box removed (738,299 left), city names cleaned, then one row per zip prefix: median lat/lng,
   most common city and state (19,010 zip prefixes).
4. **Order-level aggregates**: items per order (98,666 orders), payments per order (99,440),
   latest review per order (98,673).
5. **Facts**: fact_orders first, then fact_order_items, fact_payments and fact_reviews copy order columns from it.
6. **Dimensions**: dim_customer (location from the latest order, cohort, RFM at 2018-09-01), dim_seller,
   dim_product, the small lookup tables, dim_date and dim_month_offset.
7. **Checks**: keys unique, every fact key found in its dimension, fact dates inside dim_date,
   installments at least 1, every column has a fixed type. A failed check makes the script exit with code 1.
8. **Write**: Parquet, CSV, `row_counts.csv` and `pipeline_log.txt`.

See [CASES.md](CASES.md) for every data problem and what the script does with it.
