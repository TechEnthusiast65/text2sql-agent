import os
import random
import sqlite3
from datetime import date, timedelta

random.seed(42)
PATH = "data/shop.sqlite"
if os.path.exists(PATH):
    os.remove(PATH)

conn = sqlite3.connect(PATH)
cur = conn.cursor()

cur.executescript("""
CREATE TABLE cat_ref (
    cat_cd TEXT PRIMARY KEY,      -- category code
    cat_desc TEXT                 -- category description
);
CREATE TABLE prod_mst (
    sku TEXT PRIMARY KEY,
    prod_nm TEXT,
    cat_cd TEXT REFERENCES cat_ref(cat_cd),
    cost_cents INTEGER,           -- our cost per unit, in cents
    active_flg TEXT               -- Y = currently sold, N = discontinued
);
CREATE TABLE cust (
    cust_id INTEGER PRIMARY KEY,
    cust_nm TEXT,
    ctry_cd TEXT,                 -- 2-letter country code; NULL if unknown
    signup_dt TEXT,               -- YYYY-MM-DD
    tier_cd TEXT                  -- B = bronze, S = silver, G = gold
);
CREATE TABLE ord_hdr (
    ord_id INTEGER PRIMARY KEY,
    cust_id INTEGER REFERENCES cust(cust_id),
    ord_dt TEXT,                  -- YYYY-MM-DD
    status_cd TEXT,               -- S = shipped, C = cancelled, P = pending, R = returned
    disc_pct REAL                 -- discount percent on the whole order; NULL = no discount
);
CREATE TABLE ord_item (
    item_id INTEGER PRIMARY KEY,
    ord_id INTEGER REFERENCES ord_hdr(ord_id),
    sku TEXT REFERENCES prod_mst(sku),
    qty INTEGER,
    unit_prc_cents INTEGER        -- selling price per unit, in cents, before discount
);
CREATE TABLE ret (
    ret_id INTEGER PRIMARY KEY,
    ord_id INTEGER REFERENCES ord_hdr(ord_id),
    ret_dt TEXT,                  -- YYYY-MM-DD
    reason_cd TEXT                -- D = defective, W = wrong item, N = no longer needed
);
""")


def rand_date(start, end):
    return (start + timedelta(days=random.randint(0, (end - start).days))).isoformat()


# Categories and products
categories = [("EL", "Electronics"), ("HM", "Home & Kitchen"), ("BK", "Books"),
              ("TY", "Toys"), ("SP", "Sports"), ("CL", "Clothing")]
cur.executemany("INSERT INTO cat_ref VALUES (?, ?)", categories)

product_names = {
    "EL": ["Wireless Mouse", "USB-C Hub", "Bluetooth Speaker", "Webcam", "Power Bank", "Keyboard"],
    "HM": ["Coffee Maker", "Blender", "Air Fryer", "Knife Set", "Desk Lamp", "Kettle"],
    "BK": ["Python Handbook", "SQL Cookbook", "Data Stories", "Cloud Basics", "AI Primer", "Statistics Guide"],
    "TY": ["Puzzle 1000", "Building Blocks", "RC Car", "Board Game", "Plush Bear", "Science Kit"],
    "SP": ["Yoga Mat", "Dumbbell Pair", "Running Belt", "Water Bottle", "Jump Rope", "Tennis Racket"],
    "CL": ["Rain Jacket", "Running Shoes", "Wool Socks", "Denim Jeans", "Cotton Tee", "Baseball Cap"],
}
products = []
price_of = {}
for cat, names in product_names.items():
    for i, name in enumerate(names, start=1):
        sku = f"{cat}-{i:03d}"
        cost = random.randint(500, 8000)
        price_of[sku] = int(cost * random.uniform(1.2, 2.0))
        products.append((sku, name, cat, cost, "Y" if random.random() < 0.85 else "N"))
cur.executemany("INSERT INTO prod_mst VALUES (?, ?, ?, ?, ?)", products)

# Customers
first = ["Aarav", "Priya", "Liam", "Emma", "Noah", "Sofia", "Mateo", "Yuki", "Hannah", "Omar",
         "Chen", "Isabella", "Lucas", "Fatima", "Ethan", "Ana", "Ravi", "Mia", "Jonas", "Zara"]
last = ["Sharma", "Smith", "Garcia", "Tanaka", "Muller", "Silva", "Khan", "Brown",
        "Wang", "Rossi", "Das", "Nguyen", "Patel", "Jones", "Kim"]
countries = ["US", "IN", "DE", "BR", "GB", "JP", "FR", "CA"]
customers = []
for cid in range(1, 201):
    ctry = None if random.random() < 0.05 else random.choice(countries)
    tier = random.choices(["B", "S", "G"], weights=[60, 30, 10])[0]
    customers.append((cid, f"{random.choice(first)} {random.choice(last)}", ctry,
                      rand_date(date(2023, 1, 1), date(2025, 6, 30)), tier))
cur.executemany("INSERT INTO cust VALUES (?, ?, ?, ?, ?)", customers)

# Orders, items, returns
skus = list(price_of.keys())
orders, items, returns = [], [], []
item_id = ret_id = 1
for oid in range(1, 1501):
    status = random.choices(["S", "C", "P", "R"], weights=[70, 10, 8, 12])[0]
    disc = random.choice([None] * 6 + [5.0, 10.0, 15.0, 20.0])
    odate = rand_date(date(2024, 1, 1), date(2025, 12, 31))
    orders.append((oid, random.randint(1, 200), odate, status, disc))
    for _ in range(random.randint(1, 4)):
        sku = random.choice(skus)
        items.append((item_id, oid, sku, random.randint(1, 5), price_of[sku]))
        item_id += 1
    if status == "R":
        ret_date = date.fromisoformat(odate) + timedelta(days=random.randint(3, 30))
        returns.append((ret_id, oid, ret_date.isoformat(), random.choice(["D", "W", "N"])))
        ret_id += 1

cur.executemany("INSERT INTO ord_hdr VALUES (?, ?, ?, ?, ?)", orders)
cur.executemany("INSERT INTO ord_item VALUES (?, ?, ?, ?, ?)", items)
cur.executemany("INSERT INTO ret VALUES (?, ?, ?, ?)", returns)
conn.commit()

for table in ["cat_ref", "prod_mst", "cust", "ord_hdr", "ord_item", "ret"]:
    n = cur.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
    print(f"{table}: {n} rows")
conn.close()