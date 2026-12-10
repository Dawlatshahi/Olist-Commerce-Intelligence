// The file sometimes starts with a byte-order mark; Encoding 65001 (UTF-8) handles it.
// Two Portuguese categories in products are missing from this file; they are added here.
let
    Source   = Csv.Document(File.Contents(DataFolder & "product_category_name_translation.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Headers  = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed    = Table.TransformColumnTypes(Headers, {{"product_category_name", type text}, {"product_category_name_english", type text}}),
    Missing  = #table(type table [product_category_name = text, product_category_name_english = text], {
                   {"pc_gamer", "pc_gamer"},
                   {"portateis_cozinha_e_preparadores_de_alimentos", "portable_kitchen_and_food_preparers"}}),
    Combined = Table.Distinct(Table.Combine({Typed, Missing}), {"product_category_name"})
in
    Combined
