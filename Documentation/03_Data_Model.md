# 03 Data Model

![Model view](../Screenshots/Data_Model.png)

## Design decisions
1. **Star schema with four facts at their natural grain** (order, order line, payment, review). Facts never relate to
   each other; shared dimensions connect them. Avoids many-to-many and bidirectional filters.
2. **customer_unique_id as the customer key.** customer_id is generated per order in the source.
3. **Order attributes copied into the line-level facts** (purchase_date, status, delivery flags) so each fact relates
   directly to dim_date / dim_order_status.
4. **Geography denormalised into dim_customer and dim_seller** so customer location and seller location filter independently.
5. **Inactive relationship** fact_orders[delivered_date] -> dim_date, activated with USERELATIONSHIP.
6. **RFM computed in Power Query** as a snapshot at 2018-09-01 (cheaper than DAX calculated columns).
7. **Measures only in _Measures**, organised in display folders; implicit measures disabled
   (Model view > Properties > Discourage implicit measures).

## Relationships
| From (*) | To (1) | Active | Direction |
|---|---|---|---|
| fact_orders[purchase_date] | dim_date[Date] | Yes | Single |
| fact_orders[delivered_date] | dim_date[Date] | No | Single |
| fact_orders[customer_unique_id] | dim_customer | Yes | Single |
| fact_orders[order_status] | dim_order_status | Yes | Single |
| fact_orders[months_since_first] | dim_month_offset[Month Offset] | Yes | Single |
| fact_order_items[purchase_date] | dim_date[Date] | Yes | Single |
| fact_order_items[customer_unique_id] | dim_customer | Yes | Single |
| fact_order_items[product_id] | dim_product | Yes | Single |
| fact_order_items[seller_id] | dim_seller | Yes | Single |
| fact_order_items[order_status] | dim_order_status | Yes | Single |
| fact_payments[purchase_date] | dim_date[Date] | Yes | Single |
| fact_payments[payment_type] | dim_payment_type | Yes | Single |
| fact_payments[customer_unique_id] | dim_customer | Yes | Single |
| fact_reviews[review_date] | dim_date[Date] | Yes | Single |
| fact_reviews[customer_unique_id] | dim_customer | Yes | Single |

## Known limitations
- Product/seller filters do not affect order-level measures (orders have no product).
- Seller-based RLS restricts item-level measures only.
