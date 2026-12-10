let
    Source   = Csv.Document(File.Contents(DataFolder & "olist_orders_dataset.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Headers  = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    // Empty strings become null before typing, so missing dates do not cause errors
    Blanks   = Table.ReplaceValue(Headers, "", null, Replacer.ReplaceValue,
                   {"order_approved_at", "order_delivered_carrier_date", "order_delivered_customer_date"}),
    Typed    = Table.TransformColumnTypes(Blanks, {
                   {"order_id", type text}, {"customer_id", type text}, {"order_status", type text},
                   {"order_purchase_timestamp", type datetime}, {"order_approved_at", type datetime},
                   {"order_delivered_carrier_date", type datetime}, {"order_delivered_customer_date", type datetime},
                   {"order_estimated_delivery_date", type datetime}}, "en-US")
in
    Typed
