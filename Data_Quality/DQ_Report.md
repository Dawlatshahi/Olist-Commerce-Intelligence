# Data Quality Report

Run date: [YYYY-MM-DD] · Source: Kaggle "Brazilian E-Commerce Public Dataset by Olist" · Script: `dq_checks.py`

## Summary
[2 to 3 sentences: overall the data is usable; the main issues were X, Y, Z and how they were handled.]

## Row counts

| Table | Raw rows | After cleaning (in model) | Note |
|---|---|---|---|
| orders | | | |
| order_items | | | |
| payments | | | |
| reviews | | | one review per order kept |
| customers | | | model grain = customer_unique_id |
| sellers | | | |
| products | | | |
| geolocation | | | aggregated to one row per zip prefix |

## Issues and decisions

| # | Table | Issue | Rows affected | Decision | Where handled |
|---|---|---|---|---|---|
| 1 | geolocation | Many rows per zip prefix | | Median lat/lng per prefix | geo_by_zip |
| 2 | geolocation | Points outside Brazil | | Removed | geo_by_zip |
| 3 | customers | customer_id is per order | | Use customer_unique_id | fact_orders, dim_customer |
| 4 | orders | Delivered without delivery date | | Excluded from delivery KPIs | fact_orders[is_delivered] |
| 5 | orders | Impossible date order | | Flag dq_date_issue | fact_orders |
| 6 | orders | Thin months (2016, Sep-Oct 2018) | | Default filter Jan 2017 - Aug 2018 | dim_date[Is Analysis Window] |
| 7 | reviews | Several reviews per order | | Keep latest | reviews_latest |
| 8 | products | Blank category | | "unknown" | dim_product |
| 9 | products | 2 categories missing translation | | Added manually | stg_category_translation |
| 10 | products | Column name typos | | Renamed | stg_products |
| 11 | payments | installments = 0 | | Set to 1 | fact_payments |
| 12 | payments | Payment total != items total | | GMV from items; gap shown as measure | Payment vs GMV Gap |

## Reconciliation
| Check | Python / SQL | Power BI | Big Data project | Match |
|---|---|---|---|---|
| Delivered orders | | | | |
| GMV delivered | | | | |
| Real customers | | | | |

## Profiling log (Power Query, entire data set)

### stg_orders
| Check | Result | Meaning / decision |
|---|---|---|
| Rows | 99,441 | |
| order_id distinct / unique | 99,441 / 99,441 | Valid primary key |
| customer_id distinct / unique | 99,441 / 99,441 | One customer_id per order, NOT a real customer. Use customer_unique_id |
| Errors in any column | 0% | Types and date formats read correctly |
| order_status values | 8 distinct: delivered ?, shipped ?, canceled ?, unavailable ?, invoiced ?, processing ?, created ?, approved ? | Revenue KPIs use delivered only |
| Empty order_approved_at | ? (<1%) | |
| Empty order_delivered_carrier_date | ? (2%) | |
| Empty order_delivered_customer_date | ? (3%) | |
| Delivered but no delivery date | ? | Exclude from delivery KPIs |
| Purchase date min / max | ? / ? | |