let
    Source     = stg_products,
    JoinCat    = Table.NestedJoin(Source, {"product_category_name"}, stg_category_translation, {"product_category_name"}, "t", JoinKind.LeftOuter),
    ExpCat     = Table.ExpandTableColumn(JoinCat, "t", {"product_category_name_english"}),
    AddCatEn   = Table.AddColumn(ExpCat, "category_en", each
                   if [product_category_name_english] <> null then [product_category_name_english]
                   else if [product_category_name] <> null then [product_category_name]
                   else "unknown", type text),
    AddCatName = Table.AddColumn(AddCatEn, "category", each Text.Proper(Text.Replace([category_en], "_", " ")), type text),
    AddWeight  = Table.AddColumn(AddCatName, "weight_kg", each if [product_weight_g] = null then null else [product_weight_g] / 1000, type number),
    AddVolume  = Table.AddColumn(AddWeight, "volume_cm3", each
                   if [product_length_cm] = null or [product_height_cm] = null or [product_width_cm] = null then null
                   else [product_length_cm] * [product_height_cm] * [product_width_cm], type number),
    AddSize    = Table.AddColumn(AddVolume, "size_band", each
                   if [weight_kg] = null then "Unknown" else if [weight_kg] < 1 then "Small (<1 kg)"
                   else if [weight_kg] < 5 then "Medium (1-5 kg)" else if [weight_kg] < 15 then "Large (5-15 kg)" else "Bulky (15+ kg)", type text),
    AddLabel   = Table.AddColumn(AddSize, "product_label", each "Product " & Text.Start([product_id], 6), type text),
    Final      = Table.SelectColumns(AddLabel, {"product_id", "product_label", "category", "category_en", "product_category_name",
                   "product_photos_qty", "product_name_length", "product_description_length", "weight_kg", "volume_cm3", "size_band"})
in
    Final
