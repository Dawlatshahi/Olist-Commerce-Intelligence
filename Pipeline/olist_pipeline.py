"""
Olist cleaning pipeline: raw Kaggle CSVs -> clean, typed tables for Power BI.

Replaces the Power Query cleaning (PowerBI/PowerQuery/*.pq) with one Python run,
so Power BI only has to load finished tables and set relationships.

Usage (from the repo root):
    pip install -r Pipeline/requirements.txt
    python Pipeline/olist_pipeline.py
    python Pipeline/olist_pipeline.py --raw "D:/olist" --out Data/Processed   # other folders

Outputs (Data/Processed/):
    parquet/<table>.parquet   typed files, the ones to import in Power BI
    csv/<table>.csv           same tables as CSV (readable, for GitHub / Spark)
    row_counts.csv            row count after every step, with the expected count
    pipeline_log.txt          the same log as printed on screen
"""
from __future__ import annotations

import argparse
import sys
import time
import unicodedata
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[1]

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

# Counts from the Power BI work (handoff, DQ_Report.md). None = no reference number.
EXPECTED = {
    "raw.orders": 99_441, "raw.order_items": 112_650, "raw.payments": 103_886,
    "raw.reviews": 99_224, "raw.customers": 99_441, "raw.sellers": 3_095,
    "raw.products": 32_951, "raw.geolocation": 1_000_163, "raw.translation": 71,
    "stg_category_translation": 73,
    "stg_geolocation.after_exact_dedupe": 738_332,
    "stg_geolocation.after_brazil_box": 738_299,
    "geo_by_zip": 19_010,
    "items_by_order": 98_666,
    "payments_by_order": 99_440,
    "reviews_latest": 98_673,
    "fact_orders": 99_441, "fact_order_items": 112_650, "fact_payments": 103_886,
    "fact_reviews": 98_673,
    "dim_customer": 96_096, "dim_seller": 3_095, "dim_product": 32_951,
    "dim_order_status": 8, "dim_payment_type": 5, "dim_date": 1_096, "dim_month_offset": 25, "state_lookup": 27,
}

SNAPSHOT = pd.Timestamp("2018-09-01")          # RFM snapshot date
BRAZIL_BOX = {"lat": (-33.75, 5.27), "lng": (-73.99, -34.79)}


# ---------------------------------------------------------------- logging
class RunLog:
    def __init__(self):
        self.rows: list[dict] = []
        self.lines: list[str] = []

    def say(self, text: str = ""):
        print(text)
        self.lines.append(text)

    def count(self, step: str, df_or_n, note: str = ""):
        n = df_or_n if isinstance(df_or_n, (int, np.integer)) else len(df_or_n)
        exp = EXPECTED.get(step)
        match = "" if exp is None else ("OK" if n == exp else "DIFF")
        self.rows.append({"step": step, "rows": int(n), "expected": exp, "match": match, "note": note})
        flag = "" if not match else f"  expected {exp:,} -> {match}"
        self.say(f"  {step:<42} {n:>10,}{flag}  {note}".rstrip())

    def fact(self, label: str, value, note: str = ""):
        """A data quality number (not a table size), kept in the same log."""
        self.rows.append({"step": f"dq: {label}", "rows": int(value), "expected": None, "match": "", "note": note})
        self.say(f"    - {label:<40} {int(value):>10,}  {note}".rstrip())


# ---------------------------------------------------------------- helpers
def clean_text(value):
    """Same idea as fn_CleanText.pq: trim, lower, drop accents, single spaces, Title Case.
    'SAO PAULO ', 'são paulo', 'Sao  Paulo' -> 'Sao Paulo'. Empty -> missing."""
    if value is None or (isinstance(value, float) and np.isnan(value)):
        return None
    text = unicodedata.normalize("NFKD", str(value).strip().lower())
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = " ".join(text.split())
    return text.title() if text else None


def clean_city_column(series: pd.Series) -> pd.Series:
    # Clean each distinct spelling once (fast on 1M rows), then map back.
    uniques = pd.Series(series.dropna().unique())
    mapping = dict(zip(uniques, uniques.map(clean_text)))
    return series.map(mapping).astype("string")


def pad_zip(series: pd.Series) -> pd.Series:
    return series.astype("string").str.strip().str.zfill(5)


def mode_per_group(df: pd.DataFrame, key: str, col: str) -> pd.Series:
    """Most common value per group. Ties: alphabetically first (deterministic)."""
    counts = df.groupby([key, col], observed=True).size().reset_index(name="n")
    counts = counts.sort_values([key, "n", col], ascending=[True, False, True])
    return counts.drop_duplicates(key).set_index(key)[col]


