let
    Source   = Csv.Document(File.Contents(DataFolder & "olist_customers_dataset.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Headers  = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed    = Table.TransformColumnTypes(Headers, {
                   {"customer_id", type text}, {"customer_unique_id", type text},
                   {"customer_zip_code_prefix", type text}, {"customer_city", type text}, {"customer_state", type text}}, "en-US"),
    PadZip   = Table.TransformColumns(Typed, {{"customer_zip_code_prefix", each Text.PadStart(Text.Trim(_), 5, "0"), type text}}),
    Trimmed  = Table.TransformColumns(PadZip, {{"customer_state", each Text.Upper(Text.Trim(_)), type text}})
in
    Trimmed
