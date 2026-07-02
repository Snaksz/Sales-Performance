"""
Load data/sales_data.csv into a SQLite database (sales.db) so the queries in
sql/sales_analysis_queries.sql can be executed directly.

Run:  python3 scripts/load_sqlite.py
Then: sqlite3 sales.db < sql/sales_analysis_queries.sql
      (or open sales.db in DB Browser for SQLite)
"""

import os
import sqlite3
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CSV = os.path.join(ROOT, "data", "sales_data.csv")
DB = os.path.join(ROOT, "sales.db")


def main():
    df = pd.read_csv(CSV, parse_dates=["order_date"])
    # store dates as ISO strings so strftime() works in SQLite
    df["order_date"] = df["order_date"].dt.strftime("%Y-%m-%d")

    con = sqlite3.connect(DB)
    df.to_sql("sales", con, if_exists="replace", index=False)
    con.execute("CREATE INDEX IF NOT EXISTS idx_region  ON sales(region)")
    con.execute("CREATE INDEX IF NOT EXISTS idx_product ON sales(product)")
    con.execute("CREATE INDEX IF NOT EXISTS idx_cust    ON sales(customer_id)")
    con.commit()

    n = con.execute("SELECT COUNT(*) FROM sales").fetchone()[0]
    con.close()
    print(f"Loaded {n:,} rows into {DB} (table: sales)")


if __name__ == "__main__":
    main()