def read_raw(raw: Path, name: str) -> pd.DataFrame:
    path = raw / FILES[name]
    if not path.exists():
        sys.exit(f"Missing raw file: {path}\nPut the 9 Kaggle CSVs in {raw} (see Data/Raw/README.md).")
    # Everything as text first, so nothing is guessed (zip codes keep leading zeros).
    # utf-8-sig removes the byte-order mark that broke the translation file in Power Query.
    return pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8-sig")


def blank_to_na(series: pd.Series) -> pd.Series:
    return series.mask(series.eq(""))


def to_datetime(series: pd.Series) -> pd.Series:
    return pd.to_datetime(blank_to_na(series), format="%Y-%m-%d %H:%M:%S", errors="raise")


def to_number(series: pd.Series, kind: str = "float") -> pd.Series:
    s = pd.to_numeric(blank_to_na(series), errors="raise")
    return s.astype("Int64") if kind == "int" else s.astype("float64")


def text_cols(df: pd.DataFrame, cols) -> pd.DataFrame:
    for c in cols:
        df[c] = blank_to_na(df[c]).astype("string")
    return df


def days_between(later: pd.Series, earlier: pd.Series) -> pd.Series:
    return (later - earlier).dt.total_seconds() / 86_400


# ---------------------------------------------------------------- 1. staging
def stage(raw: Path, log: RunLog) -> dict[str, pd.DataFrame]:
    log.say("\n[1] Raw files")
    r = {name: read_raw(raw, name) for name in FILES}
    for name, d in r.items():
        log.count(f"raw.{name}", d)

    s: dict[str, pd.DataFrame] = {}
    log.say("\n[2] Staging (types set here, once)")

    # orders
    o = text_cols(r["orders"].copy(), ["order_id", "customer_id", "order_status"])
    for c in ["order_purchase_timestamp", "order_approved_at", "order_delivered_carrier_date",
              "order_delivered_customer_date", "order_estimated_delivery_date"]:
        o[c] = to_datetime(o[c])
    s["orders"] = o
    log.count("stg_orders", o)
    log.fact("empty order_approved_at", o["order_approved_at"].isna().sum())
    log.fact("empty order_delivered_carrier_date", o["order_delivered_carrier_date"].isna().sum())
    log.fact("empty order_delivered_customer_date", o["order_delivered_customer_date"].isna().sum())

    # order items
    i = text_cols(r["order_items"].copy(), ["order_id", "product_id", "seller_id"])
    i["order_item_id"] = to_number(i["order_item_id"], "int")
    i["shipping_limit_date"] = to_datetime(i["shipping_limit_date"])
    i["price"] = to_number(i["price"])
    i["freight_value"] = to_number(i["freight_value"])
    s["order_items"] = i
    log.count("stg_order_items", i)

    # payments
    p = text_cols(r["payments"].copy(), ["order_id", "payment_type"])
    p["payment_sequential"] = to_number(p["payment_sequential"], "int")
    p["payment_installments"] = to_number(p["payment_installments"], "int")
    p["payment_value"] = to_number(p["payment_value"])
    s["payments"] = p
    log.count("stg_payments", p)

    # reviews (comments contain line breaks inside quotes; the csv reader keeps them in one row)
    rv = text_cols(r["reviews"].copy(), ["review_id", "order_id", "review_comment_title", "review_comment_message"])
    rv["review_score"] = to_number(rv["review_score"], "int")
    rv["review_creation_date"] = to_datetime(rv["review_creation_date"])
    rv["review_answer_timestamp"] = to_datetime(rv["review_answer_timestamp"])
    s["reviews"] = rv
    log.count("stg_reviews", rv)

    # customers / sellers: zip prefix as 5-character text
    c = text_cols(r["customers"].copy(), ["customer_id", "customer_unique_id", "customer_city", "customer_state"])
    c["customer_zip_code_prefix"] = pad_zip(c["customer_zip_code_prefix"])
    c["customer_state"] = c["customer_state"].str.strip().str.upper()
    s["customers"] = c
    log.count("stg_customers", c)
    log.fact("distinct customer_unique_id", c["customer_unique_id"].nunique(), "real customers")

    se = text_cols(r["sellers"].copy(), ["seller_id", "seller_city", "seller_state"])
    se["seller_zip_code_prefix"] = pad_zip(se["seller_zip_code_prefix"])
    se["seller_state"] = se["seller_state"].str.strip().str.upper()
    s["sellers"] = se
    log.count("stg_sellers", se)

    # products: fix column-name typos, empty strings -> missing
    pr = r["products"].rename(columns={"product_name_lenght": "product_name_length",
                                       "product_description_lenght": "product_description_length"})
    log.fact("empty product_category_name", (pr["product_category_name"] == "").sum(), "-> missing")
    pr = text_cols(pr, ["product_id", "product_category_name"])
    for col in ["product_name_length", "product_description_length", "product_photos_qty"]:
        pr[col] = to_number(pr[col], "int")
    for col in ["product_weight_g", "product_length_cm", "product_height_cm", "product_width_cm"]:
        pr[col] = to_number(pr[col])
    s["products"] = pr
    log.count("stg_products", pr)

    # category translation: + 2 rows missing from the source file
    t = text_cols(r["translation"].copy(), ["product_category_name", "product_category_name_english"])
    extra = pd.DataFrame({
        "product_category_name": ["pc_gamer", "portateis_cozinha_e_preparadores_de_alimentos"],
        "product_category_name_english": ["pc_gamer", "portable_kitchen_and_food_preparers"],
    }).astype("string")
    t = pd.concat([t, extra], ignore_index=True).drop_duplicates("product_category_name")
    s["translation"] = t
    log.count("stg_category_translation", t)

    # geolocation: exact duplicates removed on the raw text (as in Power Query)
    g = r["geolocation"]
    lat, lng = pd.to_numeric(g["geolocation_lat"]), pd.to_numeric(g["geolocation_lng"])
    (lat0, lat1), (lng0, lng1) = BRAZIL_BOX["lat"], BRAZIL_BOX["lng"]
    log.fact("raw points outside the Brazil box", (~(lat.between(lat0, lat1) & lng.between(lng0, lng1))).sum(),
             "before dedupe")
    log.fact("geolocation exact duplicate rows", g.duplicated().sum(), "removed")
    g = g.drop_duplicates().copy()
    log.count("stg_geolocation.after_exact_dedupe", g)
    g["geolocation_zip_code_prefix"] = pad_zip(g["geolocation_zip_code_prefix"])
    g["geolocation_lat"] = to_number(g["geolocation_lat"])
    g["geolocation_lng"] = to_number(g["geolocation_lng"])
    g = text_cols(g, ["geolocation_city", "geolocation_state"])
    s["geolocation"] = g
    return s


