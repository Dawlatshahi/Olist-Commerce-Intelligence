// One row per zip prefix. Raw table has ~1M rows for ~19k prefixes.
// 1) drop points outside Brazil's bounding box, 2) clean city names,
// 3) median lat/lng (robust to outliers) and most common city/state per prefix.
let
    Source    = stg_geolocation,
    InBrazil  = Table.SelectRows(Source, each
                    [geolocation_lat] >= -33.75 and [geolocation_lat] <= 5.27 and
                    [geolocation_lng] >= -73.99 and [geolocation_lng] <= -34.79),
    CleanCity = Table.TransformColumns(InBrazil, {{"geolocation_city", fn_CleanText, type text}}),
    Grouped   = Table.Group(CleanCity, {"geolocation_zip_code_prefix"}, {
                    {"geo_lat",   each List.Median([geolocation_lat]), type number},
                    {"geo_lng",   each List.Median([geolocation_lng]), type number},
                    {"geo_city",  each List.Mode([geolocation_city]), type text},
                    {"geo_state", each List.Mode([geolocation_state]), type text},
                    {"geo_points", each Table.RowCount(_), Int64.Type}}),
    Renamed   = Table.RenameColumns(Grouped, {{"geolocation_zip_code_prefix", "zip_prefix"}})
in
    Renamed
