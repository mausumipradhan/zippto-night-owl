"""Run Q1-Q12 in DuckDB, cross-check against the pandas pipeline, write the answer table."""
import os, duckdb, numpy as np, pandas as pd
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; os.chdir(ROOT)
con = duckdb.connect(); con.execute(Path("sql/00_clean.sql").read_text())
res, out = {}, ["# Answer table: Q1 to Q12", "Run `python src/answers.py`. Tables come from `sql/00_clean.sql`. Night = 00:00-04:00 IST; since launch = 28 Sep 2026 onwards.",
    "Q6 and Q7 follow the cost sheet literally: refunds are not deducted from revenue (see the report for the refund-adjusted view)."]
for i in range(1, 13):
    sql = Path(f"sql/q{i:02d}.sql").read_text(); df = con.execute(sql).df(); res[i] = df
    title, body = sql.split("\n", 1)
    out += [f"## {title[3:]}", df.to_markdown(index=False, floatfmt=",.4f" if i == 12 else ",.2f"), f"```sql\n{body.strip()}\n```"]
Path("docs/answer_table.md").write_text("\n\n".join(out) + "\n")
# ---- independent cross-check and integrity assertions ----
d = pd.read_parquet("data/processed/orders_clean.parquet"); p = d[d.since_launch]
assert res[1].iloc[0, 0] == len(d) == d.order_id.nunique()
assert np.isclose(res[2].net_gmv.sum(), p.gmv.sum() - p.refund.sum(), atol=1) and res[2].city.notna().all()
assert np.isclose(res[3].iloc[0, 0], 100 * p.night.mean(), atol=.01)
assert np.isclose(res[4].set_index("bucket").aov["night"], p[p.night].gmv.mean(), atol=.01)
assert np.isclose(res[9].set_index("bucket").refund_rate_pct["night"], 100 * p[p.night].refund.sum() / p[p.night].gmv.sum(), atol=.001)
assert res[10].iloc[0, 0] == pd.read_json("data/processed/audit.json", typ="series")["dups"]
n, fixed = con.execute("SELECT COUNT(*), SUM(store_cost) FROM store_nights").fetchone()
assert n == 16 * 56 and fixed == n * 2300
assert con.execute("SELECT COUNT(*) FROM econ").fetchone()[0] == len(d)   # rider join adds/drops nothing
empty = con.execute("""SELECT COUNT(*) FROM store_nights s LEFT JOIN (SELECT DISTINCT store_id, ts_ist::DATE nd FROM orders WHERE night) o
  ON o.store_id=s.store_id AND o.nd=s.night_date WHERE o.store_id IS NULL""").fetchone()[0]
for i in range(1, 13): print(f"Q{i}\n{res[i].to_string(index=False)}")
print("store-nights", n, "empty", empty, "all assertions passed")