# ---------------------------------------------------------------- 2. geography
def build_geo(s, reference: Path, log: RunLog):
    log.say("\n[3] Geography")
    g = s["geolocation"]
    (lat0, lat1), (lng0, lng1) = BRAZIL_BOX["lat"], BRAZIL_BOX["lng"]
    inside = g["geolocation_lat"].between(lat0, lat1) & g["geolocation_lng"].between(lng0, lng1)
    log.fact("points outside the Brazil box", (~inside).sum(), "removed (after dedupe)")
    g = g[inside].copy()
    log.count("stg_geolocation.after_brazil_box", g)

    # City-name cleaning: the step that was never applied in Power Query.
    raw_names = g["geolocation_city"].nunique()
    g["geolocation_city"] = clean_city_column(g["geolocation_city"])
    log.fact("distinct geo city names, raw", raw_names)
    log.fact("distinct geo city names, cleaned", g["geolocation_city"].nunique())

    key = "geolocation_zip_code_prefix"
    grp = g.groupby(key)
    geo = pd.DataFrame({
        "geo_lat": grp["geolocation_lat"].median(),
        "geo_lng": grp["geolocation_lng"].median(),
        "geo_points": grp.size().astype("Int64"),
    })
    geo["geo_city"] = mode_per_group(g, key, "geolocation_city")
    geo["geo_state"] = mode_per_group(g, key, "geolocation_state")
    geo = geo.reset_index().rename(columns={key: "zip_prefix"})
    geo = geo[["zip_prefix", "geo_lat", "geo_lng", "geo_city", "geo_state", "geo_points"]]
    log.count("geo_by_zip", geo)

    states = pd.read_csv(reference / "state_lookup.csv", dtype=str).astype("string")
    log.count("state_lookup", states)
    return geo, states


