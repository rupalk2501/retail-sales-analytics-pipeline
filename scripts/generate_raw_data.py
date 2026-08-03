"""
Generates a synthetic, deliberately messy retail sales dataset.
Mimics real-world raw data problems: inconsistent date formats, mixed casing,
nulls, duplicate rows, and inconsistent category naming — the kind of mess
a Data Analytics Engineer is actually hired to clean up.
"""
import random
import csv
from datetime import date, timedelta

from pathlib import Path
SCRIPT_DIR = Path(__file__).resolve().parent
OUTPUT_PATH = SCRIPT_DIR.parent / "data" / "raw" / "raw_sales_export.csv"

random.seed(42)

CATEGORIES = {
    "Womenswear": ["Dress", "Blouse", "Jeans", "Coat", "Knitwear"],
    "Menswear": ["Shirt", "Chinos", "Jacket", "Jumper", "Suit"],
    "Kidswear": ["School Uniform", "Pyjamas", "Trainers", "Coat"],
    "Homeware": ["Bedding Set", "Cushion", "Curtains", "Rug"],
    "Beauty": ["Moisturiser", "Perfume", "Makeup Set"],
}

REGIONS = ["North", "South", "East", "West", "Midlands", "Scotland", "Wales"]
CUSTOMER_TYPES = ["Online", "In-Store", "Click & Collect"]

# Messiness generators
def messy_date(d):
    fmt = random.choice(["%Y-%m-%d", "%d/%m/%Y", "%d-%b-%Y", "%m/%d/%Y"])
    return d.strftime(fmt)

def messy_region(r):
    style = random.random()
    if style < 0.2:
        return r.upper()
    elif style < 0.4:
        return r.lower()
    elif style < 0.5:
        return f" {r} "
    return r

def messy_customer_type(c):
    if random.random() < 0.15:
        return c.replace(" & ", " and ")
    return c

start_date = date(2024, 1, 1)
end_date = date(2025, 12, 31)
days_range = (end_date - start_date).days

rows = []
order_id = 100000

for _ in range(9000):
    order_id += 1
    d = start_date + timedelta(days=random.randint(0, days_range))
    category = random.choice(list(CATEGORIES.keys()))
    product = random.choice(CATEGORIES[category])
    region = random.choice(REGIONS)
    customer_type = random.choice(CUSTOMER_TYPES)
    quantity = random.choices([1, 2, 3, 4, 5], weights=[50, 25, 12, 8, 5])[0]

    base_prices = {
        "Womenswear": (18, 90), "Menswear": (15, 120),
        "Kidswear": (8, 45), "Homeware": (10, 80), "Beauty": (6, 55),
    }
    lo, hi = base_prices[category]
    unit_price = round(random.uniform(lo, hi), 2)

    # Seasonal boost for Nov/Dec (Christmas trading) and back-to-school Aug/Sep for Kidswear
    if d.month in (11, 12):
        quantity = quantity + random.choice([0, 0, 1, 1, 2])
    if category == "Kidswear" and d.month in (8, 9):
        quantity = quantity + random.choice([0, 1, 1, 2])

    row = {
        "order_id": order_id,
        "order_date": messy_date(d),
        "category": category if random.random() > 0.05 else category.upper(),
        "product_name": product,
        "region": messy_region(region),
        "customer_type": messy_customer_type(customer_type),
        "quantity": quantity if random.random() > 0.02 else "",  # occasional missing
        "unit_price": unit_price,
    }
    rows.append(row)

# Inject some exact duplicate rows (common raw-data issue)
duplicates = random.sample(rows, 150)
rows.extend(duplicates)

# Inject a handful of fully null rows (bad export artifacts)
for _ in range(20):
    rows.append({k: "" for k in rows[0].keys()})

random.shuffle(rows)

with open(OUTPUT_PATH, "w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=rows[0].keys())
    writer.writeheader()
    writer.writerows(rows)

print(f"Generated {len(rows)} raw rows (including {len(duplicates)} duplicates and 20 null rows)")
