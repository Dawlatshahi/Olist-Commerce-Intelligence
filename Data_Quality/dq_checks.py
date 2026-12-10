"""
Olist data quality checks.
Usage (from the repo root, in the VS Code terminal):
    pip install pandas
    python Data_Quality/dq_checks.py
Writes Data_Quality/dq_summary.csv and prints a readable report.
Paste the printed numbers into Data_Quality/DQ_Report.md.
"""
from pathlib import Path
import pandas as pd

RAW = Path(__file__).resolve().parents[1] / "Data" / "Raw"
OUT = Path(__file__).resolve().parent / "dq_summary.csv"

FILES = {
    "customers": "olist_customers_dataset.csv",
    "geolocation": "olist_geolocation_dataset.csv",
    "order_items": "olist_order_items_dataset.csv",
    "payments": "olist_order_payments_dataset.csv",
    "reviews": "olist_order_reviews_dataset.csv",
    "orders": "olist_orders_dataset.csv",
    "products": "olist_products_dataset.csv",
    "sellers": "olist_sellers_dataset.csv",
    "translation": "product_category_name_translation.csv",
}
ZIP_COLS = {"customer_zip_code_prefix": str, "seller_zip_code_prefix": str, "geolocation_zip_code_prefix": str}

rows = []
def log(table, check, value, note=""):
    rows.append({"table": table, "check": check, "value": value, "note": note})
    print(f"{table:<12} {check:<45} {value!s:>12}  {note}")

df = {k: pd.read_csv(RAW / f, dtype=ZIP_COLS, encoding="utf-8-sig") for k, f in FILES.items()}

# 1. Row counts and nulls
for name, d in df.items():
    log(name, "rows", len(d))
    for col, n in d.isna().sum().items():
        if n:
            log(name, f"nulls: {col}", int(n), f"{n / len(d):.1%}")

# 2. Primary key uniqueness
for name, key in [("orders", ["order_id"]), ("customers", ["customer_id"]), ("products", ["product_id"]),
                  ("sellers", ["seller_id"]), ("order_items", ["order_id", "order_item_id"]),
                  ("payments", ["order_id", "payment_sequential"]), ("reviews", ["review_id"])]:
    log(name, f"duplicate keys {'+'.join(key)}", int(df[name].duplicated(key).sum()))
log("reviews", "orders with more than one review", int((df["reviews"].groupby("order_id").size() > 1).sum()))

# 3. Orphans (foreign keys without a match)
def orphans(child, col, parent, pcol):
    return int((~df[child][col].isin(df[parent][pcol])).sum())
log("orders", "customer_id not in customers", orphans("orders", "customer_id", "customers", "customer_id"))
log("order_items", "order_id not in orders", orphans("order_items", "order_id", "orders", "order_id"))
log("order_items", "product_id not in products", orphans("order_items", "product_id", "products", "product_id"))
log("order_items", "seller_id not in sellers", orphans("order_items", "seller_id", "sellers", "seller_id"))
log("payments", "order_id not in orders", orphans("payments", "order_id", "orders", "order_id"))
log("reviews", "order_id not in orders", orphans("reviews", "order_id", "orders", "order_id"))
log("orders", "orders with no items", orphans("orders", "order_id", "order_items", "order_id"))
log("customers", "zip prefix not in geolocation", orphans("customers", "customer_zip_code_prefix", "geolocation", "geolocation_zip_code_prefix"))

# 4. Customers: per-order id vs real person
c = df["customers"]
log("customers", "distinct customer_id", c.customer_id.nunique())
log("customers", "distinct customer_unique_id", c.customer_unique_id.nunique(), "real customers")

# 5. Orders: status, dates, coverage
o = df["orders"].copy()
for col in [c for c in o.columns if "date" in c or "timestamp" in c or c.endswith("_at")]:
    o[col] = pd.to_datetime(o[col])
for status, n in o.order_status.value_counts().items():
    log("orders", f"status = {status}", int(n), f"{n / len(o):.1%}")
deliv = o[o.order_status == "delivered"]
log("orders", "delivered but no delivered_customer_date", int(deliv.order_delivered_customer_date.isna().sum()))
log("orders", "approved before purchase", int((o.order_approved_at < o.order_purchase_timestamp).sum()))
log("orders", "delivered to customer before carrier", int((o.order_delivered_customer_date < o.order_delivered_carrier_date).sum()))
late = (deliv.order_delivered_customer_date.dt.normalize() > deliv.order_estimated_delivery_date)
log("orders", "late delivery % (delivered)", f"{late.mean():.1%}")
monthly = o.order_purchase_timestamp.dt.to_period("M").value_counts().sort_index()
log("orders", "first / last purchase month", f"{monthly.index.min()} / {monthly.index.max()}")
for m, n in monthly.items():
    if n < 500:
        log("orders", f"thin month {m}", int(n), "consider excluding")

# 6. Geolocation
g = df["geolocation"]
log("geolocation", "distinct zip prefixes", g.geolocation_zip_code_prefix.nunique())
log("geolocation", "exact duplicate rows", int(g.duplicated().sum()))
outside = ~g.geolocation_lat.between(-33.75, 5.27) | ~g.geolocation_lng.between(-73.99, -34.79)
log("geolocation", "points outside Brazil", int(outside.sum()))

# 7. Products and categories
p = df["products"]
log("products", "blank category", int(p.product_category_name.isna().sum()))
missing = set(p.product_category_name.dropna()) - set(df["translation"].product_category_name)
log("products", "categories missing translation", len(missing), ", ".join(sorted(missing)))

# 8. Payments
pay = df["payments"]
for t, n in pay.payment_type.value_counts().items():
    log("payments", f"type = {t}", int(n))
log("payments", "installments = 0", int((pay.payment_installments == 0).sum()))
log("payments", "payment_value = 0", int((pay.payment_value == 0).sum()))
items_total = df["order_items"].assign(t=lambda x: x.price + x.freight_value).groupby("order_id").t.sum()
pay_total = pay.groupby("order_id").payment_value.sum()
diff = (pay_total - items_total).dropna()
log("payments", "orders where payment != items (> R$1)", int((diff.abs() > 1).sum()))

# 9. Headline totals to reconcile with Power BI and the Big Data project
d_items = df["order_items"][df["order_items"].order_id.isin(deliv.order_id)]
log("summary", "GMV delivered (price + freight)", round(float((d_items.price + d_items.freight_value).sum()), 2))
log("summary", "delivered orders", int(deliv.order_id.nunique()))

pd.DataFrame(rows).to_csv(OUT, index=False)
print(f"\nSaved {len(rows)} checks to {OUT}")
