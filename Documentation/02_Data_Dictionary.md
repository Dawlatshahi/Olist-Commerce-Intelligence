# 02 Data Dictionary (model tables)

Fill in / adjust after building. Keep descriptions identical to the column descriptions you set in Power BI
(Model view > select column > Properties > Description).

## fact_orders (grain: order)
| Column | Type | Description |
|---|---|---|
| order_id | text | Order key |
| customer_unique_id | text | Real customer key (FK dim_customer) |
| order_status | text | FK dim_order_status |
| purchase_date | date | FK dim_date (active) |
| delivered_date | date | FK dim_date (inactive) |
| estimated_date | date | Promised delivery date |
| is_delivered | bool | Status delivered and delivery date present |
| is_late | bool | Delivered after estimated date (null if not delivered) |
| late_days | int | delivered_date - estimated_date |
| delivery_days | dec | Purchase to delivery, days |
| estimated_days | int | Purchase to promised date, days |
| approval_hours / to_carrier_days / last_mile_days | dec | Fulfilment stage durations |
| dq_date_issue | bool | Impossible date sequence; excluded from delivery KPIs |
| item_count, seller_count | int | Items and distinct sellers in the order |
| items_price, items_freight, order_gmv | currency | Order totals from items |
| payment_total, max_installments | currency / int | From payments |
| review_score | int | Latest review score |
| first_purchase_date, months_since_first, is_first_order | | Cohort helpers |

## fact_order_items (grain: order line)
order_line_id, order_id, order_item_id, product_id, seller_id, customer_unique_id, purchase_date, order_status,
shipping_limit_date, price, freight_value, line_gmv, is_delivered, is_late, late_days, delivery_days, review_score, dq_date_issue

## fact_payments (grain: payment record)
order_id, payment_sequential, payment_type, payment_installments, payment_value, customer_unique_id, purchase_date, order_status, is_delivered

## fact_reviews (grain: order, latest review)
review_id, order_id, review_score, review_creation_date, review_answer_timestamp, customer_unique_id, purchase_date,
is_late, late_days, delivery_days, review_date, sentiment, has_comment, response_hours

## dim_customer (grain: customer_unique_id)
customer_unique_id, zip_prefix, city, state, state_name, region, latitude, longitude, first_order_date, last_order_date,
cohort_month, orders_all, customer_type, recency_days, frequency, monetary, r_score, f_score, m_score, rfm_code, rfm_segment

## dim_seller · dim_product · dim_date · dim_payment_type · dim_order_status · dim_month_offset
[list columns as above]
