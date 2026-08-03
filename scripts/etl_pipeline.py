"""
ETL pipeline: raw messy CSV -> cleaned, validated star-schema data warehouse (SQLite).

Stages:
  1. Extract  - load raw export
  2. Transform - parse inconsistent dates, normalise text fields, drop nulls/duplicates,
                 engineer revenue and calendar attributes
  3. Load     - write dimension + fact tables into a SQLite warehouse and a
                 Power-BI-ready flat CSV
"""
import pandas as pd
import numpy as np
import sqlite3
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent
RAW_PATH = PROJECT_ROOT / "data" / "raw" / "raw_sales_export.csv"
DB_PATH = PROJECT_ROOT / "data" / "processed" / "retail_analytics.db"
FLAT_CSV_PATH = PROJECT_ROOT / "data" / "processed" / "sales_flat_for_powerbi.csv"


def extract():
    df = pd.read_csv(RAW_PATH, dtype=str)
    print(f"[EXTRACT] Loaded {len(df)} raw rows")
    return df


def transform(df: pd.DataFrame):
    initial_count = len(df)

    # Drop fully-null rows (bad export artifacts)
    df = df.dropna(how="all")
    df = df[df["order_id"].notna() & (df["order_id"] != "")]

    # Normalise text fields: strip whitespace, consistent title case
    for col in ["category", "region", "customer_type", "product_name"]:
        df[col] = df[col].astype(str).str.strip().str.title()
    df["customer_type"] = df["customer_type"].str.replace(" And ", " & ", regex=False)

    # Parse inconsistent date formats
    df["order_date"] = pd.to_datetime(df["order_date"], format="mixed", dayfirst=True, errors="coerce")
    df = df.dropna(subset=["order_date"])

    # Coerce numeric fields, dropping rows where they're missing/invalid
    df["quantity"] = pd.to_numeric(df["quantity"], errors="coerce")
    df["unit_price"] = pd.to_numeric(df["unit_price"], errors="coerce")
    df = df.dropna(subset=["quantity", "unit_price"])
    df["quantity"] = df["quantity"].astype(int)

    # Remove exact duplicate transactions
    before_dedup = len(df)
    df = df.drop_duplicates(subset=["order_id", "order_date", "category", "product_name",
                                     "region", "customer_type", "quantity", "unit_price"])
    duplicates_removed = before_dedup - len(df)

    # Engineer revenue and calendar attributes
    df["revenue"] = (df["quantity"] * df["unit_price"]).round(2)
    df["order_year"] = df["order_date"].dt.year
    df["order_month"] = df["order_date"].dt.month
    df["order_month_name"] = df["order_date"].dt.strftime("%b")
    df["order_quarter"] = df["order_date"].dt.quarter
    df["day_of_week"] = df["order_date"].dt.day_name()

    print(f"[TRANSFORM] {initial_count} raw rows -> {len(df)} clean rows "
          f"({duplicates_removed} duplicates removed, "
          f"{initial_count - len(df) - duplicates_removed} invalid/null rows dropped)")
    return df


def build_star_schema(df: pd.DataFrame):
    # dim_date
    dim_date = (
        df[["order_date", "order_year", "order_month", "order_month_name", "order_quarter", "day_of_week"]]
        .drop_duplicates()
        .reset_index(drop=True)
    )
    dim_date.insert(0, "date_key", dim_date.index + 1)

    # dim_product
    dim_product = (
        df[["category", "product_name"]]
        .drop_duplicates()
        .reset_index(drop=True)
    )
    dim_product.insert(0, "product_key", dim_product.index + 1)

    # dim_region
    dim_region = pd.DataFrame({"region": sorted(df["region"].unique())})
    dim_region.insert(0, "region_key", dim_region.index + 1)

    # dim_customer_type
    dim_customer = pd.DataFrame({"customer_type": sorted(df["customer_type"].unique())})
    dim_customer.insert(0, "customer_type_key", dim_customer.index + 1)

    # fact_sales
    fact = df.merge(dim_date, on=["order_date", "order_year", "order_month", "order_month_name",
                                   "order_quarter", "day_of_week"])
    fact = fact.merge(dim_product, on=["category", "product_name"])
    fact = fact.merge(dim_region, on="region")
    fact = fact.merge(dim_customer, on="customer_type")

    fact_sales = fact[["order_id", "date_key", "product_key", "region_key",
                        "customer_type_key", "quantity", "unit_price", "revenue"]].reset_index(drop=True)

    return dim_date, dim_product, dim_region, dim_customer, fact_sales


def load(dim_date, dim_product, dim_region, dim_customer, fact_sales, df_clean):
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)

    dim_date.to_sql("dim_date", conn, if_exists="replace", index=False)
    dim_product.to_sql("dim_product", conn, if_exists="replace", index=False)
    dim_region.to_sql("dim_region", conn, if_exists="replace", index=False)
    dim_customer.to_sql("dim_customer_type", conn, if_exists="replace", index=False)
    fact_sales.to_sql("fact_sales", conn, if_exists="replace", index=False)

    conn.execute("CREATE INDEX IF NOT EXISTS idx_fact_date ON fact_sales(date_key)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_fact_product ON fact_sales(product_key)")
    conn.commit()
    conn.close()
    print(f"[LOAD] Wrote star schema to {DB_PATH} "
          f"({len(fact_sales)} fact rows, {len(dim_date)} dates, {len(dim_product)} products)")

    # Also write a single flat, denormalised CSV — easiest format for a first Power BI import
    flat = df_clean[["order_id", "order_date", "order_year", "order_month_name", "order_quarter",
                      "category", "product_name", "region", "customer_type",
                      "quantity", "unit_price", "revenue"]].sort_values("order_date")
    flat.to_csv(FLAT_CSV_PATH, index=False)
    print(f"[LOAD] Wrote Power BI-ready flat file to {FLAT_CSV_PATH} ({len(flat)} rows)")


if __name__ == "__main__":
    raw = extract()
    clean = transform(raw)
    dim_date, dim_product, dim_region, dim_customer, fact_sales = build_star_schema(clean)
    load(dim_date, dim_product, dim_region, dim_customer, fact_sales, clean)

    total_revenue = clean["revenue"].sum()
    print(f"\n[SUMMARY] Total revenue after cleaning: £{total_revenue:,.2f}")
    print(f"[SUMMARY] Date range: {clean['order_date'].min().date()} to {clean['order_date'].max().date()}")