# ---------------------------------------------------------------- 3. order-level aggregates
def build_aggregates(s, log: RunLog):
    log.say("\n[4] Order-level aggregates")
    i = s["order_items"]
    items = i.groupby("order_id").agg(
        item_count=("order_item_id", "size"),
        items_price=("price", "sum"),
        items_freight=("freight_value", "sum"),
        seller_count=("seller_id", "nunique"),
    ).reset_index()
    items["item_count"] = items["item_count"].astype("Int64")
    items["seller_count"] = items["seller_count"].astype("Int64")
    log.count("items_by_order", items)

    pay = s["payments"].groupby("order_id").agg(
        payment_total=("payment_value", "sum"),
        max_installments=("payment_installments", "max"),
    ).reset_index()
    log.count("payments_by_order", pay)

    rv = s["reviews"]
    per_order = rv.groupby("order_id").size()
    log.fact("orders with 2+ reviews", (per_order > 1).sum(), "keep the latest")
    log.fact("extra review rows dropped", (per_order - 1).sum())
    latest = (rv.sort_values(["order_id", "review_answer_timestamp", "review_creation_date"],
                             ascending=[True, False, False])
                .drop_duplicates("order_id"))
    log.count("reviews_latest", latest)
    return items, pay, latest


# ---------------------------------------------------------------- 4. facts
def build_fact_orders(s, items, pay, latest, log: RunLog) -> pd.DataFrame:
    log.say("\n[5] Facts")
    o = s["orders"].merge(s["customers"][["customer_id", "customer_unique_id"]], on="customer_id", how="left")

    o["purchase_date"] = o["order_purchase_timestamp"].dt.normalize()
    o["delivered_date"] = o["order_delivered_customer_date"].dt.normalize()
    o["estimated_date"] = o["order_estimated_delivery_date"].dt.normalize()

    purchase, approved = o["order_purchase_timestamp"], o["order_approved_at"]
    carrier, delivered = o["order_delivered_carrier_date"], o["order_delivered_customer_date"]
    status_delivered = o["order_status"].eq("delivered")

    o["is_delivered"] = (status_delivered & delivered.notna()).astype("boolean")

    # Date problems (each part is counted in the log)
    approved_before_purchase = approved.notna() & (approved < purchase)
    delivered_before_carrier = carrier.notna() & delivered.notna() & (delivered < carrier)
    delivered_before_purchase = delivered.notna() & (delivered < purchase)
    delivered_no_date = status_delivered & delivered.isna()
    o["dq_date_issue"] = (approved_before_purchase | delivered_before_carrier |
                          delivered_before_purchase | delivered_no_date).astype("boolean")
    log.fact("approved before purchase", approved_before_purchase.sum())
    log.fact("delivered before carrier pickup", delivered_before_carrier.sum())
    log.fact("delivered before purchase", delivered_before_purchase.sum())
    log.fact("status delivered, no delivery date", delivered_no_date.sum())
    log.fact("dq_date_issue = True", o["dq_date_issue"].sum())

    isdel = o["is_delivered"].fillna(False).astype(bool)
    o["delivery_days"] = days_between(delivered, purchase).where(isdel)
    o["estimated_days"] = (o["estimated_date"] - o["purchase_date"]).dt.days.astype("Int64")
    o["late_days"] = (o["delivered_date"] - o["estimated_date"]).dt.days.where(isdel).astype("Int64")
    o["is_late"] = (o["late_days"] > 0).astype("boolean")          # missing when not delivered
    o["approval_hours"] = (approved - purchase).dt.total_seconds() / 3600
    o["to_carrier_days"] = days_between(carrier, purchase)
    o["last_mile_days"] = days_between(delivered, carrier)

    o = o.merge(items, on="order_id", how="left")
    o["has_items"] = o["item_count"].notna().astype("boolean")
    o["order_gmv"] = o["items_price"].fillna(0) + o["items_freight"].fillna(0)
    no_items = o[~o["has_items"].astype(bool)]
    log.fact("orders with no items", len(no_items), "kept, has_items = False")
    for status, n in no_items["order_status"].value_counts().items():
        log.fact(f"  no items, status {status}", n)

    o = o.merge(pay, on="order_id", how="left")
    log.fact("orders with no payment", o["payment_total"].isna().sum())
    o = o.merge(latest[["order_id", "review_score"]], on="order_id", how="left")

    first = o.groupby("customer_unique_id")["purchase_date"].min().rename("first_purchase_date")
    o = o.merge(first, on="customer_unique_id", how="left")
    o["months_since_first"] = ((o["purchase_date"].dt.year - o["first_purchase_date"].dt.year) * 12
                               + o["purchase_date"].dt.month - o["first_purchase_date"].dt.month).astype("Int64")
    o["is_first_order"] = (o["purchase_date"] == o["first_purchase_date"]).astype("boolean")

    cols = ["order_id", "customer_unique_id", "order_status", "order_purchase_timestamp",
            "purchase_date", "delivered_date", "estimated_date",
            "is_delivered", "is_late", "late_days", "delivery_days", "estimated_days",
            "approval_hours", "to_carrier_days", "last_mile_days", "dq_date_issue", "has_items",
            "item_count", "seller_count", "items_price", "items_freight", "order_gmv",
            "payment_total", "max_installments", "review_score",
            "first_purchase_date", "months_since_first", "is_first_order"]
    o = o[cols]
    log.count("fact_orders", o)
    return o


