"""
Build excel/sales_dashboard.xlsx from data/sales_data.csv.

Creates a multi-tab workbook that mirrors what a BA would hand to management:

  * Executive Summary - headline KPIs + written takeaways
  * Data              - the underlying order lines (as an Excel Table)
  * By Region         - revenue/profit/margin pivot + bar chart
  * By Product        - revenue/profit/margin pivot + bar chart
  * By Category       - revenue/profit/margin pivot
  * Monthly Trend     - month-by-month revenue/profit + line chart
  * Top Customers     - top 25 by lifetime value
  * Profit Margins    - live =profit/revenue formulas per product

Native Excel charts and formulas are used (not just pasted images) so the
workbook is interactive.

Run:  python3 scripts/build_excel.py
"""

import os
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.utils.dataframe import dataframe_to_rows
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.worksheet.table import Table, TableStyleInfo

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CSV = os.path.join(ROOT, "data", "sales_data.csv")
OUT = os.path.join(ROOT, "excel", "sales_dashboard.xlsx")

# palette (matches the dataviz reference instance)
NAVY = "1F3B57"
BLUE = "2A78D6"
LIGHT = "DDEAF7"
GREY = "F2F2F0"
WHITE = "FFFFFF"

H1 = Font(name="Calibri", size=18, bold=True, color=WHITE)
H2 = Font(name="Calibri", size=13, bold=True, color=NAVY)
HEADER = Font(name="Calibri", size=11, bold=True, color=WHITE)
BOLD = Font(bold=True)
thin = Side(style="thin", color="D0D0D0")
BORDER = Border(left=thin, right=thin, top=thin, bottom=thin)
MONEY = '#,##0'
MONEY2 = '$#,##0'
PCT = '0.0%'
PCT1 = '0.0"%"'


def style_header_row(ws, row, ncols, start_col=1):
    for c in range(start_col, start_col + ncols):
        cell = ws.cell(row=row, column=c)
        cell.font = HEADER
        cell.fill = PatternFill("solid", fgColor=BLUE)
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = BORDER


def write_df(ws, df, start_row=1, start_col=1, money_cols=(), pct_cols=(),
             int_cols=()):
    """Write a dataframe with a styled header; return (last_row, last_col)."""
    for j, col in enumerate(df.columns):
        ws.cell(row=start_row, column=start_col + j, value=str(col))
    style_header_row(ws, start_row, len(df.columns), start_col)
    for i, (_, rec) in enumerate(df.iterrows(), start=1):
        r = start_row + i
        for j, col in enumerate(df.columns):
            cell = ws.cell(row=r, column=start_col + j, value=rec[col])
            cell.border = BORDER
            if col in money_cols:
                cell.number_format = MONEY2
            elif col in pct_cols:
                cell.number_format = PCT1
            elif col in int_cols:
                cell.number_format = MONEY
            if r % 2 == 0:
                cell.fill = PatternFill("solid", fgColor=GREY)
    return start_row + len(df), start_col + len(df.columns) - 1


def autosize(ws, widths):
    for col, w in widths.items():
        ws.column_dimensions[col].width = w


