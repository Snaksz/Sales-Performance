"""
Generate a realistic synthetic sales dataset for the Sales Performance
Business Analysis project.

The data is deliberately seeded with patterns so the downstream analysis
finds real, defensible insights:

  * Seasonality        -> Nov/Dec (holiday) and a smaller spring bump.
  * Regional skew      -> North America & Europe drive most revenue.
  * Product mix        -> Electronics are high-revenue; Accessories are
                          high-margin; a few SKUs run at a loss (heavy
                          discounting + returns).
  * Customer value     -> a small set of "enterprise" customers account
                          for a large share of revenue (Pareto / 80-20).

Output: data/sales_data.csv  (one row per order line)

Run:  python3 scripts/generate_data.py
"""

import os
import numpy as np
import pandas as pd

RNG = np.random.default_rng(42)          # reproducible
N_ORDERS = 5000
START = pd.Timestamp("2023-01-01")
END = pd.Timestamp("2024-12-31")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "data", "sales_data.csv")

# ----------------------------------------------------------------------
# Reference dimensions
# ----------------------------------------------------------------------
# product -> (category, base_price, base_cost, avg_discount, return_rate)
# cost/price chosen so most products are profitable but a few are not.
PRODUCTS = {
    "Laptop Pro 15":        ("Electronics", 1400, 1050, 0.08, 0.03),
    "Laptop Air 13":        ("Electronics", 1000,  760, 0.10, 0.03),
    "Smartphone X":         ("Electronics",  900,  680, 0.07, 0.04),
    "Smartphone Lite":      ("Electronics",  450,  360, 0.12, 0.05),
    "Tablet 10":            ("Electronics",  600,  470, 0.09, 0.04),
    "4K Monitor 27":        ("Electronics",  350,  250, 0.10, 0.02),
    "Wireless Earbuds":     ("Accessories",  120,   55, 0.06, 0.03),
    "Bluetooth Speaker":    ("Accessories",  150,   80, 0.08, 0.03),
    "Mechanical Keyboard":  ("Accessories",  110,   60, 0.07, 0.02),
    "Wireless Mouse":       ("Accessories",   45,   22, 0.05, 0.02),
    "USB-C Hub":            ("Accessories",   60,   35, 0.06, 0.02),
    "Laptop Sleeve":        ("Accessories",   35,   30, 0.30, 0.06),  # loss-prone
    "Phone Case":           ("Accessories",   25,   20, 0.35, 0.08),  # loss-prone
    "Office Chair":         ("Furniture",    280,  190, 0.12, 0.05),
    "Standing Desk":        ("Furniture",    520,  360, 0.10, 0.04),
    "Desk Lamp":            ("Furniture",     55,   38, 0.15, 0.04),
    "Filing Cabinet":       ("Furniture",    180,  170, 0.22, 0.05),  # loss-prone
    "Printer All-in-One":   ("Office",       220,  160, 0.14, 0.06),
    "Ink Cartridge Pack":   ("Office",        70,   30, 0.05, 0.03),
    "Notebook (pack of 5)": ("Office",        18,   11, 0.10, 0.02),
}

REGIONS = {
    "North America": 0.34,
    "Europe":        0.28,
    "Asia Pacific":  0.20,
    "Latin America": 0.10,
    "Middle East":   0.08,
}

SEGMENTS = ["Enterprise", "SMB", "Consumer"]
SEGMENT_WEIGHTS = [0.15, 0.35, 0.50]
CHANNELS = ["Online", "Retail", "Partner"]
CHANNEL_WEIGHTS = [0.55, 0.30, 0.15]


# ----------------------------------------------------------------------
# Build a customer master so the same customers recur (enables CLV / repeat)
# ----------------------------------------------------------------------
def build_customers(n=400):
    segs = RNG.choice(SEGMENTS, size=n, p=SEGMENT_WEIGHTS)
    regions = RNG.choice(list(REGIONS), size=n, p=list(REGIONS.values()))
    ids = [f"CUST-{i:04d}" for i in range(1, n + 1)]
    # enterprise customers order in larger quantities & more often
    weight = np.where(segs == "Enterprise", 6.0,
             np.where(segs == "SMB", 2.5, 1.0))
    weight = weight / weight.sum()
    return pd.DataFrame({"customer_id": ids, "segment": segs,
                         "region": regions, "order_weight": weight})


def seasonality_factor(ts):
    """Return a multiplier > 0 that boosts holiday & spring months."""
    m = ts.month
    base = 1.0
    if m in (11, 12):        # holiday peak
        base = 1.8
    elif m in (3, 4):        # spring bump
        base = 1.25
    elif m in (1, 2):        # post-holiday slump
        base = 0.8
    return base


def main():
    customers = build_customers()
    prod_names = list(PRODUCTS)

    # sample orders, weighting customers by their propensity
    cust_idx = RNG.choice(customers.index, size=N_ORDERS,
                          p=customers["order_weight"].values)
    span_days = (END - START).days

    rows = []
    for i, ci in enumerate(cust_idx):
        cust = customers.loc[ci]

        # date: uniform then rejection-sampled toward seasonal months
        while True:
            d = START + pd.Timedelta(days=int(RNG.integers(0, span_days + 1)))
            if RNG.random() < seasonality_factor(d) / 1.8:
                break

        product = RNG.choice(prod_names)
        category, price, cost, disc_mu, ret_rate = PRODUCTS[product]

        # quantity depends on segment
        if cust["segment"] == "Enterprise":
            qty = int(RNG.integers(3, 25))
        elif cust["segment"] == "SMB":
            qty = int(RNG.integers(1, 8))
        else:
            qty = int(RNG.integers(1, 4))

        # discount: noisy around the product's typical discount
        discount = float(np.clip(RNG.normal(disc_mu, 0.05), 0, 0.55))
        unit_price = price * (1 - discount)
        revenue = round(unit_price * qty, 2)
        cogs = round(cost * qty, 2)

        # returns eat into profit on some order lines
        returned = RNG.random() < ret_rate
        return_loss = round(revenue * 0.15, 2) if returned else 0.0

        profit = round(revenue - cogs - return_loss, 2)

        channel = RNG.choice(CHANNELS, p=CHANNEL_WEIGHTS)

        rows.append({
            "order_id": f"ORD-{100000 + i}",
            "order_date": d.date().isoformat(),
            "customer_id": cust["customer_id"],
            "segment": cust["segment"],
            "region": cust["region"],
            "channel": channel,
            "product": product,
            "category": category,
            "quantity": qty,
            "unit_price": round(unit_price, 2),
            "discount": round(discount, 3),
            "revenue": revenue,
            "cost": cogs,
            "returned": int(returned),
            "profit": profit,
        })

    df = pd.DataFrame(rows).sort_values("order_date").reset_index(drop=True)

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    df.to_csv(OUT, index=False)

    # quick sanity summary to stdout
    print(f"Wrote {len(df):,} rows -> {OUT}")
    print(f"Date range : {df.order_date.min()} .. {df.order_date.max()}")
    print(f"Revenue    : ${df.revenue.sum():,.0f}")
    print(f"Profit     : ${df.profit.sum():,.0f}"
          f"  ({df.profit.sum() / df.revenue.sum() * 100:.1f}% margin)")
    print(f"Customers  : {df.customer_id.nunique()}  |  "
          f"Products: {df['product'].nunique()}  |  "
          f"Regions: {df.region.nunique()}")
    neg = df.groupby('product')['profit'].sum()
    print("Loss-making products:",
          list(neg[neg < 0].index) or "none")


if __name__ == "__main__":
    main()
