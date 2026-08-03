-- Star schema for retail sales analytics warehouse
-- One fact table (transactions) surrounded by descriptive dimension tables

CREATE TABLE dim_date (
    date_key        INTEGER PRIMARY KEY,
    order_date      DATE NOT NULL,
    order_year      INTEGER NOT NULL,
    order_month     INTEGER NOT NULL,
    order_month_name TEXT NOT NULL,
    order_quarter   INTEGER NOT NULL,
    day_of_week     TEXT NOT NULL
);

CREATE TABLE dim_product (
    product_key     INTEGER PRIMARY KEY,
    category        TEXT NOT NULL,
    product_name    TEXT NOT NULL
);

CREATE TABLE dim_region (
    region_key      INTEGER PRIMARY KEY,
    region          TEXT NOT NULL
);

CREATE TABLE dim_customer_type (
    customer_type_key INTEGER PRIMARY KEY,
    customer_type      TEXT NOT NULL
);

CREATE TABLE fact_sales (
    order_id           INTEGER,
    date_key            INTEGER REFERENCES dim_date(date_key),
    product_key         INTEGER REFERENCES dim_product(product_key),
    region_key           INTEGER REFERENCES dim_region(region_key),
    customer_type_key     INTEGER REFERENCES dim_customer_type(customer_type_key),
    quantity             INTEGER NOT NULL,
    unit_price           DECIMAL(10,2) NOT NULL,
    revenue               DECIMAL(10,2) NOT NULL
);

CREATE INDEX idx_fact_date ON fact_sales(date_key);
CREATE INDEX idx_fact_product ON fact_sales(product_key);
CREATE INDEX idx_fact_region ON fact_sales(region_key);
