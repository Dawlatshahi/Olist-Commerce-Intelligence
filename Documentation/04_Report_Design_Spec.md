# 04 Report Design Spec

Canvas 1280 x 720 · Theme `PowerBI/Theme/Olist_Commerce_Theme.json` · Font Segoe UI.

## Layout grid (every page)
```
+------+-----------------------------------------------------------------------+
| NAV  | Page title                          Period: [Selected Period]  [Slicers]|  header 0-70 px
| rail |-----------------------------------------------------------------------|
| 80px | [KPI] [KPI] [KPI] [KPI] [KPI]                                           |  cards 80-180
|      |-----------------------------------------------------------------------|
| icons| [ main chart, 60% width        ] [ secondary chart, 40% width        ] |  190-450
|      |-----------------------------------------------------------------------|
| reset| [ chart / table               ] [ chart / table                      ] |  460-710
+------+-----------------------------------------------------------------------+
```
Margins 16 px, gaps 12 px. Slicers: Date range (dim_date[Date]), Customer region, Category (where relevant).

## Pages
### 1 Executive Overview
- Cards: GMV, Delivered Orders, AOV, On-Time Delivery %, Avg Review Score; subtitle = [GMV MoM Label] etc.
- Line: GMV by dim_date[Year Month] with GMV PY as dashed second line.
- Map (Azure/filled): GMV by dim_customer[state]; tooltip page "State".
- Bar: top 10 categories by GMV (Top N filter).
- Text box: 3 insights, written by you.

### 2 Sales Performance
- Column + line: GMV (columns) and GMV Rolling 3M (line) by month.
- Bar with field parameter: Category by [GMV] / [Delivered Orders] / [AOV].
- Matrix: customer state (rows) x top categories (columns), GMV, background colour scale.
- Donut: Payment Value by dim_payment_type[payment_method]; column: installments distribution.
- Matrix heatmap: weekday x hour (add an hour column to fact_orders if you want this; stretch).
- Bookmark toggle: chart view / table view.

### 3 Customers & RFM
- Cards: Customers, New Customers, Repeat Customer Rate (All Time), GMV per Customer.
- Stacked column: New vs Returning customers by month.
- Bar: Customer Count and Segment GMV Share by rfm_segment.
- Matrix heatmap: r_score (rows) x m_score (columns), Customer Count.
- Cohort matrix: dim_customer[cohort_month] rows, dim_month_offset[Month Offset] 0-12 columns, [Cohort Retention %],
  colour scale white -> navy. Remove the date slicer interaction for this visual.

### 4 Delivery & Logistics
- Cards: On-Time Delivery % (colour = [On-Time Color]), Avg Delivery Days, Avg Days vs Estimate, Late Orders.
- Line: On-Time % by month with constant line at 92% target.
- Map: Avg Delivery Days by customer state.
- Matrix: seller region (rows) x customer region (columns), Late Delivery % (Items).
- Scatter: states, x = Avg Delivery Days, y = Avg Review Score, size = Delivered Orders.
- Stacked bar: Avg Approval Hours / Days to Carrier / Last-Mile Days.

### 5 Seller Performance
- Cards: Active Sellers, GMV per Seller, Top 20% Sellers GMV Share.
- Pareto: sellers on x (sorted by GMV desc), GMV columns, Seller Cumulative GMV % line (secondary axis), 80% constant line.
- Table: seller_label, state, GMV, Delivered Orders (Items), Late Delivery % (Items), Seller Avg Review Score,
  Seller Health Flag (icons via conditional formatting rules). Right-click > Drill through > Seller Detail.

### 6 Reviews & Satisfaction
- Cards: Avg Review Score, NPS Proxy, Negative Review %, Late Delivery Score Penalty.
- Column: Reviews by review_score (1-5), colours red -> green.
- Clustered bar: Avg Review Score (On Time) vs (Late).
- Bar: bottom 10 categories by Seller Avg Review Score (min 100 items filter).
- Line: NPS Proxy by month.

### Seller Detail (drillthrough)
Drillthrough field dim_seller[seller_id]; title = [Drillthrough Title Seller]; cards; GMV by month; category bar;
late % and review trend; back button top left.

### Tooltip pages (Page information > Allow use as tooltip, canvas Tooltip size)
- Category: GMV sparkline by month, AOV, Avg review.
- State: GMV, On-Time %, Avg Delivery Days, top category.
- Month: GMV, MoM label, YoY label.

## Accessibility checklist
Alt text on every visual · tab order set · colour never the only signal (arrows / labels too) · contrast >= 4.5:1.
