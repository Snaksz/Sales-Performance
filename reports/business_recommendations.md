# Sales Performance & Customer Insights — Business Recommendations

**Prepared for:** Management / Commercial Leadership
**Period analysed:** Jan 2023 – Dec 2024 (24 months, 5,000 orders)
**Author:** Business Analytics
**Sources:** `data/sales_data.csv` → SQL (`sql/sales_analysis_queries.sql`) → Python (`notebooks/sales_analysis.ipynb`) → Excel (`excel/sales_dashboard.xlsx`) → Dashboard (`dashboard/`)

> All figures below are generated directly from the data by `scripts/analyze.py`
> and stored in `reports/metrics.json`, so this report stays in sync with the source.

---

## 1. Executive summary

| KPI | Value |
|---|---:|
| Total revenue | **$11.72M** |
| Total profit | **$2.13M** |
| Profit margin | **18.2%** |
| Orders | **5,000** |
| Average order value | **$2,343** |
| Active customers | **399** |
| Units sold | **38,084** |

The business is healthy and profitable, but growth has stalled (revenue was
**+1.8% year-over-year**, essentially flat) and profit is concentrated in a few
places. Five findings below explain where the money is made — and where it
leaks — followed by six concrete recommendations.

---

## 2. Key findings

### Finding 1 — Revenue is geographically concentrated
North America alone is **39.4%** of revenue ($4.62M); together with Asia Pacific
(22.0%) and Europe (20.6%) the top three regions are **82%** of the business.
Margins are remarkably even across regions (17.9%–18.9%), so the opportunity is
**volume growth in strong regions**, not margin repair by geography.

| Region | Revenue | Profit | Margin | Share |
|---|---:|---:|---:|---:|
| North America | $4.62M | $0.83M | 17.9% | 39.4% |
| Asia Pacific | $2.57M | $0.46M | 18.1% | 22.0% |
| Europe | $2.41M | $0.44M | 18.3% | 20.6% |
| Latin America | $1.37M | $0.26M | 18.7% | 11.7% |
| Middle East | $0.74M | $0.14M | 18.9% | 6.3% |

### Finding 2 — Electronics drive revenue, Accessories drive margin
Electronics are **73%** of revenue but only a **16.3%** margin. Accessories are a
small slice of revenue yet earn a **38.4%** margin — more than double. The top
product, **Laptop Pro 15**, alone books $2.88M.

| Category | Revenue | Profit | Margin |
|---|---:|---:|---:|
| Electronics | $8.54M | $1.39M | 16.3% |
| Furniture | $1.78M | $0.27M | 15.0% |
| Accessories | $0.89M | $0.34M | **38.4%** |
| Office | $0.50M | $0.13M | 25.7% |

**Implication:** every incremental accessory attached to an electronics sale is
disproportionately profitable.

### Finding 3 — Sales are strongly seasonal
**November and December** are the peak (the holiday quarter), roughly **3× the
January–February trough**. Revenue climbs again in March/April. This pattern is
predictable and repeats across both years — it should drive inventory,
staffing, and marketing calendars.

### Finding 4 — A small set of customers drives most revenue (80/20)
The **top 20% of customers (80 accounts) generate 78.2% of revenue.** By segment,
just **68 Enterprise customers** produce **$8.78M — 75% of the business** — at an
average order value of $4,128 versus $589 for Consumer. Losing a handful of these
accounts would materially dent the P&L.

| Segment | Customers | Revenue | Avg order value |
|---|---:|---:|---:|
| Enterprise | 68 | $8.78M | $4,128 |
| SMB | 134 | $2.30M | $1,287 |
| Consumer | 197 | $0.64M | $589 |

### Finding 5 — Discounting past ~20% destroys profit
Margin falls off a cliff with discount depth. Orders discounted **21–30% run at
−8.2% margin**, and **30%+ discounts run at −32.1%** — the company pays customers
to buy. This is the mechanism behind every loss-making product below.

| Discount band | Margin |
|---|---:|
| 0% | 29.9% |
| 1–10% | 22.5% |
| 11–20% | 13.9% |
| 21–30% | **−8.2%** |
| 30%+ | **−32.1%** |

Three products lose money outright, a combined **~$80K profit drag**:

| Product | Total profit | Avg discount | Return rate |
|---|---:|---:|---:|
| Filing Cabinet | −$62,486 | 22.1% | 7.9% |
| Laptop Sleeve | −$9,618 | 30.5% | 5.9% |
| Phone Case | −$7,798 | 35.2% | 8.1% |

Filing Cabinet is the worst offender: a thin base margin combined with deep
discounts and a high return rate turns every sale into a loss.

---

## 3. Recommendations

Each recommendation ties to a finding, with the expected effect.

1. **Fix the loss-making SKUs (Finding 5).** Reprice Filing Cabinet, Laptop
   Sleeve and Phone Case to restore a positive margin, or discontinue them.
   Recovering these lines alone adds **~$80K** to annual profit with no extra
   revenue required.

2. **Cap discounts at 20% and require sign-off beyond it (Finding 5).** The data
   shows margin turns negative past 20%. A hard cap plus approval workflow
   protects roughly the same revenue at a far better margin.

3. **Grow the high-margin regions (Finding 1).** Concentrate marketing and sales
   headcount in North America and Europe, where absolute profit is largest.
   Treat Asia Pacific as the primary expansion bet given its scale and 18.1%
   margin.

4. **Launch a key-account retention program (Finding 4).** Formal account
   management, SLAs, and loyalty terms for the top-20% / Enterprise customers.
   Because they are 78% of revenue, a **2-point churn reduction here outweighs
   large gains in Consumer.**

5. **Attach Accessories to every Electronics sale (Finding 2).** Cross-sell
   earbuds, hubs, keyboards and cases at checkout. Accessories earn 38% margin,
   so shifting mix by even a few points lifts blended profitability.

6. **Run the seasonal playbook (Finding 3).** Pre-build inventory and staffing
   for Nov–Dec, pull promotions forward into the low Jan–Feb window to smooth
   demand, and set quarterly targets against the seasonal baseline rather than a
   flat line.

---

## 4. Next steps & caveats

- **Data:** this analysis uses a synthetic dataset (`scripts/generate_data.py`)
  built to resemble a mid-size electronics retailer. Swap in real order data with
  the same columns and every artifact regenerates unchanged.
- **Refresh:** re-run `python3 scripts/run_all.py` to rebuild the metrics,
  charts, Excel workbook, and dashboard from the latest CSV.
- **Further analysis worth doing:** cohort retention curves for Enterprise
  accounts, price-elasticity testing on the discount cap, and a returns
  root-cause review for the high-return SKUs.
