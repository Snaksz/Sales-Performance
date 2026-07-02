# Building the Dashboard in Power BI / Tableau

An interactive dashboard is already provided as **`dashboard/dashboard.html`**
(open it in any browser — no install, no server). This guide shows how to
reproduce the same dashboard in **Power BI Desktop** or **Tableau Public** from
the same `data/sales_data.csv`, so the `.pbix` / `.twbx` deliverable can live in
this folder.

> `.pbix` and `.twbx` are binary formats that must be authored in the desktop
> apps — they can't be generated from a script. The steps below take ~20 minutes.

---

## Data model

Load `data/sales_data.csv`. One row = one order line. Key columns:

| Column | Type | Use |
|---|---|---|
| `order_date` | Date | axis / time intelligence |
| `region`, `segment`, `channel` | Text | slicers & category axes |
| `product`, `category` | Text | product analysis |
| `customer_id` | Text | customer analysis |
| `quantity` | Whole number | units |
| `revenue`, `cost`, `profit` | Decimal | measures |
| `discount` | Decimal (0–1) | format as % |
| `returned` | 0/1 | return-rate measure |

Add a **Date table** (Power BI: `Modeling ▸ New table`) for clean month sorting:

```DAX
Calendar = CALENDAR(MIN(sales[order_date]), MAX(sales[order_date]))
```
Relate `Calendar[Date]` → `sales[order_date]`.

---

## Measures (Power BI DAX)

```DAX
Total Revenue   = SUM(sales[revenue])
Total Profit    = SUM(sales[profit])
Profit Margin   = DIVIDE([Total Profit], [Total Revenue])
Orders          = DISTINCTCOUNT(sales[order_id])
Avg Order Value = DIVIDE([Total Revenue], [Orders])
Customers       = DISTINCTCOUNT(sales[customer_id])
Return Rate     = DIVIDE(SUM(sales[returned]), COUNTROWS(sales))
```

Tableau equivalents are the same aggregations as calculated fields, e.g.
`Profit Margin = SUM([profit]) / SUM([revenue])`.

---

## Pages / views to build

Mirror the HTML dashboard:

1. **KPI cards** — Total Revenue, Total Profit, Profit Margin, Orders,
   Avg Order Value, Customers. (Power BI: *Card* visuals; Tableau: text tiles.)
2. **Revenue by Region** — horizontal bar, sorted descending, `region` vs
   `Total Revenue`; tooltip adds Profit + Margin.
3. **Top 10 Products by Revenue** — bar of `product` vs `Total Revenue`, Top-N
   filter = 10.
4. **Monthly Revenue Trend** — line chart, `Calendar[Month]` on X, Revenue and
   Profit as two lines (**one axis** — do not use a secondary axis).
5. **Top 10 Customers** — bar of `customer_id` vs `Total Revenue`, Top-N = 10.
6. **Profit Margin by Discount Depth** — create a discount-band column
   (`0%`, `1–10%`, `11–20%`, `21–30%`, `30%+`) and plot Margin; conditionally
   color negatives red.
7. **Products Losing Money** — bar of `product` vs `Total Profit` filtered to
   `Total Profit < 0`.
8. **Revenue by Segment** — bar of `segment` vs `Total Revenue`.

Add **slicers** for `region`, `segment`, `channel`, and a date range across the
whole report.

### Discount band (Power BI calculated column)
```DAX
Discount Band =
SWITCH(TRUE(),
    sales[discount] = 0,        "0%",
    sales[discount] <= 0.10,    "1-10%",
    sales[discount] <= 0.20,    "11-20%",
    sales[discount] <= 0.30,    "21-30%",
                                "30%+")
```

---

## Formatting to match the reference

Use the same colorblind-safe palette as the HTML dashboard and the Python
charts (see the data-viz palette):

- Primary series: **blue `#2A78D6`**
- Secondary series (profit): **aqua `#1BAF7A`**
- "Losing money" / negative: **red `#D03B3B`**
- Positive-margin highlight: **green `#008300`**

Keep bars sorted by value, show data labels, hide chart junk (gridline-light,
no 3D, no dual axis). Title each visual with the business question it answers.

---

## Saving the deliverable

- **Power BI:** `File ▸ Save as` → `dashboard/powerbi_dashboard.pbix`
- **Tableau:** `File ▸ Export Packaged Workbook` → `dashboard/tableau_dashboard.twbx`

Commit that file next to `dashboard.html`. The screenshots in the README can be
taken from either the HTML or the Power BI/Tableau version.