def build_other_facts(s, latest, fo: pd.DataFrame, log: RunLog):
    # fact_order_items: order columns copied in (facts never relate to each other)
    oc = fo[["order_id", "customer_unique_id", "order_status", "purchase_date", "is_delivered",
             "is_late", "late_days", "delivery_days", "review_score", "dq_date_issue"]]
    i = s["order_items"].merge(oc, on="order_id", how="left")
    i["order_line_id"] = i["order_id"] + "-" + i["order_item_id"].astype("string")
    i["line_gmv"] = i["price"] + i["freight_value"]
    i = i[["order_line_id", "order_id", "order_item_id", "product_id", "seller_id", "customer_unique_id",
           "purchase_date", "order_status", "shipping_limit_date", "price", "freight_value", "line_gmv",
           "is_delivered", "is_late", "late_days", "delivery_days", "review_score", "dq_date_issue"]]
    log.count("fact_order_items", i)

    # fact_payments: installments below 1 -> 1
    p = s["payments"].copy()
    bad = p["payment_installments"].isna() | (p["payment_installments"] < 1)
    log.fact("payments with installments < 1", bad.sum(), "set to 1")
    log.fact("payments with type not_defined", (p["payment_type"] == "not_defined").sum(), "kept")
    log.fact("payments with value 0", (p["payment_value"] == 0).sum(), "kept")
    p.loc[bad, "payment_installments"] = 1
    p = p.merge(fo[["order_id", "customer_unique_id", "purchase_date", "order_status", "is_delivered"]],
                on="order_id", how="left")
    log.count("fact_payments", p)

    # fact_reviews: one row per order (latest review); long text dropped
    r = latest.merge(fo[["order_id", "customer_unique_id", "purchase_date", "is_late", "late_days", "delivery_days"]],
                     on="order_id", how="left")
    r["review_date"] = r["review_creation_date"].dt.normalize()
    r["sentiment"] = np.select([r["review_score"] >= 4, r["review_score"] == 3],
                               ["Positive", "Neutral"], "Negative")
    r["sentiment"] = r["sentiment"].astype("string")
    msg = r["review_comment_message"]
    r["has_comment"] = (msg.notna() & msg.str.strip().ne("")).fillna(False).astype("boolean")
    r["response_hours"] = (r["review_answer_timestamp"] - r["review_creation_date"]).dt.total_seconds() / 3600
    r = r.drop(columns=["review_comment_title", "review_comment_message"])
    log.count("fact_reviews", r)
    return i, p, r


