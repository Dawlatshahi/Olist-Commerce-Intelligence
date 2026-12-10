# Data Quality Report

Run date: 2026-12-10
Source: Kaggle, "Brazilian E-Commerce Public Dataset by Olist"
Checks: `PowerBI/PowerQuery/05_dq_summary.pq` (Power Query, entire data set). Python version: `Data_Quality/dq_checks.py`.

## Summary

The data is usable, but it needed cleaning in several places. The main issues were 261,831 duplicate geolocation rows, 610 products with an empty category, 23 orders delivered before the carrier picked them up, and 775 orders with no items. Each issue is handled as shown below, and every number comes from a check in `dq_summary`.

## Row counts (raw data)

| Table | Raw rows | Note |
|---|---|---|
| orders | 99,441 | One row per order |
| order_items | 112,650 | One row per order line |
| payments | 103,886 | One row per payment record |
| reviews | 99,224 | 551 orders have more than one review |
| customers | 99,441 | One per order; 96,096 real customers |
| sellers | 3,095 | |
| products | 32,951 | |
| geolocation | 1,000,163 | 19,015 zip prefixes after aggregation |
| category translation | 73 | 71 in source file + 2 added by hand |

## Issues and decisions

| # | Table | Issue | Rows affected | Decision | Where handled |
|---|---|---|---|---|---|
| 1 | geolocation | Many rows per zip prefix, 261,831 exact duplicates | 261,831 | Median lat/lng per zip prefix | geo_by_zip |
| 2 | geolocation | Points outside Brazil | 42 | Removed | geo_by_zip |
| 3 | geolocation | City names in several spellings (8,011 raw, 5,967 cleaned) | 2,044 fewer spellings after cleaning | Remove accents, case and extra spaces | fn_CleanText |
| 4 | customers | customer_id is created per order (99,441 ids for 96,096 people) | 3,345 extra ids | Use customer_unique_id as the customer key | fact_orders, dim_customer |
| 5 | customers | Zip prefixes missing from geolocation | 157 zip prefixes | Map coordinates left blank for these customers | dim_customer, noted in README |
| 6 | sellers | Zip prefixes missing from geolocation | 7 zip prefixes | Map coordinates left blank for these sellers | dim_seller, noted in README |
| 7 | orders | Delivered with no delivery date | 8 | Excluded from delivery KPIs | fact_orders[is_delivered] |
| 8 | orders | Delivered before carrier pickup | 23 | Flagged, excluded from delivery KPIs | fact_orders[dq_date_issue] |
| 9 | orders | Orders with no items | 775 | To explain in Phase 2 (check statuses) | Open |
| 10 | orders | Thin months: 2016 (329 orders) and from Sep 2018 (20 orders) | 349 | Report window Jan 2017 to Aug 2018 | dim_date[Is Analysis Window] |
| 11 | reviews | Several reviews per order (551 extra rows) | 551 | Keep the latest review per order | reviews_latest |
| 12 | products | Empty category text | 610 | Mapped to "unknown" | dim_product |
| 13 | products | Categories missing from the translation file | 2 | Added by hand, 73 translations in total | stg_category_translation |
| 14 | products | Typos in column names (lenght) | 2 columns | Renamed | stg_products |
| 15 | products | Products with no weight or size | 2 | Left blank, excluded from freight per kg | dim_product |
| 16 | payments | Installments of 0 | 2 | Set to 1 | fact_payments |
| 17 | payments | Not-defined payment type | 3 | Mapped to "Other / not defined" | dim_payment_type |
| 18 | payments | Zero-value payments (vouchers) | 9 | Kept as they are | fact_payments |
| 19 | payments | Payment total differs from items total | To measure | Show the gap as a measure, use GMV from items for revenue | Payment vs GMV Gap (DAX) |

## Profiling log (Power Query, entire data set)

### Orders

