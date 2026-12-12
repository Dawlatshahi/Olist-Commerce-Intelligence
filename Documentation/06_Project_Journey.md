# 06 Project Journey: from Power Query to a Python pipeline

This document records how the data preparation for this project was built. The first attempt did
all cleaning in Power BI Power Query. It worked step by step but could not be loaded on the available
machine. The second attempt moved the same logic into a Python pipeline. Both stages are kept in the repository on purpose:
the Power Query files show the first design, and the findings from that stage shaped the final one.

## Environment

- Power BI Desktop and VS Code inside a Windows virtual machine (VMware Fusion) on an Apple Silicon Mac.
- VM memory: 4 GB at the start, raised to 8 GB (4 cores) after the first out-of-memory crash.
- Data: Kaggle "Brazilian E-Commerce Public Dataset by Olist", 9 CSV files, about 1.55 million rows in total
  (1,000,163 of them in geolocation).

## Stage 1: profiling (day 1, 10 December 2026)

The raw data was profiled before any cleaning, in Power Query (`PowerBI/PowerQuery/05_dq_summary.pq`) and with
`Data_Quality/dq_checks.py`. Results are in `Data_Quality/DQ_Report.md`. Main findings:

| Finding | Count |
|---|---|
| Exact duplicate geolocation rows | 261,831 |
| Geolocation points outside Brazil | 42 |
| Orders with no items | 775 |
| Delivered orders with no delivery date | 8 |
| Delivered before carrier pickup | 23 |
| Products with an empty category (empty text, not null) | 610 |
| Categories missing a translation | 2 |
| Orders with more than one review | 551 extra review rows |
| Payments with installments = 0 | 2 |
| Customer ids per order (99,441) vs real customers (96,096) | 3,345 extra ids |

## Stage 2: cleaning in Power Query (11 and 12 December 2026)

The model was built graphically in Power Query, one step at a time, following the starter `.pq` files:
staging tables (`stg_`), geography (`geo_by_zip`), order-level aggregates, four fact tables, six dimensions and
`dim_date` as a DAX table. Every step was checked against the expected row count.

What was completed and verified:

| Table | Rows |
|---|---|
| stg_geolocation after duplicates removed | 738,332 |
| after the Brazil filter | 738,299 |
| geo_by_zip | 19,010 |
| reviews_latest | 98,673 |
| fact_orders | 99,441 |
| fact_order_items | 112,650 |
| fact_payments | 103,886 |
| fact_reviews | 98,673 |
| dim_customer (with RFM) | 96,096 |
| dim_product | 32,951 |
| dim_seller | 3,095 |
| dim_date | 1,096 |

The 775 orders with no items were explained: unavailable 603, canceled 164, created 5, invoiced 2, shipped 1.

### Problems met in this stage

| # | Problem | What happened | Lesson |
|---|---|---|---|
| 1 | Hidden byte-order mark | The translation CSV starts with an invisible character, so the first column name did not match | Read files with an encoding that strips the BOM (`utf-8-sig`) |
| 2 | Blanks in date columns | Replace Values cannot replace a blank in a date column; Change Type already turns empty cells into null | Set the type first and check the error and empty counts |
| 3 | Empty strings are not nulls | 610 product categories were empty text, so null checks found nothing | Convert empty strings to missing values in staging |
| 4 | Out of memory on 4 GB | Power BI crashed during a load; work after the last save was lost | Save after every step; VM raised to 8 GB |
| 5 | Lost queries | `fn_CleanText` and `dim_customer` had to be pasted again after an incident | Keep the query code in files in the repository |
| 6 | City cleaning not applied | `fn_CleanText` was never applied before grouping geolocation, so city names kept mixed spelling and accents | Apply cleaning before grouping |
| 7 | Types set too late | Flags (`is_delivered`, `is_late`, `dq_date_issue`, `has_comment`) and numbers (`line_gmv`) reached the model as Text, so the DAX measures failed | Set each column's type where it is created |
| 8 | Every Close & Apply reloads everything | Each type fix meant a full reload of all queries; memory stayed at 90 to 95% | Heavy work does not belong in the report tool |
| 9 | dim_customer froze Power BI | Its preview (orders, joins and RFM) froze Power BI several times | Compute RFM and other heavy aggregates outside the BI tool |
| 10 | Fixes one at a time | Type fixes were done one by one, each with its own full reload | Batch changes, then load once |
| 11 | A load that never finished | On 12 December the final Close & Apply stayed on "Evaluating" for more than 5 hours and was abandoned; the file was reopened at the 10:29 AM save | Move cleaning out of Power BI |
| 12 | Stale comment in a starter file | `03_fact_order_items.pq` says facts never relate to each other, but it copies columns from fact_orders, so fact_orders must be built first | Build fact_orders first; the comment means facts have no relationships in the model |

**Root causes.** Heavy joins and RFM ran inside Power Query, types were not set where the columns were created,
fixes were not batched, and there were no row counts after each step.

Heavy steps in Power Query were the geolocation grouping (738,299 rows, median and most common value per zip),
the order-level aggregates, and the RFM scoring in `dim_customer`, which depends on `fact_orders`. Power Query
evaluates dependent queries again for each table that uses them, so one refresh repeated the same work many times.

## Decision: move cleaning to Python (day 3, 12 December 2026, 5:20 PM)

Power Query was not the right place for this amount of transformation on this machine. The cleaning logic was
already proven, so it was rewritten as a Python pipeline (`Pipeline/olist_pipeline.py`, with a step-by-step
notebook `Pipeline/olist_pipeline.ipynb`). The pipeline follows the same steps and the same rules. A new Power BI file then
loads finished, typed tables and does no transformation.

## Stage 3: Python pipeline

| | Power Query | Python pipeline |
|---|---|---|
| Time for a full run | more than 5 hours, did not finish | about 10 seconds |
| Where types are set | in many steps, some too late | once, in staging |
| Output types in Power BI | flags and numbers arrived as Text | True/False, Date, numbers and Text, kept by Parquet |
| Row counts | checked by hand with Card visuals | logged automatically after each step (`Data/Processed/row_counts.csv`) |
| Checks | manual | keys unique, all fact keys found in dimensions, dates inside dim_date |
| City-name cleaning | not applied | applied |

Every row count from the Power Query stage was reproduced exactly (27 of 27). Changes the pipeline makes
compared with Power Query are listed in `Pipeline/CASES.md`.

## Lessons

1. Profile first and write the numbers down. Every later step was checked against them.
2. Keep raw files untouched and clean in layers: raw, staging, facts and dimensions.
3. Set types where columns are created, not at the end.
4. Log row counts after each step so any change can be traced.
5. Use the BI tool for the model, measures and visuals, and do heavy transformation before the data reaches it.
6. Keep every query and script in the repository, so lost work can be rebuilt quickly.
