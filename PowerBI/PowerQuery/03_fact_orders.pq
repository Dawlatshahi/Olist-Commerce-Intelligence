// Grain: one row per order. All order-level measures (delivery, cancellation, customers) come from here.
let
    Orders     = stg_orders,
    Cust       = Table.SelectColumns(stg_customers, {"customer_id", "customer_unique_id"}),
    JoinCust   = Table.NestedJoin(Orders, {"customer_id"}, Cust, {"customer_id"}, "c", JoinKind.LeftOuter),
    ExpCust    = Table.ExpandTableColumn(JoinCust, "c", {"customer_unique_id"}),

    // Dates (date-only columns are what relate to dim_date)
    AddDates   = Table.AddColumn(
                   Table.AddColumn(
                     Table.AddColumn(ExpCust, "purchase_date", each DateTime.Date([order_purchase_timestamp]), type date),
                   "delivered_date", each if [order_delivered_customer_date] = null then null else DateTime.Date([order_delivered_customer_date]), type date),
                 "estimated_date", each DateTime.Date([order_estimated_delivery_date]), type date),

    // Flags and durations
    AddDeliv   = Table.AddColumn(AddDates, "is_delivered", each [order_status] = "delivered" and [order_delivered_customer_date] <> null, type logical),
    AddDQ      = Table.AddColumn(AddDeliv, "dq_date_issue", each
                   ([order_approved_at] <> null and [order_approved_at] < [order_purchase_timestamp]) or
                   ([order_delivered_carrier_date] <> null and [order_delivered_customer_date] <> null and [order_delivered_customer_date] < [order_delivered_carrier_date]) or
                   ([order_delivered_customer_date] <> null and [order_delivered_customer_date] < [order_purchase_timestamp]), type logical),
    AddDays    = Table.AddColumn(AddDQ, "delivery_days", each if [is_delivered] then Duration.TotalDays([order_delivered_customer_date] - [order_purchase_timestamp]) else null, type number),
    AddEst     = Table.AddColumn(AddDays, "estimated_days", each Duration.Days([estimated_date] - [purchase_date]), Int64.Type),
    AddLateD   = Table.AddColumn(AddEst, "late_days", each if [is_delivered] then Duration.Days([delivered_date] - [estimated_date]) else null, Int64.Type),
    AddLate    = Table.AddColumn(AddLateD, "is_late", each if [late_days] = null then null else [late_days] > 0, type logical),
    AddApprove = Table.AddColumn(AddLate, "approval_hours", each if [order_approved_at] = null then null else Duration.TotalHours([order_approved_at] - [order_purchase_timestamp]), type number),
    AddCarrier = Table.AddColumn(AddApprove, "to_carrier_days", each if [order_delivered_carrier_date] = null then null else Duration.TotalDays([order_delivered_carrier_date] - [order_purchase_timestamp]), type number),
    AddLastMi  = Table.AddColumn(AddCarrier, "last_mile_days", each if [order_delivered_carrier_date] = null or [order_delivered_customer_date] = null then null else Duration.TotalDays([order_delivered_customer_date] - [order_delivered_carrier_date]), type number),

    // Item totals per order
    ItemAgg    = Table.Group(stg_order_items, {"order_id"}, {
                   {"item_count", each Table.RowCount(_), Int64.Type},
                   {"items_price", each List.Sum([price]), Currency.Type},
                   {"items_freight", each List.Sum([freight_value]), Currency.Type},
                   {"seller_count", each List.Count(List.Distinct([seller_id])), Int64.Type}}),
    JoinItems  = Table.NestedJoin(AddLastMi, {"order_id"}, ItemAgg, {"order_id"}, "i", JoinKind.LeftOuter),
    ExpItems   = Table.ExpandTableColumn(JoinItems, "i", {"item_count", "items_price", "items_freight", "seller_count"}),
    AddGMV     = Table.AddColumn(ExpItems, "order_gmv", each (if [items_price] = null then 0 else [items_price]) + (if [items_freight] = null then 0 else [items_freight]), Currency.Type),

    // Payment totals per order
    PayAgg     = Table.Group(stg_payments, {"order_id"}, {
                   {"payment_total", each List.Sum([payment_value]), Currency.Type},
                   {"max_installments", each List.Max([payment_installments]), Int64.Type}}),
    JoinPay    = Table.NestedJoin(AddGMV, {"order_id"}, PayAgg, {"order_id"}, "p", JoinKind.LeftOuter),
    ExpPay     = Table.ExpandTableColumn(JoinPay, "p", {"payment_total", "max_installments"}),

    // Latest review score per order
    RevSmall   = Table.SelectColumns(reviews_latest, {"order_id", "review_score"}),
    JoinRev    = Table.NestedJoin(ExpPay, {"order_id"}, RevSmall, {"order_id"}, "r", JoinKind.LeftOuter),
    ExpRev     = Table.ExpandTableColumn(JoinRev, "r", {"review_score"}),

    // Cohort: months since the customer's first purchase (0 = first month)
    FirstBuy   = Table.Group(ExpRev, {"customer_unique_id"}, {{"first_purchase_date", each List.Min([purchase_date]), type date}}),
    JoinFirst  = Table.NestedJoin(ExpRev, {"customer_unique_id"}, FirstBuy, {"customer_unique_id"}, "f", JoinKind.LeftOuter),
    ExpFirst   = Table.ExpandTableColumn(JoinFirst, "f", {"first_purchase_date"}),
    AddOffset  = Table.AddColumn(ExpFirst, "months_since_first", each
                   (Date.Year([purchase_date]) - Date.Year([first_purchase_date])) * 12 + Date.Month([purchase_date]) - Date.Month([first_purchase_date]), Int64.Type),
    AddRepeat  = Table.AddColumn(AddOffset, "is_first_order", each [purchase_date] = [first_purchase_date], type logical),

    Final      = Table.SelectColumns(AddRepeat, {
                   "order_id", "customer_unique_id", "order_status", "order_purchase_timestamp",
                   "purchase_date", "delivered_date", "estimated_date",
                   "is_delivered", "is_late", "late_days", "delivery_days", "estimated_days",
                   "approval_hours", "to_carrier_days", "last_mile_days", "dq_date_issue",
                   "item_count", "seller_count", "items_price", "items_freight", "order_gmv",
                   "payment_total", "max_installments", "review_score",
                   "first_purchase_date", "months_since_first", "is_first_order"})
in
    Final
