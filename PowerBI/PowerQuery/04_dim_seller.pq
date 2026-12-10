let
    Source    = stg_sellers,
    CleanCity = Table.AddColumn(Source, "city", each fn_CleanText([seller_city]), type text),
    Renamed   = Table.RenameColumns(CleanCity, {{"seller_zip_code_prefix", "zip_prefix"}, {"seller_state", "state"}}),
    JoinGeo   = Table.NestedJoin(Renamed, {"zip_prefix"}, geo_by_zip, {"zip_prefix"}, "g", JoinKind.LeftOuter),
    ExpGeo    = Table.ExpandTableColumn(JoinGeo, "g", {"geo_lat", "geo_lng"}, {"latitude", "longitude"}),
    JoinState = Table.NestedJoin(ExpGeo, {"state"}, state_lookup, {"state"}, "s", JoinKind.LeftOuter),
    ExpState  = Table.ExpandTableColumn(JoinState, "s", {"state_name", "region"}),
    // Short readable label for visuals (seller ids are 32-char hashes)
    AddLabel  = Table.AddColumn(ExpState, "seller_label", each "Seller " & Text.Start([seller_id], 6), type text),
    Final     = Table.SelectColumns(AddLabel, {"seller_id", "seller_label", "zip_prefix", "city", "state", "state_name", "region", "latitude", "longitude"})
in
    Final
