let
    Source   = Csv.Document(File.Contents(DataFolder & "olist_geolocation_dataset.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Headers  = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed    = Table.TransformColumnTypes(Headers, {
                   {"geolocation_zip_code_prefix", type text}, {"geolocation_lat", type number}, {"geolocation_lng", type number},
                   {"geolocation_city", type text}, {"geolocation_state", type text}}, "en-US"),
    PadZip   = Table.TransformColumns(Typed, {{"geolocation_zip_code_prefix", each Text.PadStart(Text.Trim(_), 5, "0"), type text}})
in
    PadZip
