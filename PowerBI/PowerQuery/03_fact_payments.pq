// Grain: one row per payment record (an order can be paid with several methods / vouchers).
let
    Pay       = stg_payments,
    FixInst   = Table.TransformColumns(Pay, {{"payment_installments", each if _ = null or _ < 1 then 1 else _, Int64.Type}}),
    OrderCols = Table.SelectColumns(fact_orders, {"order_id", "customer_unique_id", "purchase_date", "order_status", "is_delivered"}),
    Joined    = Table.NestedJoin(FixInst, {"order_id"}, OrderCols, {"order_id"}, "o", JoinKind.LeftOuter),
    Expanded  = Table.ExpandTableColumn(Joined, "o", {"customer_unique_id", "purchase_date", "order_status", "is_delivered"})
in
    Expanded