| Check | Result | Decision |
|---|---|---|
| Rows, unique order_id | 99,441 / 99,441 | Valid primary key |
| Distinct order_status | 8 | Mapped to 3 groups in dim_order_status |
| Delivered | 96,478 (97.0%) | Revenue KPIs use delivered only |
| Cancelled (canceled 625 + unavailable 609) | 1,234 (1.2%) | Reported as cancellation rate |
| In progress (shipped 1,107, invoiced 314, processing 301, created 5, approved 2) | 1,729 (1.7%) | Excluded from revenue |
| Delivered with no delivery date | 8 | Excluded from delivery KPIs |
| Delivered before carrier pickup | 23 | Flagged with dq_date_issue |
| Approved before purchase | 0 | None |
| customer_id not in customers | 0 | None |
| First / last purchase | 4 Sep 2016 / 17 Oct 2018 | |
| Orders in 2016 | 329 | Excluded from report window |
| Orders from Sep 2018 on | 20 | Excluded from report window |

### Order items

| Check | Result | Decision |
|---|---|---|
| Rows | 112,650 | Grain: order line |
| Duplicate order_id + order_item_id | 0 | Key is valid |
| Orphans (order, product, seller) | 0 / 0 / 0 | Referential integrity OK |
| price = 0 | 0 | None |

### Payments

| Check | Result | Decision |
|---|---|---|
| Rows | 103,886 | Grain: payment record |
| Orphans to orders | 0 | None |
| payment_type = not_defined | 3 | Mapped to "Other / not defined" |
| installments = 0 | 2 | Set to 1 |
| payment_value = 0 | 9 | Kept (vouchers) |

### Reviews

| Check | Result | Decision |
|---|---|---|
| Rows | 99,224 | |
| Distinct review_id | 98,410 | |
| Extra rows (orders with 2+ reviews) | 551 | Keep latest per order |
| Orphans to orders | 0 | None |
| Scores 1 to 2 | 14,575 (14.7%) | Used in negative review KPIs |
| Rows with non-blank comment | 40,950 | Text not loaded into the model |

### Customers and sellers

| Check | Result | Decision |
|---|---|---|
| Customer rows (customer_id) | 99,441 | One per order |
| Real customers (customer_unique_id) | 96,096 | Customer key for all analysis |
| Customer zip prefixes missing from geolocation | 157 | Map coordinates blank, noted in README |
| Sellers | 3,095 | |
| Seller zip prefixes missing from geolocation | 7 | Noted in README |

### Products and translation

| Check | Result | Decision |
|---|---|---|
| Products | 32,951 | |
| Blank category (empty text) | 610 | Mapped to "unknown" |
| Categories missing translation | 0 | All translated after manual additions |
| Blank weight | 2 | Excluded from freight per kg |
| Blank length, height or width | 2 | Left blank |
| Translation rows | 73 | 71 in source file + 2 added |

### Geolocation

| Check | Result | Decision |
|---|---|---|
| Rows | 1,000,163 | Aggregated to one row per zip |
| Distinct zip prefixes | 19,015 | Grain of geo_by_zip |
| Exact duplicate rows | 261,831 (26%) | Removed by aggregation |
| Points outside Brazil | 42 | Removed before aggregation |
| Distinct city names (raw) | 8,011 | |
| Distinct city names (after cleaning) | 5,967 | Accents and case removed |

## Open items

1. Explain the 775 orders with no items (check their statuses in Phase 2).
2. Measure the Payment vs GMV gap (Phase 3, DAX measure).
3. Confirm stg_products uses the corrected script (typo'd columns renamed, empty categories as blanks).

## Reconciliation (fill in when the Big Data project is ready)

| Check | Power Query | Big Data project | Match |
|---|---|---|---|
| Delivered orders | 96,478 | To fill | Pending |
| GMV delivered | To fill | To fill | Pending |
| Real customers | 96,096 | To fill | Pending |

## Sources

- [Brazilian E-Commerce Public Dataset by Olist (Kaggle)](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce)