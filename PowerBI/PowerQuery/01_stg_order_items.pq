let
    Source   = Csv.Document(File.Contents(DataFolder & "olist_order_items_dataset.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Headers  = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed    = Table.TransformColumnTypes(Headers, {
                   {"order_id", type text}, {"order_item_id", Int64.Type}, {"product_id", type text}, {"seller_id", type text},
                   {"shipping_limit_date", type datetime}, {"price", Currency.Type}, {"freight_value", Currency.Type}}, "en-US")
in
    Typed