# ---------------------------------------------------------------- 5. dimensions
def build_dims(s, geo, states, fo, log: RunLog):
    log.say("\n[6] Dimensions")
    geo_small = geo[["zip_prefix", "geo_lat", "geo_lng"]].rename(columns={"geo_lat": "latitude", "geo_lng": "longitude"})

    # dim_customer: location from the customer's latest order
    o = s["orders"][["customer_id", "order_purchase_timestamp"]].merge(s["customers"], on="customer_id", how="inner")
    latest = (o.sort_values("order_purchase_timestamp", ascending=False)
                .drop_duplicates("customer_unique_id"))
    cu = latest.rename(columns={"customer_zip_code_prefix": "zip_prefix", "customer_state": "state"})
    raw_names = cu["customer_city"].nunique()
    cu["city"] = clean_city_column(cu["customer_city"])
    log.fact("customer city names raw -> cleaned", raw_names, f"-> {cu['city'].nunique():,}")
    cu = cu[["customer_unique_id", "zip_prefix", "city", "state"]]
    cu = cu.merge(geo_small, on="zip_prefix", how="left").merge(states, on="state", how="left")
    log.fact("customer zip prefixes not in geo_by_zip", cu.loc[cu["latitude"].isna(), "zip_prefix"].nunique(),
             "lat/lng left blank")

    hist = fo.groupby("customer_unique_id").agg(
        first_order_date=("purchase_date", "min"),
        last_order_date=("purchase_date", "max"),
        orders_all=("order_id", "size")).reset_index()
    cu = cu.merge(hist, on="customer_unique_id", how="left")
    cu["orders_all"] = cu["orders_all"].astype("Int64")
    cu["cohort_month"] = cu["first_order_date"].dt.to_period("M").dt.to_timestamp()

    # RFM on delivered orders at snapshot 2018-09-01
    d = fo[fo["is_delivered"].fillna(False).astype(bool)]
    rfm = d.groupby("customer_unique_id").agg(
        last_delivered_purchase=("purchase_date", "max"),
        frequency=("order_id", "size"),
        monetary=("order_gmv", "sum")).reset_index()
    rfm["recency_days"] = (SNAPSHOT - rfm["last_delivered_purchase"]).dt.days
    rc = np.percentile(rfm["recency_days"], [20, 40, 60, 80])     # linear method = Excel PERCENTILE.INC
    mc = np.percentile(rfm["monetary"], [20, 40, 60, 80])
    rfm["r_score"] = 5 - np.searchsorted(rc, rfm["recency_days"], side="left")   # low recency = 5
    rfm["m_score"] = 1 + np.searchsorted(mc, rfm["monetary"], side="left")
    rfm["f_score"] = np.select([rfm["frequency"] >= 3, rfm["frequency"] == 2], [5, 3], 1)
    R, F, M = rfm["r_score"], rfm["f_score"], rfm["m_score"]
    rfm["rfm_segment"] = np.select(
        [(F >= 3) & (R >= 4), F >= 3, (R >= 4) & (M >= 4), R >= 4, (R <= 2) & (M >= 4), R <= 2],
        ["Champions", "Loyal", "Promising - High Value", "New - Low Value", "At Risk - High Value", "Lost"],
        "Needs Attention")
    rfm["rfm_code"] = R.astype(str) + F.astype(str) + M.astype(str)
    for col in ["recency_days", "frequency", "r_score", "f_score", "m_score"]:
        rfm[col] = rfm[col].astype("Int64")
    rfm = rfm.drop(columns="last_delivered_purchase")
    cu = cu.merge(rfm, on="customer_unique_id", how="left")
    cu["rfm_segment"] = cu["rfm_segment"].fillna("No Delivered Orders")
    cu["customer_type"] = np.where(cu["orders_all"] > 1, "Repeat", "One-time")
    for col in ["rfm_segment", "rfm_code", "customer_type"]:
        cu[col] = cu[col].astype("string")
    log.fact("customers with no delivered order", (cu["rfm_segment"] == "No Delivered Orders").sum(),
             "rfm_segment = No Delivered Orders")
    cu = cu[["customer_unique_id", "zip_prefix", "city", "state", "state_name", "region", "latitude", "longitude",
             "first_order_date", "last_order_date", "cohort_month", "orders_all", "customer_type",
             "recency_days", "frequency", "monetary", "r_score", "f_score", "m_score", "rfm_code", "rfm_segment"]]
    log.count("dim_customer", cu)

    # dim_seller
    se = s["sellers"].rename(columns={"seller_zip_code_prefix": "zip_prefix", "seller_state": "state"})
    raw_names = se["seller_city"].nunique()
    se["city"] = clean_city_column(se["seller_city"])
    log.fact("seller city names raw -> cleaned", raw_names, f"-> {se['city'].nunique():,}")
    se = se.merge(geo_small, on="zip_prefix", how="left").merge(states, on="state", how="left")
    log.fact("seller zip prefixes not in geo_by_zip", se.loc[se["latitude"].isna(), "zip_prefix"].nunique(),
             "lat/lng left blank")
    se["seller_label"] = ("Seller " + se["seller_id"].str[:6]).astype("string")
    se = se[["seller_id", "seller_label", "zip_prefix", "city", "state", "state_name", "region", "latitude", "longitude"]]
    log.count("dim_seller", se)

    # dim_product
    pr = s["products"].merge(s["translation"], on="product_category_name", how="left")
    log.fact("products with no category translation",
             (pr["product_category_name"].notna() & pr["product_category_name_english"].isna()).sum())
    pr["category_en"] = (pr["product_category_name_english"].fillna(pr["product_category_name"])
                         .fillna("unknown").astype("string"))
    pr["category"] = pr["category_en"].str.replace("_", " ").str.title()
    pr["weight_kg"] = pr["product_weight_g"] / 1000
    pr["volume_cm3"] = pr["product_length_cm"] * pr["product_height_cm"] * pr["product_width_cm"]
    w = pr["weight_kg"]
    pr["size_band"] = pd.Series(np.select(
        [w.isna(), w < 1, w < 5, w < 15],
        ["Unknown", "Small (<1 kg)", "Medium (1-5 kg)", "Large (5-15 kg)"], "Bulky (15+ kg)"), dtype="string")
    pr["product_label"] = ("Product " + pr["product_id"].str[:6]).astype("string")
    pr = pr[["product_id", "product_label", "category", "category_en", "product_category_name",
             "product_photos_qty", "product_name_length", "product_description_length",
             "weight_kg", "volume_cm3", "size_band"]]
    log.count("dim_product", pr)

    status = pd.DataFrame(
        [("created", "Created", "In progress", 1), ("approved", "Approved", "In progress", 2),
         ("invoiced", "Invoiced", "In progress", 3), ("processing", "Processing", "In progress", 4),
         ("shipped", "Shipped", "In progress", 5), ("delivered", "Delivered", "Delivered", 6),
         ("unavailable", "Unavailable", "Cancelled", 7), ("canceled", "Canceled", "Cancelled", 8)],
        columns=["order_status", "status_label", "status_group", "sort_order"])
    log.count("dim_order_status", status)

    ptype = pd.DataFrame(
        [("credit_card", "Credit card", 1), ("boleto", "Boleto (bank slip)", 2), ("voucher", "Voucher", 3),
         ("debit_card", "Debit card", 4), ("not_defined", "Other / not defined", 5)],
        columns=["payment_type", "payment_method", "sort_order"])
    log.count("dim_payment_type", ptype)

    # dim_date (same columns as DAX/dim_date.dax)
    dates = pd.date_range("2016-01-01", "2018-12-31", freq="D")
    dd = pd.DataFrame({"Date": dates})
    dd["Year"] = dates.year
    dd["Quarter"] = "Q" + dates.quarter.astype(str)
    dd["Year Quarter"] = dates.year.astype(str) + " Q" + dates.quarter.astype(str)
    dd["Month Number"] = dates.month
    dd["Month Name"] = dates.strftime("%b")
    dd["Year Month"] = dates.strftime("%Y-%m")
    dd["Year Month Sort"] = dates.year * 100 + dates.month
    dd["Month Start"] = dates.to_period("M").to_timestamp()
    dd["Weekday Number"] = dates.weekday + 1                      # Monday = 1, like WEEKDAY(.., 2)
    dd["Week Start"] = dates - pd.to_timedelta(dates.weekday, unit="D")
    dd["Weekday Name"] = dates.strftime("%a")
    dd["Is Weekend"] = dd["Weekday Number"] > 5
    dd["Day of Month"] = dates.day
    dd["Is Analysis Window"] = (dates >= "2017-01-01") & (dates <= "2018-08-31")
    log.count("dim_date", dd)

    # dim_month_offset (same as DAX/dim_month_offset.dax): columns of the cohort retention matrix
    mo = pd.DataFrame({"Month Offset": pd.array(range(25), dtype="Int64")})
    log.count("dim_month_offset", mo)

    return {"dim_customer": cu, "dim_seller": se, "dim_product": pr, "dim_order_status": status,
            "dim_payment_type": ptype, "dim_date": dd, "dim_month_offset": mo,
            "state_lookup": states}


