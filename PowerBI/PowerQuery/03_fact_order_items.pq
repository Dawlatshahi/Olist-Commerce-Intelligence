// Grain: one row per order line. Product and seller analysis use this table.
// Order attributes are copied in (denormalised) so the fact relates directly to dims; facts never relate to each other.
let
    Items     = stg_order_items,
    OrderCols = Table.SelectColumns(fact_orders, {"order_id", "customer_unique_id", "order_status", "purchase_date",
                  "is_delivered", "is_late", "late_days", "delivery_days", "review_score", "dq_date_issue"}),
    Joined    = Table.NestedJoin(Items, {"order_id"}, OrderCols, {"order_id"}, "o", JoinKind.LeftOuter),
    Expanded  = Table.ExpandTableColumn(Joined, "o", {"customer_unique_id", "order_status", "purchase_date",
                  "is_delivered", "is_late", "late_days", "delivery_days", "review_score", "dq_date_issue"}),
    AddLineId = Table.AddColumn(Expanded, "order_line_id", each [order_id] & "-" & Text.From([order_item_id]), type text),
    AddGMV    = Table.AddColumn(AddLineId, "line_gmv", each [price] + [freight_value], Currency.Type),
    Final     = Table.ReorderColumns(AddGMV, {"order_line_id", "order_id", "order_item_id", "product_id", "seller_id", "customer_unique_id",
                  "purchase_date", "order_status", "shipping_limit_date", "price", "freight_value", "line_gmv",
                  "is_delivered", "is_late", "late_days", "delivery_days", "review_score", "dq_date_issue"})
in
    Final
