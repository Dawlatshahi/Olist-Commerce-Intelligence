let
    Source   = Csv.Document(File.Contents(DataFolder & "olist_sellers_dataset.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Headers  = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed    = Table.TransformColumnTypes(Headers, {
                   {"seller_id", type text}, {"seller_zip_code_prefix", type text},
                   {"seller_city", type text}, {"seller_state", type text}}, "en-US"),
    PadZip   = Table.TransformColumns(Typed, {{"seller_zip_code_prefix", each Text.PadStart(Text.Trim(_), 5, "0"), type text}})
in
    PadZip
