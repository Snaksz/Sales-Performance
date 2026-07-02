"""
Core analysis for the Sales Performance Business Analysis project.

Loads data/sales_data.csv, computes every metric the project reports on, writes
the numbers to reports/metrics.json (so the Markdown report and README stay in
sync with the data), and renders a set of clean chart PNGs into assets/ for use
in the report and the dashboard.

Charts follow a validated, colorblind-safe palette (see dataviz palette):
single-hue bars sorted by magnitude with direct value labels, a recessive grid,
and status red reserved for "losing money".

Run:  python3 scripts/analyze.py
"""

import os
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

# ----------------------------------------------------------------------
# Paths
# ----------------------------------------------------------------------
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CSV = os.path.join(ROOT, "data", "sales_data.csv")
ASSETS = os.path.join(ROOT, "assets")
REPORTS = os.path.join(ROOT, "reports")
os.makedirs(ASSETS, exist_ok=True)
os.makedirs(REPORTS, exist_ok=True)

# ----------------------------------------------------------------------
# Validated palette (dataviz reference instance, light mode)
# ----------------------------------------------------------------------
BLUE = "#2a78d6"
AQUA = "#1baf7a"
GREEN = "#008300"
RED = "#d03b3b"      # status: critical -> "losing money"
INK = "#0b0b0b"
INK2 = "#52514e"
MUTED = "#898781"
GRID = "#e1e0d9"
SURFACE = "#fcfcfb"

plt.rcParams.update({
    "figure.facecolor": SURFACE,
    "axes.facecolor": SURFACE,
    "savefig.facecolor": SURFACE,
    "font.family": "sans-serif",
    "font.size": 11,
    "text.color": INK,
    "axes.edgecolor": MUTED,
    "axes.labelcolor": INK2,
    "xtick.color": MUTED,
    "ytick.color": INK2,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.color": GRID,
    "grid.linewidth": 0.8,
})


def money(x):
    if abs(x) >= 1_000_000:
        return f"${x/1_000_000:.1f}M"
    if abs(x) >= 1_000:
        return f"${x/1_000:.0f}K"
    return f"${x:,.0f}"


def hbar(series, title, fname, color=BLUE, fmt=money):
    """Horizontal bar, sorted ascending so the largest is on top, with
    direct value labels at the end of each bar."""
    series = series.sort_values()
    fig, ax = plt.subplots(figsize=(8, max(3, 0.45 * len(series) + 1.2)))
    bars = ax.barh(series.index.astype(str), series.values,
                   color=color, height=0.62, zorder=3)
    ax.set_title(title, color=INK, fontsize=13, fontweight="bold",
                 loc="left", pad=12)
    ax.grid(axis="y", visible=False)
    ax.set_xticks([])
    ax.spines["bottom"].set_visible(False)
    span = series.max() - min(0, series.min())
    for b, v in zip(bars, series.values):
        ax.text(v + (0.01 * span if v >= 0 else -0.01 * span), b.get_y() + b.get_height()/2,
                fmt(v), va="center", ha="left" if v >= 0 else "right",
                color=INK2, fontsize=10)
    ax.margins(x=0.18)
    fig.tight_layout()
    fig.savefig(os.path.join(ASSETS, fname), dpi=130)
    plt.close(fig)