# ---------------------------------------------------------------- 6. checks
def check(tables: dict[str, pd.DataFrame], log: RunLog) -> list[str]:
    log.say("\n[7] Checks")
    problems = []

    def must(ok: bool, text: str):
        log.say(f"  {'OK  ' if ok else 'FAIL'} {text}")
        if not ok:
            problems.append(text)

    for name, key in [("fact_orders", "order_id"), ("fact_order_items", "order_line_id"),
                      ("fact_reviews", "order_id"), ("dim_customer", "customer_unique_id"),
                      ("dim_seller", "seller_id"), ("dim_product", "product_id"),
                      ("dim_date", "Date"), ("geo_by_zip", "zip_prefix")]:
        must(tables[name][key].is_unique, f"{name}.{key} is unique")
    fo = tables["fact_orders"]
    must(fo["customer_unique_id"].isin(tables["dim_customer"]["customer_unique_id"]).all(),
         "every fact_orders customer is in dim_customer")
    must(tables["fact_order_items"]["product_id"].isin(tables["dim_product"]["product_id"]).all(),
         "every fact_order_items product is in dim_product")
    must(tables["fact_order_items"]["seller_id"].isin(tables["dim_seller"]["seller_id"]).all(),
         "every fact_order_items seller is in dim_seller")
    dmin, dmax = tables["dim_date"]["Date"].min(), tables["dim_date"]["Date"].max()
    for col in ["purchase_date", "delivered_date", "estimated_date"]:
        s = fo[col].dropna()
        must(s.between(dmin, dmax).all(), f"fact_orders.{col} inside dim_date")
    must(tables["fact_payments"]["payment_installments"].min() >= 1, "installments >= 1")
    for name, df in tables.items():
        for col in df.columns:
            if df[col].dtype == object:
                problems.append(f"{name}.{col} has no fixed type")
    must(not any("no fixed type" in p for p in problems), "every column has a fixed type")
    return problems


