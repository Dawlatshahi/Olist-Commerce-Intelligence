// Grain: one row per order (latest review). Related to dim_date on review_date.
let
    Rev       = reviews_latest,
    OrderCols = Table.SelectColumns(fact_orders, {"order_id", "customer_unique_id", "purchase_date", "is_late", "late_days", "delivery_days"}),
    Joined    = Table.NestedJoin(Rev, {"order_id"}, OrderCols, {"order_id"}, "o", JoinKind.LeftOuter),
    Expanded  = Table.ExpandTableColumn(Joined, "o", {"customer_unique_id", "purchase_date", "is_late", "late_days", "delivery_days"}),
    AddDate   = Table.AddColumn(Expanded, "review_date", each DateTime.Date([review_creation_date]), type date),
    AddBand   = Table.AddColumn(AddDate, "sentiment", each if [review_score] >= 4 then "Positive" else if [review_score] = 3 then "Neutral" else "Negative", type text),
    AddCmt    = Table.AddColumn(AddBand, "has_comment", each [review_comment_message] <> null and Text.Trim([review_comment_message]) <> "", type logical),
    AddResp   = Table.AddColumn(AddCmt, "response_hours", each if [review_answer_timestamp] = null then null else Duration.TotalHours([review_answer_timestamp] - [review_creation_date]), type number),
    // Long text is not needed in the model (it bloats the file); text analysis belongs in the Big Data project.
    Final     = Table.RemoveColumns(AddResp, {"review_comment_title", "review_comment_message"})
in
    Final
