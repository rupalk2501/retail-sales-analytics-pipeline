# Retail Sales & Finance Analytics Pipeline

An end-to-end data pipeline that turns messy, inconsistent raw sales exports into a clean
star-schema data warehouse, ready for SQL analysis and Power BI reporting — built to mirror
the kind of legacy-process automation and Finance-facing analytics work a retail Data
Analytics Engineer role involves.

## Problem

Raw retail sales exports are rarely clean: inconsistent date formats, mixed text casing,
duplicate transactions from repeated exports, and null rows from failed writes are all
common. This project simulates that mess deliberately, then builds a repeatable pipeline
to fix it.

## Architecture

```
raw_sales_export.csv (messy, 9,170 rows)
        │
        ▼
   etl_pipeline.py
   ├─ Extract   : load raw CSV
   ├─ Transform : parse mixed date formats, normalise text casing,
   │              drop duplicates & nulls, engineer revenue + calendar fields
   └─ Load      : write star schema to SQLite + a flat CSV for Power BI
        │
        ▼
retail_analytics.db (star schema)          sales_flat_for_powerbi.csv
├─ fact_sales                               (denormalised, Power BI-ready)
├─ dim_date
├─ dim_product
├─ dim_region
└─ dim_customer_type
        │
        ▼
   analysis_queries.sql (SQL KPIs: window functions, CTEs, YoY growth)
        │
        ▼
   Power BI dashboard (see below)
```

## Data Quality Results

Running the pipeline against the raw export:

| Metric | Value |
|---|---|
| Raw rows ingested | 9,170 |
| Duplicate transactions removed | 148 |
| Invalid/null rows dropped | 216 |
| Clean rows loaded to warehouse | 8,806 |
| Total revenue after cleaning | £809,487.19 |
| Date range | Jan 2024 – Dec 2025 |

## Tech Stack

Python (pandas, numpy) · SQL (SQLite, window functions, CTEs) · Power BI · star schema
dimensional modelling

## Project Structure

```
retail-analytics/
├── data/
│   ├── raw/raw_sales_export.csv          # messy synthetic input
│   └── processed/
│       ├── retail_analytics.db            # star schema SQLite warehouse
│       └── sales_flat_for_powerbi.csv     # flat file for Power BI import
├── scripts/
│   ├── generate_raw_data.py               # synthetic messy data generator
│   └── etl_pipeline.py                    # extract-transform-load pipeline
├── sql/
│   ├── schema.sql                          # star schema DDL
│   └── analysis_queries.sql                # 6 analytical queries (KPIs)
└── README.md
```

## Running It

```bash
pip install pandas numpy
python scripts/generate_raw_data.py   # generates raw/raw_sales_export.csv
python scripts/etl_pipeline.py        # cleans data, builds warehouse
```

Then run any query in `sql/analysis_queries.sql` against `data/processed/retail_analytics.db`
using any SQLite client, or `sqlite3` on the command line.

## Building the Power BI Dashboard

Import `data/processed/sales_flat_for_powerbi.csv` into Power BI Desktop
(**Get Data → Text/CSV**), then build the following:

**Measures (DAX)**
```
Total Revenue = SUM(sales_flat_for_powerbi[revenue])

YoY Growth % =
VAR CurrentRevenue = [Total Revenue]
VAR PriorYearRevenue =
    CALCULATE([Total Revenue], SAMEPERIODLASTYEAR('sales_flat_for_powerbi'[order_date]))
RETURN
    DIVIDE(CurrentRevenue - PriorYearRevenue, PriorYearRevenue)

Average Order Value =
    DIVIDE([Total Revenue], DISTINCTCOUNT(sales_flat_for_powerbi[order_id]))
```

**Recommended visuals (matches the KPI queries in `sql/analysis_queries.sql`)**
1. Card visuals — Total Revenue, Average Order Value, YoY Growth %
2. Line chart — monthly revenue trend, split by category
3. Bar chart — top 10 products by revenue
4. Map or bar chart — revenue by region
5. Donut chart — revenue share by customer channel (Online / In-Store / Click & Collect)
6. Slicers — year, quarter, and category, so the report is genuinely interactive

Once built, export a screenshot or two of the finished report for your portfolio —
the .pbix file itself doesn't need to go in this repo, but a screenshot does.

## What This Demonstrates

- Cleaning and validating real-world messy data before it reaches a warehouse or dashboard
- Dimensional (star schema) data modelling for analytical querying
- SQL proficiency: window functions, CTEs, multi-table joins, YoY comparisons
- Python for automated, repeatable ETL rather than manual spreadsheet cleanup
- Translating raw transactional data into the KPIs a Finance team actually needs