def main():
    df = pd.read_csv(CSV, parse_dates=["order_date"])
    df["month"] = df["order_date"].dt.to_period("M").astype(str)
    total_rev = df["revenue"].sum()
    total_profit = df["profit"].sum()

    wb = Workbook()

    # ==================================================================
    # 1. Executive Summary
    # ==================================================================
    ws = wb.active
    ws.title = "Executive Summary"
    ws.sheet_view.showGridLines = False
    ws.merge_cells("B2:G2")
    ws["B2"] = "Sales Performance - Executive Summary"
    ws["B2"].font = H1
    ws["B2"].fill = PatternFill("solid", fgColor=NAVY)
    ws["B2"].alignment = Alignment(horizontal="left", vertical="center")
    ws.row_dimensions[2].height = 34
    ws.merge_cells("B3:G3")
    ws["B3"] = (f"Period {df['order_date'].min():%b %Y} - "
                f"{df['order_date'].max():%b %Y}  |  generated from sales_data.csv")
    ws["B3"].font = Font(italic=True, color="666666")

    # KPI cards
    kpis = [
        ("Total Revenue", total_rev, MONEY2),
        ("Total Profit", total_profit, MONEY2),
        ("Profit Margin", total_profit / total_rev, PCT),
        ("Orders", df["order_id"].nunique(), MONEY),
        ("Avg Order Value", total_rev / df["order_id"].nunique(), MONEY2),
        ("Customers", df["customer_id"].nunique(), MONEY),
    ]
    col = 2
    for label, val, fmt in kpis:
        ws.merge_cells(start_row=5, start_column=col, end_row=5, end_column=col + 1)
        ws.merge_cells(start_row=6, start_column=col, end_row=7, end_column=col + 1)
        lc = ws.cell(row=5, column=col, value=label)
        lc.font = Font(bold=True, color=WHITE, size=10)
        lc.fill = PatternFill("solid", fgColor=BLUE)
        lc.alignment = Alignment(horizontal="center")
        vc = ws.cell(row=6, column=col, value=val)
        vc.number_format = fmt
        vc.font = Font(bold=True, size=16, color=NAVY)
        vc.fill = PatternFill("solid", fgColor=LIGHT)
        vc.alignment = Alignment(horizontal="center", vertical="center")
        col += 2

    ws["B9"] = "Key Findings"
    ws["B9"].font = H2
    region = df.groupby("region")["revenue"].sum().sort_values(ascending=False)
    top_region = region.index[0]
    top_prod = df.groupby("product")["revenue"].sum().idxmax()
    loss = df.groupby("product")["profit"].sum()
    loss = loss[loss < 0]
    peak_month = df.groupby("month")["revenue"].sum().idxmax()
    cust = df.groupby("customer_id")["revenue"].sum().sort_values(ascending=False)
    top20 = cust.head(max(1, int(0.2 * len(cust)))).sum() / total_rev
    findings = [
        f"1. {top_region} is the largest market ({region.iloc[0]/total_rev:.0%} of "
        f"revenue); North America + Europe together dominate.",
        f"2. '{top_prod}' is the top product by revenue; Electronics drive volume "
        f"while Accessories carry the highest margins.",
        f"3. Sales are strongly seasonal - {peak_month} is the peak month; "
        f"Nov-Dec is the holiday high, Jan-Feb the low.",
        f"4. The top 20% of customers generate {top20:.0%} of all revenue "
        f"(classic 80/20 concentration).",
        f"5. {len(loss)} products lose money ({', '.join(loss.index)}) due to heavy "
        f"discounting and returns - a combined ${-loss.sum():,.0f} profit drag.",
    ]
    for i, f in enumerate(findings):
        c = ws.cell(row=10 + i, column=2, value=f)
        c.alignment = Alignment(wrap_text=True, vertical="top")
        ws.merge_cells(start_row=10 + i, start_column=2, end_row=10 + i, end_column=7)
        ws.row_dimensions[10 + i].height = 30

    ws["B16"] = "Recommendations (see reports/business_recommendations.md)"
    ws["B16"].font = H2
    recs = [
        "Reprice or discontinue the loss-making SKUs; cap discounts above 30%.",
        "Concentrate marketing spend in North America & Europe where margins are best.",
        "Build a retention / account program for the top-20% customers.",
        "Pre-stock inventory and staff up ahead of the Nov-Dec peak.",
        "Push high-margin Accessories via cross-sell at checkout.",
    ]
    for i, r in enumerate(recs):
        ws.cell(row=17 + i, column=2, value=f"- {r}")
        ws.merge_cells(start_row=17 + i, start_column=2, end_row=17 + i, end_column=7)
    autosize(ws, {"A": 2, "B": 16, "C": 14, "D": 14, "E": 14, "F": 14, "G": 14})

    # ==================================================================
    # 2. Data (Excel Table)
    # ==================================================================
    wd = wb.create_sheet("Data")
    cols = ["order_id", "order_date", "customer_id", "segment", "region",
            "channel", "product", "category", "quantity", "unit_price",
            "discount", "revenue", "cost", "returned", "profit"]
    data = df[cols].copy()
    data["order_date"] = data["order_date"].dt.strftime("%Y-%m-%d")
    for r in dataframe_to_rows(data, index=False, header=True):
        wd.append(r)
    ref = f"A1:{get_column_letter(len(cols))}{len(data)+1}"
    tbl = Table(displayName="SalesData", ref=ref)
    tbl.tableStyleInfo = TableStyleInfo(name="TableStyleMedium2",
                                        showRowStripes=True)
    wd.add_table(tbl)
    for c in ("J", "L", "M", "O"):
        for cell in wd[c][1:]:
            cell.number_format = MONEY2
    wd.freeze_panes = "A2"
    autosize(wd, {"A": 12, "B": 12, "C": 12, "D": 12, "E": 14, "F": 10,
                  "G": 20, "H": 12, "I": 9, "J": 11, "K": 9, "L": 11,
                  "M": 11, "N": 9, "O": 11})

    # ==================================================================
    # 3. By Region (pivot + bar chart)
    # ==================================================================
    wr = wb.create_sheet("By Region")
    wr.sheet_view.showGridLines = False
    reg = df.groupby("region").agg(
        Revenue=("revenue", "sum"), Profit=("profit", "sum")).reset_index()
    reg["Margin"] = (reg["Profit"] / reg["Revenue"])
    reg = reg.sort_values("Revenue", ascending=False)
    reg.columns = ["Region", "Revenue", "Profit", "Margin"]
    last_row, _ = write_df(wr, reg, money_cols=("Revenue", "Profit"))
    for cell in wr["D"][1:last_row]:
        cell.number_format = PCT
    chart = BarChart()
    chart.type = "bar"
    chart.title = "Revenue & Profit by Region"
    chart.height, chart.width = 8, 16
    dref = Reference(wr, min_col=2, max_col=3, min_row=1, max_row=last_row)
    cats = Reference(wr, min_col=1, min_row=2, max_row=last_row)
    chart.add_data(dref, titles_from_data=True)
    chart.set_categories(cats)
    wr.add_chart(chart, "F2")
    autosize(wr, {"A": 16, "B": 14, "C": 14, "D": 10})

    # ==================================================================
    # 4. By Product (pivot + bar chart)
    # ==================================================================
    wp = wb.create_sheet("By Product")
    wp.sheet_view.showGridLines = False
    pr = df.groupby("product").agg(
        Units=("quantity", "sum"), Revenue=("revenue", "sum"),
        Profit=("profit", "sum")).reset_index()
    pr["Margin"] = pr["Profit"] / pr["Revenue"]
    pr = pr.sort_values("Revenue", ascending=False)
    pr.columns = ["Product", "Units", "Revenue", "Profit", "Margin"]
    last_row, _ = write_df(wp, pr, money_cols=("Revenue", "Profit"),
                           int_cols=("Units",))
    for cell in wp["E"][1:last_row]:
        cell.number_format = PCT
    chart = BarChart()
    chart.type = "bar"
    chart.title = "Revenue by Product"
    chart.height, chart.width = 12, 16
    dref = Reference(wp, min_col=3, min_row=1, max_row=last_row)
    cats = Reference(wp, min_col=1, min_row=2, max_row=last_row)
    chart.add_data(dref, titles_from_data=True)
    chart.set_categories(cats)
    chart.legend = None
    wp.add_chart(chart, "G2")
    autosize(wp, {"A": 20, "B": 10, "C": 14, "D": 14, "E": 10})

    # ==================================================================
    # 5. By Category
    # ==================================================================
    wc = wb.create_sheet("By Category")
    wc.sheet_view.showGridLines = False
    ca = df.groupby("category").agg(
        Revenue=("revenue", "sum"), Profit=("profit", "sum")).reset_index()
    ca["Margin"] = ca["Profit"] / ca["Revenue"]
    ca = ca.sort_values("Profit", ascending=False)
    ca.columns = ["Category", "Revenue", "Profit", "Margin"]
    lr, _ = write_df(wc, ca, money_cols=("Revenue", "Profit"))
    for cell in wc["D"][1:lr]:
        cell.number_format = PCT
    autosize(wc, {"A": 16, "B": 14, "C": 14, "D": 10})

    # ==================================================================
    # 6. Monthly Trend (line chart)
    # ==================================================================
    wm = wb.create_sheet("Monthly Trend")
    wm.sheet_view.showGridLines = False
    mo = df.groupby("month").agg(
        Revenue=("revenue", "sum"), Profit=("profit", "sum")).reset_index()
    mo.columns = ["Month", "Revenue", "Profit"]
    last_row, _ = write_df(wm, mo, money_cols=("Revenue", "Profit"))
    chart = LineChart()
    chart.title = "Monthly Revenue & Profit"
    chart.height, chart.width = 9, 20
    chart.y_axis.title = "USD"
    dref = Reference(wm, min_col=2, max_col=3, min_row=1, max_row=last_row)
    cats = Reference(wm, min_col=1, min_row=2, max_row=last_row)
    chart.add_data(dref, titles_from_data=True)
    chart.set_categories(cats)
    for s in chart.series:
        s.smooth = False
    wm.add_chart(chart, "E2")
    autosize(wm, {"A": 12, "B": 14, "C": 14})

    # ==================================================================
    # 7. Top Customers
    # ==================================================================
    wt = wb.create_sheet("Top Customers")
    wt.sheet_view.showGridLines = False
    tc = df.groupby(["customer_id", "segment", "region"]).agg(
        Orders=("order_id", "nunique"), Revenue=("revenue", "sum"),
        Profit=("profit", "sum")).reset_index()
    tc = tc.sort_values("Revenue", ascending=False).head(25)
    tc.columns = ["Customer", "Segment", "Region", "Orders", "Revenue", "Profit"]
    write_df(wt, tc, money_cols=("Revenue", "Profit"), int_cols=("Orders",))
    autosize(wt, {"A": 12, "B": 12, "C": 14, "D": 8, "E": 14, "F": 14})

    # ==================================================================
    # 8. Profit Margins (LIVE formulas)
    # ==================================================================
    wf = wb.create_sheet("Profit Margins")
    wf.sheet_view.showGridLines = False
    wf["A1"] = "Product-level profit margin  (Margin = Profit / Revenue, live formula)"
    wf["A1"].font = H2
    headers = ["Product", "Revenue", "Cost", "Profit", "Margin %"]
    for j, h in enumerate(headers, 1):
        wf.cell(row=3, column=j, value=h)
    style_header_row(wf, 3, len(headers))
    pm = df.groupby("product").agg(
        Revenue=("revenue", "sum"), Cost=("cost", "sum"),
        Profit=("profit", "sum")).reset_index().sort_values("Profit")
    for i, (_, rec) in enumerate(pm.iterrows(), start=4):
        wf.cell(row=i, column=1, value=rec["product"]).border = BORDER
        wf.cell(row=i, column=2, value=round(rec["Revenue"], 2)).number_format = MONEY2
        wf.cell(row=i, column=3, value=round(rec["Cost"], 2)).number_format = MONEY2
        wf.cell(row=i, column=4, value=round(rec["Profit"], 2)).number_format = MONEY2
        mcell = wf.cell(row=i, column=5, value=f"=D{i}/B{i}")
        mcell.number_format = PCT
        for c in range(1, 6):
            wf.cell(row=i, column=c).border = BORDER
        if rec["Profit"] < 0:
            for c in range(1, 6):
                wf.cell(row=i, column=c).fill = PatternFill("solid", fgColor="F8D0D0")
    tot = 3 + len(pm) + 1
    wf.cell(row=tot, column=1, value="TOTAL").font = BOLD
    wf.cell(row=tot, column=2, value=f"=SUM(B4:B{tot-1})").number_format = MONEY2
    wf.cell(row=tot, column=3, value=f"=SUM(C4:C{tot-1})").number_format = MONEY2
    wf.cell(row=tot, column=4, value=f"=SUM(D4:D{tot-1})").number_format = MONEY2
    wf.cell(row=tot, column=5, value=f"=D{tot}/B{tot}").number_format = PCT
    for c in range(1, 6):
        wf.cell(row=tot, column=c).font = BOLD
    autosize(wf, {"A": 20, "B": 14, "C": 14, "D": 14, "E": 10})

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    wb.save(OUT)
    print(f"Wrote workbook -> {OUT}")
    print("Sheets:", ", ".join(wb.sheetnames))


if __name__ == "__main__":
    main()