def main():
    df = pd.read_csv(CSV, parse_dates=["order_date"])
    df["month"] = df["order_date"].dt.to_period("M").astype(str)
    df["year"] = df["order_date"].dt.year
    df["profit_margin"] = df["profit"] / df["revenue"]

    total_rev = df["revenue"].sum()
    total_profit = df["profit"].sum()
    metrics = {}

    # ---- headline KPIs ------------------------------------------------
    metrics["kpi"] = {
        "total_revenue": round(total_rev, 2),
        "total_profit": round(total_profit, 2),
        "profit_margin_pct": round(100 * total_profit / total_rev, 1),
        "orders": int(df["order_id"].nunique()),
        "avg_order_value": round(total_rev / df["order_id"].nunique(), 2),
        "customers": int(df["customer_id"].nunique()),
        "units_sold": int(df["quantity"].sum()),
    }

    # ---- region -------------------------------------------------------
    region = df.groupby("region").agg(
        total_revenue=("revenue", "sum"),
        total_profit=("profit", "sum")).sort_values("total_revenue", ascending=False)
    region["margin_pct"] = (100 * region["total_profit"] / region["total_revenue"]).round(1)
    region["revenue_share_pct"] = (100 * region["total_revenue"] / total_rev).round(1)
    metrics["region"] = region.round(2).reset_index().to_dict("records")
    hbar(region["total_revenue"], "Revenue by Region", "chart_region.png")

    # ---- top products -------------------------------------------------
    prod = df.groupby(["product", "category"]).agg(
        units_sold=("quantity", "sum"),
        total_revenue=("revenue", "sum"),
        total_profit=("profit", "sum")).reset_index()
    prod["margin_pct"] = (100 * prod["total_profit"] / prod["total_revenue"]).round(1)
    top10 = prod.sort_values("total_revenue", ascending=False).head(10)
    metrics["top_products"] = top10.round(2).to_dict("records")
    hbar(top10.set_index("product")["total_revenue"],
         "Top 10 Products by Revenue", "chart_top_products.png")

    # ---- category -----------------------------------------------------
    cat = df.groupby("category").agg(
        total_revenue=("revenue", "sum"),
        total_profit=("profit", "sum")).sort_values("total_profit", ascending=False)
    cat["margin_pct"] = (100 * cat["total_profit"] / cat["total_revenue"]).round(1)
    metrics["category"] = cat.round(2).reset_index().to_dict("records")
    hbar(cat["total_profit"], "Profit by Category", "chart_category.png", color=AQUA)

    # ---- loss-making products ----------------------------------------
    loss = prod[prod["total_profit"] < 0].sort_values("total_profit")
    loss = loss.assign(
        avg_discount_pct=[round(100 * df.loc[df["product"] == p, "discount"].mean(), 1)
                          for p in loss["product"]],
        return_rate_pct=[round(100 * df.loc[df["product"] == p, "returned"].mean(), 1)
                         for p in loss["product"]])
    metrics["loss_products"] = loss.round(2).to_dict("records")
    if len(loss):
        hbar(loss.set_index("product")["total_profit"],
             "Products Losing Money (total profit)", "chart_loss_products.png",
             color=RED)

    # ---- monthly trend ------------------------------------------------
    monthly = df.groupby("month").agg(
        total_revenue=("revenue", "sum"),
        total_profit=("profit", "sum"),
        orders=("order_id", "nunique")).reset_index()
    metrics["monthly"] = monthly.round(2).to_dict("records")

    fig, ax = plt.subplots(figsize=(11, 4.2))
    ax.plot(monthly["month"], monthly["total_revenue"], color=BLUE,
            linewidth=2, marker="o", markersize=5, zorder=3, label="Revenue")
    # highlight the single peak month
    peak = monthly.loc[monthly["total_revenue"].idxmax()]
    ax.scatter([peak["month"]], [peak["total_revenue"]], s=90,
               facecolor=BLUE, edgecolor=SURFACE, linewidth=2, zorder=4)
    ax.annotate(f"peak {peak['month']}\n{money(peak['total_revenue'])}",
                (peak["month"], peak["total_revenue"]),
                textcoords="offset points", xytext=(-10, 14),
                color=INK, fontsize=9, ha="center")
    ax.set_title("Monthly Revenue Trend", color=INK, fontsize=13,
                 fontweight="bold", loc="left", pad=12)
    ax.grid(axis="x", visible=False)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: money(v)))
    ax.set_ylim(bottom=0)
    plt.xticks(rotation=45, ha="right", fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(ASSETS, "chart_monthly.png"), dpi=130)
    plt.close(fig)

    # seasonality: avg revenue by calendar month
    seas = (df.assign(mnum=df["order_date"].dt.month)
              .groupby("mnum")["revenue"].sum() / df["year"].nunique())
    month_names = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]
    seas.index = [month_names[m-1] for m in seas.index]
    metrics["seasonality"] = [{"month": m, "avg_revenue": round(v, 2)}
                              for m, v in seas.items()]

    # ---- customers ----------------------------------------------------
    cust = df.groupby(["customer_id", "segment", "region"]).agg(
        orders=("order_id", "nunique"),
        lifetime_revenue=("revenue", "sum"),
        lifetime_profit=("profit", "sum")).reset_index()
    cust["avg_order_value"] = (cust["lifetime_revenue"] / cust["orders"]).round(2)
    top_cust = cust.sort_values("lifetime_revenue", ascending=False).head(10)
    metrics["top_customers"] = top_cust.round(2).to_dict("records")
    hbar(top_cust.set_index("customer_id")["lifetime_revenue"],
         "Top 10 Customers by Lifetime Revenue", "chart_top_customers.png")

    # Pareto: top 20% of customers' share of revenue
    cust_sorted = cust.sort_values("lifetime_revenue", ascending=False)
    n_top20 = max(1, int(round(0.2 * len(cust_sorted))))
    top20_share = 100 * cust_sorted.head(n_top20)["lifetime_revenue"].sum() / total_rev
    metrics["pareto"] = {
        "top20pct_customers": n_top20,
        "top20pct_revenue_share_pct": round(top20_share, 1),
    }

    # ---- segment ------------------------------------------------------
    seg = df.groupby("segment").agg(
        customers=("customer_id", "nunique"),
        orders=("order_id", "nunique"),
        total_revenue=("revenue", "sum"),
        total_profit=("profit", "sum")).sort_values("total_revenue", ascending=False)
    seg["avg_order_value"] = (seg["total_revenue"] / seg["orders"]).round(2)
    metrics["segment"] = seg.round(2).reset_index().to_dict("records")

    # ---- channel ------------------------------------------------------
    chan = df.groupby("channel").agg(
        orders=("order_id", "nunique"),
        total_revenue=("revenue", "sum"),
        total_profit=("profit", "sum")).sort_values("total_revenue", ascending=False)
    chan["margin_pct"] = (100 * chan["total_profit"] / chan["total_revenue"]).round(1)
    metrics["channel"] = chan.round(2).reset_index().to_dict("records")

    # ---- discount impact ---------------------------------------------
    bins = [-0.001, 0.0001, 0.10, 0.20, 0.30, 1.0]
    labels = ["0%", "1-10%", "11-20%", "21-30%", "30%+"]
    df["disc_band"] = pd.cut(df["discount"], bins=bins, labels=labels)
    disc = df.groupby("disc_band", observed=True).agg(
        order_lines=("order_id", "count"),
        revenue=("revenue", "sum"),
        profit=("profit", "sum"))
    disc["margin_pct"] = (100 * disc["profit"] / disc["revenue"]).round(1)
    metrics["discount_bands"] = disc.round(2).reset_index().rename(
        columns={"disc_band": "discount_band"}).astype({"discount_band": str}).to_dict("records")

    fig, ax = plt.subplots(figsize=(8, 4))
    colors = [GREEN if m > 15 else RED if m < 0 else BLUE for m in disc["margin_pct"]]
    bars = ax.bar(disc.index.astype(str), disc["margin_pct"], color=colors,
                  width=0.6, zorder=3)
    ax.axhline(0, color=MUTED, linewidth=1)
    for b, m in zip(bars, disc["margin_pct"]):
        ax.text(b.get_x() + b.get_width()/2, m + (0.6 if m >= 0 else -1.6),
                f"{m:.0f}%", ha="center", color=INK2, fontsize=10)
    ax.set_title("Profit Margin by Discount Depth", color=INK, fontsize=13,
                 fontweight="bold", loc="left", pad=12)
    ax.set_ylabel("margin %")
    ax.grid(axis="x", visible=False)
    fig.tight_layout()
    fig.savefig(os.path.join(ASSETS, "chart_discount.png"), dpi=130)
    plt.close(fig)

    # ---- YoY ----------------------------------------------------------
    yoy = df.groupby("year").agg(total_revenue=("revenue", "sum"),
                                 total_profit=("profit", "sum")).reset_index()
    metrics["yoy"] = yoy.round(2).to_dict("records")
    if len(yoy) == 2:
        g = 100 * (yoy["total_revenue"].iloc[1] / yoy["total_revenue"].iloc[0] - 1)
        metrics["yoy_growth_pct"] = round(g, 1)

    # ---- write metrics.json ------------------------------------------
    with open(os.path.join(REPORTS, "metrics.json"), "w") as f:
        json.dump(metrics, f, indent=2, default=str)

    print("Charts written to assets/ :")
    for f in sorted(os.listdir(ASSETS)):
        if f.endswith(".png"):
            print("  -", f)
    print("Metrics written to reports/metrics.json")
    print(f"\nHeadline: revenue {money(total_rev)}, profit {money(total_profit)} "
          f"({metrics['kpi']['profit_margin_pct']}% margin), "
          f"{metrics['kpi']['orders']} orders")


if __name__ == "__main__":
    main()