# ---------------------------------------------------------------- 7. write
# Columns that hold a calendar date (no time). Written as Date type, so they relate to dim_date[Date].
DATE_ONLY = {"purchase_date", "delivered_date", "estimated_date", "first_purchase_date", "review_date",
             "first_order_date", "last_order_date", "cohort_month", "Date", "Month Start", "Week Start"}


def write(tables: dict[str, pd.DataFrame], out: Path, log: RunLog):
    log.say("\n[8] Writing outputs")
    (out / "parquet").mkdir(parents=True, exist_ok=True)
    (out / "csv").mkdir(parents=True, exist_ok=True)
    for name, df in tables.items():
        df = df.copy()
        for col in df.columns:   # round floats: money and durations to 2 decimals, weight to 3, keep lat/lng
            if pd.api.types.is_float_dtype(df[col]) and col not in ("latitude", "longitude", "geo_lat", "geo_lng"):
                df[col] = df[col].round(3 if col == "weight_kg" else 2)
        pq, csv = df.copy(), df.copy()
        for col in df.columns:
            if pd.api.types.is_string_dtype(df[col]) and col not in DATE_ONLY:
                pq[col] = df[col].astype(object)              # plain Parquet string (not large_string)
            if col in DATE_ONLY:
                pq[col] = df[col].dt.date                     # Parquet date type
                csv[col] = df[col].dt.strftime("%Y-%m-%d")    # 2017-10-02
            elif pd.api.types.is_datetime64_any_dtype(df[col]):
                csv[col] = df[col].dt.strftime("%Y-%m-%d %H:%M:%S")
        pq.to_parquet(out / "parquet" / f"{name}.parquet", index=False)
        csv.to_csv(out / "csv" / f"{name}.csv", index=False, encoding="utf-8")
        log.say(f"  {name:<20} {len(df):>9,} rows  {len(df.columns):>3} columns")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--raw", type=Path, default=REPO / "Data" / "Raw", help="folder with the 9 Kaggle CSVs")
    ap.add_argument("--out", type=Path, default=REPO / "Data" / "Processed", help="output folder")
    ap.add_argument("--reference", type=Path, default=REPO / "Data" / "Reference", help="folder with state_lookup.csv")
    args = ap.parse_args(argv)

    t0 = time.time()
    log = RunLog()
    def short(path: Path) -> str:
        try:
            return str(path.resolve().relative_to(REPO))
        except ValueError:
            return str(path)
    log.say(f"Olist pipeline  raw={short(args.raw)}  out={short(args.out)}")
    s = stage(args.raw, log)
    geo, states = build_geo(s, args.reference, log)
    items, pay, latest = build_aggregates(s, log)
    fo = build_fact_orders(s, items, pay, latest, log)
    foi, fp, fr = build_other_facts(s, latest, fo, log)
    dims = build_dims(s, geo, states, fo, log)

    tables = {"fact_orders": fo, "fact_order_items": foi, "fact_payments": fp, "fact_reviews": fr,
              **dims, "geo_by_zip": geo}
    problems = check(tables, log)
    write(tables, args.out, log)

    diffs = [r for r in log.rows if r["match"] == "DIFF"]
    log.say(f"\nDone in {time.time() - t0:.0f} s. Row counts different from the handoff: {len(diffs)}. "
            f"Failed checks: {len(problems)}.")
    for r in diffs:
        log.say(f"  DIFF {r['step']}: {r['rows']:,} (expected {r['expected']:,})")
    for p in problems:
        log.say(f"  FAIL {p}")

    counts = pd.DataFrame(log.rows)
    counts["expected"] = counts["expected"].astype("Int64")
    counts.to_csv(args.out / "row_counts.csv", index=False)
    (args.out / "pipeline_log.txt").write_text("\n".join(log.lines) + "\n", encoding="utf-8")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
