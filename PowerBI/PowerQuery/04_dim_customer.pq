// Grain: one row per REAL customer (customer_unique_id). customer_id in the raw data is one per order.
// Includes location (from the customer's latest order), cohort and RFM segmentation.
let
    // ---------- location from the latest order ----------
    Orders     = Table.SelectColumns(stg_orders, {"order_id", "customer_id", "order_purchase_timestamp"}),
    JoinCust   = Table.NestedJoin(Orders, {"customer_id"}, stg_customers, {"customer_id"}, "c", JoinKind.Inner),
    ExpCust    = Table.ExpandTableColumn(JoinCust, "c", {"customer_unique_id", "customer_zip_code_prefix", "customer_city", "customer_state"}),
    Latest     = Table.Group(ExpCust, {"customer_unique_id"}, {
                   {"latest", each Table.First(Table.Sort(_, {{"order_purchase_timestamp", Order.Descending}})), type record}}),
    ExpLatest  = Table.ExpandRecordColumn(Latest, "latest", {"customer_zip_code_prefix", "customer_city", "customer_state"}, {"zip_prefix", "city_raw", "state"}),
    CleanCity  = Table.AddColumn(ExpLatest, "city", each fn_CleanText([city_raw]), type text),
    JoinGeo    = Table.NestedJoin(CleanCity, {"zip_prefix"}, geo_by_zip, {"zip_prefix"}, "g", JoinKind.LeftOuter),
    ExpGeo     = Table.ExpandTableColumn(JoinGeo, "g", {"geo_lat", "geo_lng"}, {"latitude", "longitude"}),
    JoinState  = Table.NestedJoin(ExpGeo, {"state"}, state_lookup, {"state"}, "s", JoinKind.LeftOuter),
    ExpState   = Table.ExpandTableColumn(JoinState, "s", {"state_name", "region"}),

    // ---------- order history (all statuses) and cohort ----------
    Hist       = Table.Group(fact_orders, {"customer_unique_id"}, {
                   {"first_order_date", each List.Min([purchase_date]), type date},
                   {"last_order_date", each List.Max([purchase_date]), type date},
                   {"orders_all", each Table.RowCount(_), Int64.Type}}),
    JoinHist   = Table.NestedJoin(ExpState, {"customer_unique_id"}, Hist, {"customer_unique_id"}, "h", JoinKind.LeftOuter),
    ExpHist    = Table.ExpandTableColumn(JoinHist, "h", {"first_order_date", "last_order_date", "orders_all"}),
    AddCohort  = Table.AddColumn(ExpHist, "cohort_month", each Date.StartOfMonth([first_order_date]), type date),

    // ---------- RFM on delivered orders, snapshot = 2018-09-01 ----------
    SnapDate   = #date(2018, 9, 1),
    Delivered  = Table.SelectRows(fact_orders, each [is_delivered] = true),
    RFMBase    = Table.Group(Delivered, {"customer_unique_id"}, {
                   {"last_delivered_purchase", each List.Max([purchase_date]), type date},
                   {"frequency", each Table.RowCount(_), Int64.Type},
                   {"monetary", each List.Sum([order_gmv]), Currency.Type}}),
    AddRecency = Table.AddColumn(RFMBase, "recency_days", each Duration.Days(SnapDate - [last_delivered_purchase]), Int64.Type),
    // Quintile cut points, computed once
    RCuts      = List.Percentile(AddRecency[recency_days], {0.2, 0.4, 0.6, 0.8}),
    MCuts      = List.Percentile(AddRecency[monetary], {0.2, 0.4, 0.6, 0.8}),
    AddR       = Table.AddColumn(AddRecency, "r_score", each   // lower recency = better = 5
                   if [recency_days] <= RCuts{0} then 5 else if [recency_days] <= RCuts{1} then 4
                   else if [recency_days] <= RCuts{2} then 3 else if [recency_days] <= RCuts{3} then 2 else 1, Int64.Type),
    AddF       = Table.AddColumn(AddR, "f_score", each      // ~97% of Olist customers buy once, so quintiles do not work for F
                   if [frequency] >= 3 then 5 else if [frequency] = 2 then 3 else 1, Int64.Type),
    AddM       = Table.AddColumn(AddF, "m_score", each
                   if [monetary] <= MCuts{0} then 1 else if [monetary] <= MCuts{1} then 2
                   else if [monetary] <= MCuts{2} then 3 else if [monetary] <= MCuts{3} then 4 else 5, Int64.Type),
    AddSeg     = Table.AddColumn(AddM, "rfm_segment", each
                   if [f_score] >= 3 and [r_score] >= 4 then "Champions"
                   else if [f_score] >= 3 then "Loyal"
                   else if [r_score] >= 4 and [m_score] >= 4 then "Promising - High Value"
                   else if [r_score] >= 4 then "New - Low Value"
                   else if [r_score] <= 2 and [m_score] >= 4 then "At Risk - High Value"
                   else if [r_score] <= 2 then "Lost"
                   else "Needs Attention", type text),
    RFMFinal   = Table.SelectColumns(AddSeg, {"customer_unique_id", "recency_days", "frequency", "monetary", "r_score", "f_score", "m_score", "rfm_segment"}),
    JoinRFM    = Table.NestedJoin(AddCohort, {"customer_unique_id"}, RFMFinal, {"customer_unique_id"}, "rfm", JoinKind.LeftOuter),
    ExpRFM     = Table.ExpandTableColumn(JoinRFM, "rfm", {"recency_days", "frequency", "monetary", "r_score", "f_score", "m_score", "rfm_segment"}),
    FillSeg    = Table.ReplaceValue(ExpRFM, null, "No Delivered Orders", Replacer.ReplaceValue, {"rfm_segment"}),
    AddRFMCode = Table.AddColumn(FillSeg, "rfm_code", each if [r_score] = null then null else Text.From([r_score]) & Text.From([f_score]) & Text.From([m_score]), type text),
    AddType    = Table.AddColumn(AddRFMCode, "customer_type", each if [orders_all] > 1 then "Repeat" else "One-time", type text),

    Final      = Table.SelectColumns(AddType, {
                   "customer_unique_id", "zip_prefix", "city", "state", "state_name", "region", "latitude", "longitude",
                   "first_order_date", "last_order_date", "cohort_month", "orders_all", "customer_type",
                   "recency_days", "frequency", "monetary", "r_score", "f_score", "m_score", "rfm_code", "rfm_segment"})
in
    Final
