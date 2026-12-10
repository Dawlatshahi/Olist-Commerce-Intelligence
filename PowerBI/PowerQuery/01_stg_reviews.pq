// Review comments contain line breaks inside quotes: QuoteStyle.Csv keeps them in one row.
let
    Source   = Csv.Document(File.Contents(DataFolder & "olist_order_reviews_dataset.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Headers  = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed    = Table.TransformColumnTypes(Headers, {
                   {"review_id", type text}, {"order_id", type text}, {"review_score", Int64.Type},
                   {"review_comment_title", type text}, {"review_comment_message", type text},
                   {"review_creation_date", type datetime}, {"review_answer_timestamp", type datetime}}, "en-US")
in
    Typed
