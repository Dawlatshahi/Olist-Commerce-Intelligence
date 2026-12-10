let
    Status = #table(type table [order_status = text, status_label = text, status_group = text, sort_order = Int64.Type], {
        {"created", "Created", "In progress", 1}, {"approved", "Approved", "In progress", 2},
        {"invoiced", "Invoiced", "In progress", 3}, {"processing", "Processing", "In progress", 4},
        {"shipped", "Shipped", "In progress", 5}, {"delivered", "Delivered", "Delivered", 6},
        {"unavailable", "Unavailable", "Cancelled", 7}, {"canceled", "Canceled", "Cancelled", 8}})
in
    Status
