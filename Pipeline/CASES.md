# Data cases and decisions (Python pipeline)

Every data problem the pipeline meets, the number of rows, and what the script does.
All counts come from `Data/Processed/row_counts.csv` (full Kaggle data) and match the Power Query work
in `Data_Quality/DQ_Report.md` unless a row says otherwise.

## Changes compared with the Power Query version

| # | What changed | Before (Power Query) | Now (Python) | Effect on numbers |
|---|---|---|---|---|
| 1 | City-name cleaning is applied | `fn_CleanText` existed but was not applied before grouping geolocation | Applied to geolocation, customer and seller cities: trim, lower case, accents removed (all accents, not a fixed list), single spaces, Title Case | Geolocation cities 8,006 to 5,962 spellings; seller cities 611 to 606; customer cities 4,118 (already clean). `geo_city` and `city` now read "Sao Paulo", not "sao paulo" / "são paulo" |
| 2 | `dq_date_issue` also flags delivered orders with no delivery date | 23 rows flagged (delivered before carrier pickup) | 31 rows: 23 + 8 delivered with no date | None on KPIs: the 8 already had `is_delivered = False`, so delivery measures ignored them. The flag now matches the handoff |
| 3 | New flag `has_items` on fact_orders | 775 no-item orders only visible as blank `item_count` | `has_items = False` for those 775 | New filter, no change to totals |
| 4 | `dim_date` and `dim_month_offset` are files | DAX calculated tables | Same columns, written by the script | None. Delete the DAX tables in the new file |
| 5 | Types fixed in the output | Flags and numbers arrived as Text in the model, DAX measures failed | Parquet carries True/False, Date, whole and decimal numbers, Text | Measures work without `"True"` text workarounds |
| 6 | Decimals rounded | Full precision | Money and durations to 2 places, weight_kg to 3, lat/lng untouched | Display only |
| 7 | Ties for "most common city/state" per zip | `List.Mode` (tie result not defined) | Most frequent, ties broken alphabetically | Same result in almost every zip; now repeatable |

## Orders

| Case | Rows | Decision | Column |
|---|---|---|---|
| Orders with no items | 775 | **Kept.** `has_items = False`, `item_count` blank, `order_gmv = 0`. They count in order and cancellation measures, not in revenue | fact_orders[has_items] |
| ... status unavailable | 603 | Expected: the product was not available, nothing was shipped | |
| ... status canceled | 164 | Expected: cancelled before items were attached | |
| ... status created | 5 | Odd: recorded as a source gap | |
| ... status invoiced | 2 | Odd: an invoiced order should have items. Source gap | |
| ... status shipped | 1 | Odd: a shipped order should have items. Source gap | |
| All 775 have a payment record (162,591.95 BRL in total) and 756 have a review. Their purchase dates run from 2016-09-13 to 2018-10-17. | | Not revenue (GMV comes from items, delivered orders only) | |
| Status delivered, no delivery date | 8 | `is_delivered = False`, `dq_date_issue = True`. Out of delivery KPIs | fact_orders |
| Delivered before carrier pickup | 23 | `dq_date_issue = True`. Out of delivery-time measures | fact_orders |
| Approved before purchase | 0 | Checked, none | |
| Delivered before purchase | 0 | Checked, none | |
| Empty approval timestamp | 160 | Left blank, `approval_hours` blank | |
| Empty carrier date | 1,783 | Left blank, `to_carrier_days`, `last_mile_days` blank | |
| Empty customer delivery date | 2,965 | Left blank, `delivery_days`, `late_days`, `is_late` blank | |
| Order with no payment | 1 | `payment_total` blank | fact_orders |

Delivered orders (`is_delivered = True`): 96,470. Late (`is_late = True`): 6,534. GMV of delivered orders
(price + freight): 15,418,394.83 BRL. Use these to reconcile Power BI and the big data project.

## Flags (all True/False)

| Flag | Table | True when |
|---|---|---|
| is_delivered | fact_orders (copied to items, payments) | status is delivered **and** a delivery date exists |
| is_late | fact_orders (copied to items, reviews) | delivered date is after the estimated date. Blank when not delivered |
| dq_date_issue | fact_orders (copied to items) | approved before purchase, delivered before carrier pickup, delivered before purchase, or delivered status with no delivery date |
| has_items | fact_orders | the order has at least one line in order_items |
| is_first_order | fact_orders | purchase date is the customer's first purchase date |
| has_comment | fact_reviews | the review has a non-empty comment message |
| Is Weekend, Is Analysis Window | dim_date | Saturday/Sunday; 2017-01-01 to 2018-08-31 |

## Payments

| Case | Rows | Decision |
|---|---|---|
| Installments = 0 | 2 | Set to 1 |
| Payment type not_defined | 3 | Kept, shown as "Other / not defined" via dim_payment_type |
| Payment value 0 | 9 | Kept (vouchers) |

## Reviews

| Case | Rows | Decision |
|---|---|---|
| Orders with 2+ reviews | 547 orders, 551 extra rows | Keep the latest review per order (by answer time, then creation time). 99,224 to 98,673 |
| Comment text | | Dropped from fact_reviews (title and message) to keep the model small. The raw text stays in Data/Raw for text analysis |

The handoff and DQ report said "551 orders have 2+ reviews". The full data shows 551 is the number of extra rows,
from 547 orders.

## Customers and sellers

| Case | Rows | Decision |
|---|---|---|
| customer_id is one per order | 99,441 ids, 96,096 people | Key is `customer_unique_id` |
| Customer with several addresses | | Location from the customer's latest order |
| Customer zip prefixes not in geolocation | 157 zips | latitude/longitude blank |
| Seller zip prefixes not in geolocation | 7 zips | latitude/longitude blank |
| Customers with no delivered order | 2,746 | `rfm_segment = "No Delivered Orders"`, RFM scores blank |

RFM (snapshot 2018-09-01, delivered orders only): recency and monetary scored in quintiles (linear percentile,
Excel PERCENTILE.INC). Frequency uses fixed bands (1 order = 1, 2 orders = 3, 3+ = 5) because about 97% of
customers buy once.

## Products

| Case | Rows | Decision |
|---|---|---|
| Empty category (empty text, not null) | 610 | Made missing, then category "Unknown" |
| Categories missing a translation | 2 | Added by hand (pc_gamer, portateis_cozinha_e_preparadores_de_alimentos); 0 missing after |
| Column-name typos (`lenght`) | 2 columns | Renamed to `length` |
| No weight / size | 2 | Left blank, `size_band = "Unknown"` |
| Translation file byte-order mark | 1 file | Removed when reading (utf-8-sig) |

## Geolocation

| Case | Rows | Decision |
|---|---|---|
| Exact duplicate rows | 261,831 | Removed (1,000,163 to 738,332) |
| Points outside the Brazil box (lat -33.75 to 5.27, lng -73.99 to -34.79) | 42 raw rows, 33 after duplicates are removed | Removed (738,332 to 738,299) |
| Many points per zip prefix | 738,299 rows for 19,010 zips | Median lat/lng per zip prefix, most common city and state |
| City spelled several ways | 8,006 to 5,962 spellings | Cleaned (see change 1) |

The DQ report's "42 outside Brazil" was counted before duplicates were removed; the 33 are the same points without repeats.
