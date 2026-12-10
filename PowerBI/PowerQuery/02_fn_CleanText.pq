// Function: cleans city names. "SAO PAULO ", "são paulo", "Sao Paulo" -> "Sao Paulo"
(input as nullable text) as nullable text =>
let
    Lower    = if input = null then null else Text.Lower(Text.Trim(input)),
    Pairs    = {{"á","a"},{"à","a"},{"â","a"},{"ã","a"},{"ä","a"},{"é","e"},{"ê","e"},{"è","e"},
                {"í","i"},{"î","i"},{"ó","o"},{"ô","o"},{"õ","o"},{"ö","o"},{"ú","u"},{"ü","u"},{"ç","c"},{"ñ","n"}},
    NoAccent = if Lower = null then null else List.Accumulate(Pairs, Lower, (state, p) => Text.Replace(state, p{0}, p{1})),
    Spaces   = if NoAccent = null then null else Text.Combine(List.Select(Text.Split(NoAccent, " "), each _ <> ""), " "),
    Result   = if Spaces = null or Spaces = "" then null else Text.Proper(Spaces)
in
    Result
