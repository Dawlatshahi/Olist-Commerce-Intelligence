let
    Source   = Csv.Document(File.Contents(DataFolder & "olist_products_dataset.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Headers  = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    // Fix the typos in the original column names
    Renamed  = Table.RenameColumns(Headers, {
                   {"product_name_lenght", "product_name_length"},
                   {"product_description_lenght", "product_description_length"}}),
    Blanks   = Table.ReplaceValue(Renamed, "", null, Replacer.ReplaceValue, Table.ColumnNames(Renamed)),
    Typed    = Table.TransformColumnTypes(Blanks, {
                   {"product_id", type text}, {"product_category_name", type text},
                   {"product_name_length", Int64.Type}, {"product_description_length", Int64.Type}, {"product_photos_qty", Int64.Type},
                   {"product_weight_g", type number}, {"product_length_cm", type number},
                   {"product_height_cm", type number}, {"product_width_cm", type number}}, "en-US")
in
    Typed
