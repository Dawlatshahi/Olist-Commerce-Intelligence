let
    Source   = Csv.Document(File.Contents(DataFolder & "olist_order_payments_dataset.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Headers  = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed    = Table.TransformColumnTypes(Headers, {
                   {"order_id", type text}, {"payment_sequential", Int64.Type}, {"payment_type", type text},
                   {"payment_installments", Int64.Type}, {"payment_value", Currency.Type}}, "en-US")
in
    Typed
