let
    Types = #table(type table [payment_type = text, payment_method = text, sort_order = Int64.Type], {
        {"credit_card", "Credit card", 1}, {"boleto", "Boleto (bank slip)", 2}, {"voucher", "Voucher", 3},
        {"debit_card", "Debit card", 4}, {"not_defined", "Other / not defined", 5}})
in
    Types
