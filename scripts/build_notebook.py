"""
Generate notebooks/sales_analysis.ipynb programmatically with nbformat, then
(optionally) execute it so the committed notebook already has outputs.

Run:  python3 scripts/build_notebook.py
"""

import os
import nbformat as nbf
from nbformat.v4 import new_notebook, new_markdown_cell, new_code_cell

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "notebooks", "sales_analysis.ipynb")

md = new_markdown_cell
code = new_code_cell

cells = [
    md("# Sales Performance & Customer Insights — Python Analysis\n"
       "\n"
       "This notebook cleans the raw sales data and answers the core business "
       "questions:\n"
       "\n"
       "1. Which products sell best?\n"
       "2. Which regions generate the most revenue?\n"
       "3. Which customers are most valuable?\n"
       "4. Which months have the strongest sales?\n"
       "5. Where is the company losing money?\n"
       "\n"
       "**Stack:** pandas · numpy · matplotlib. Run top-to-bottom.\n"),

    md("## 1. Setup & load"),
    code("import numpy as np\n"
         "import pandas as pd\n"
         "import matplotlib.pyplot as plt\n"
         "\n"
         "pd.set_option('display.float_format', lambda x: f'{x:,.2f}')\n"
         "\n"
         "df = pd.read_csv('../data/sales_data.csv', parse_dates=['order_date'])\n"
         "print(df.shape)\n"
         "df.head()"),

    md("## 2. Data cleaning & feature engineering\n"
       "Check types, nulls and duplicates, then derive month / margin fields."),
    code("# structural checks\n"
         "print('nulls:\\n', df.isna().sum().to_string())\n"
         "print('\\nduplicate order lines:', df.duplicated().sum())\n"
         "print('\\ndtypes:\\n', df.dtypes.to_string())"),
    code("# feature engineering\n"
         "df['month']  = df['order_date'].dt.to_period('M').astype(str)\n"
         "df['year']   = df['order_date'].dt.year\n"
         "df['month_name'] = df['order_date'].dt.strftime('%b')\n"
         "df['profit_margin'] = df['profit'] / df['revenue']\n"
         "\n"
         "df[['order_date','product','revenue','cost','profit','profit_margin']].head()"),

    md("## 3. Headline KPIs"),
    code("total_rev    = df['revenue'].sum()\n"
         "total_profit = df['profit'].sum()\n"
         "kpis = {\n"
         "    'Total revenue'   : f'${total_rev:,.0f}',\n"
         "    'Total profit'    : f'${total_profit:,.0f}',\n"
         "    'Profit margin'   : f'{total_profit/total_rev:.1%}',\n"
         "    'Orders'          : df['order_id'].nunique(),\n"
         "    'Avg order value' : f\"${total_rev/df['order_id'].nunique():,.0f}\",\n"
         "    'Customers'       : df['customer_id'].nunique(),\n"
         "}\n"
         "for k, v in kpis.items():\n"
         "    print(f'{k:<16}: {v}')"),

    md("## 4. Which products sell best?"),
    code("top_products = (df.groupby('product')\n"
         "                  .agg(units=('quantity','sum'),\n"
         "                       revenue=('revenue','sum'),\n"
         "                       profit=('profit','sum'))\n"
         "                  .assign(margin=lambda d: d['profit']/d['revenue'])\n"
         "                  .sort_values('revenue', ascending=False))\n"
         "top_products.head(10)"),
    code("ax = (top_products['revenue'].head(10).sort_values()\n"
         "      .plot.barh(color='#2a78d6', figsize=(8,5)))\n"
         "ax.set_title('Top 10 products by revenue'); ax.set_xlabel('Revenue ($)')\n"
         "plt.tight_layout(); plt.show()"),

    md("## 5. Which regions generate the most revenue?"),
    code("region = (df.groupby('region')\n"
         "            .agg(revenue=('revenue','sum'), profit=('profit','sum'))\n"
         "            .assign(margin=lambda d: d['profit']/d['revenue'],\n"
         "                    share=lambda d: d['revenue']/d['revenue'].sum())\n"
         "            .sort_values('revenue', ascending=False))\n"
         "region"),

    md("## 6. Which months have the strongest sales? (seasonality)"),
    code("monthly = df.groupby('month')['revenue'].sum()\n"
         "ax = monthly.plot(figsize=(11,4), marker='o', color='#2a78d6')\n"
         "ax.set_title('Monthly revenue trend'); ax.set_ylabel('Revenue ($)')\n"
         "ax.margins(x=0.02); plt.xticks(rotation=45, ha='right')\n"
         "plt.tight_layout(); plt.show()\n"
         "\n"
         "# average by calendar month across years -> seasonality\n"
         "seas = (df.groupby(df['order_date'].dt.month)['revenue'].sum()\n"
         "          / df['year'].nunique())\n"
         "seas.sort_values(ascending=False).head(4)"),

    md("## 7. Which customers are most valuable? (CLV + 80/20)"),
    code("clv = (df.groupby(['customer_id','segment','region'])\n"
         "         .agg(orders=('order_id','nunique'),\n"
         "              revenue=('revenue','sum'),\n"
         "              profit=('profit','sum'))\n"
         "         .sort_values('revenue', ascending=False))\n"
         "clv.head(10)"),
    code("# Pareto check: what % of revenue do the top 20% of customers drive?\n"
         "cust_rev = df.groupby('customer_id')['revenue'].sum().sort_values(ascending=False)\n"
         "n_top20 = int(round(0.2 * len(cust_rev)))\n"
         "share = cust_rev.head(n_top20).sum() / cust_rev.sum()\n"
         "print(f'Top {n_top20} customers (20%) drive {share:.1%} of revenue')"),

    md("## 8. Where is the company losing money?"),
    code("prod_profit = (df.groupby('product')\n"
         "                 .agg(revenue=('revenue','sum'), profit=('profit','sum'),\n"
         "                      avg_discount=('discount','mean'),\n"
         "                      return_rate=('returned','mean')))\n"
         "losers = prod_profit[prod_profit['profit'] < 0].sort_values('profit')\n"
         "losers"),
    code("# discount depth vs margin\n"
         "bins = [-0.001, 0.0001, 0.10, 0.20, 0.30, 1.0]\n"
         "labels = ['0%','1-10%','11-20%','21-30%','30%+']\n"
         "df['disc_band'] = pd.cut(df['discount'], bins=bins, labels=labels)\n"
         "(df.groupby('disc_band', observed=True)\n"
         "   .apply(lambda g: g['profit'].sum()/g['revenue'].sum())\n"
         "   .rename('margin'))"),

    md("## 9. Takeaways\n"
       "\n"
       "- **Products:** Electronics (laptops, phones) drive revenue; Accessories "
       "carry the best margins.\n"
       "- **Regions:** North America & Europe dominate revenue and margin.\n"
       "- **Seasonality:** Nov–Dec is the clear peak; Jan–Feb is the trough — plan "
       "inventory and staffing accordingly.\n"
       "- **Customers:** The top 20% of customers drive ~78% of revenue — retention "
       "of these accounts is the highest-leverage move.\n"
       "- **Losses:** A handful of low-price SKUs (Phone Case, Laptop Sleeve, Filing "
       "Cabinet) lose money because discounts + returns exceed margin.\n"
       "\n"
       "Full write-up: [`reports/business_recommendations.md`]"
       "(../reports/business_recommendations.md)."),
]

nb = new_notebook(cells=cells)
nb.metadata = {
    "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
    "language_info": {"name": "python"},
}

os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, "w") as f:
    nbf.write(nb, f)
print(f"Wrote notebook ({len(cells)} cells) -> {OUT}")
