// Helper: one review per order (the most recently answered one).
// Table.Buffer after the sort is required: without it, Table.Distinct may not keep the first row of the sorted order.
let
    Source    = stg_reviews,
    Sorted    = Table.Sort(Source, {{"order_id", Order.Ascending}, {"review_answer_timestamp", Order.Descending}, {"review_creation_date", Order.Descending}}),
    Buffered  = Table.Buffer(Sorted),
    OnePerOrd = Table.Distinct(Buffered, {"order_id"})
in
    OnePerOrd
