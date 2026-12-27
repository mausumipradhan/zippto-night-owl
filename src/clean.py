"""Audit the raw files, clean them, and write docs/data_quality_audit.md."""
from pathlib import Path
import pandas as pd, numpy as np

ROOT = Path(__file__).resolve().parents[1]
RAW, OUT = ROOT / "data/raw", ROOT / "data/processed"
LAUNCH = pd.Timestamp("2026-09-28")
CITY = {"bengaluru": "Bengaluru", "bangalore": "Bengaluru", "blr": "Bengaluru", "mumbai": "Mumbai",
        "bombay": "Mumbai", "gurugram": "Gurugram", "gurgaon": "Gurugram", "hyderabad": "Hyderabad", "hyd": "Hyderabad"}

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    o = pd.read_csv(RAW / "orders.csv")
    stores = pd.read_csv(RAW / "stores.csv"); cust = pd.read_csv(RAW / "customers.csv")
    # ---- AUDIT (nothing is changed yet) ----
    schema = pd.DataFrame({"dtype": o.dtypes.astype(str), "nulls": o.isna().sum(), "distinct": o.nunique()})
    fmts = o.created_at.str.replace(r"\d", "9", regex=True).value_counts()
    utc = o.created_at.str.endswith("Z")
    assert (utc == o.source_system.eq("legacy_pos")).all()
    spellings = o.city.value_counts()
    raw = dict(rows=len(o), ids=o.order_id.nunique(), utc=int(utc.sum()), exact=int(o.duplicated().sum()),
               neg=int((o.gmv < 0).sum()), test=int(o.is_test.sum()), delivered=int((o.status == "DELIVERED").sum()),
               cities=o.city.nunique(), gmv=o.loc[o.status == "DELIVERED", "gmv"].sum())
    # ---- FIX 1: timezone (before any night/day bucketing) ----
    ts = pd.to_datetime(o.created_at.str.replace("T", " ").str.rstrip("Z"), format="%Y-%m-%d %H:%M:%S")
    o["ts_ist"] = ts + pd.to_timedelta(np.where(utc, 330, 0), unit="min")
    moved = int((utc & ((ts.dt.hour < 4) != (o.ts_ist.dt.hour < 4))).sum())
    # ---- FIX 2: city spellings ----
    canon = o.city.str.strip().str.lower().map(CITY); assert canon.notna().all()
    changed_city = int((canon != o.city).sum()); o["city"] = canon
    assert (o.city == o.store_id.map(stores.set_index("store_id").city)).all()
    # ---- FIX 3: duplicates (same record once time and city are normalised) ----
    key = ["order_id", "customer_id", "store_id", "rider_id", "city", "ts_ist", "status", "gmv", "discount",
           "delivery_fee", "promised_minutes", "delivered_minutes", "is_test"]
    before = len(o); o = o.drop_duplicates(key, keep="first"); dups = before - len(o)
    assert o.order_id.is_unique, "conflicting rows share an order_id"
    # ---- FIX 4: test orders ----
    assert (o.is_test == o.order_id.str.startswith("T")).all()
    tests = int(o.is_test.sum()); o = o[~o.is_test].copy()
    # ---- FIX 5: refunds -> column on the original order ----
    ref = o[o.status == "REFUNDED"].copy(); ref["base"] = ref.order_id.str.removesuffix("-R")
    base = o[o.status != "REFUNDED"].set_index("order_id")
    assert ref.base.is_unique and ref.base.isin(base.index).all()
    assert (base.loc[ref.base, "status"] == "DELIVERED").all()
    orig_ts = base.loc[ref.base, "ts_ist"].values
    lag_h = (ref.ts_ist.values - orig_ts) / np.timedelta64(1, "h")
    ref_shift = int(((ref.ts_ist.dt.hour.values < 4) != (pd.DatetimeIndex(orig_ts).hour < 4)).sum())
    assert (ref.gmv.abs().values <= base.loc[ref.base, "gmv"].values + 0.01).all()
    n_ref = len(ref)
    d = o[o.status == "DELIVERED"].copy()
    d["refund"] = d.order_id.map(ref.set_index("base").gmv.abs()).fillna(0)
    assert np.isclose(d.refund.sum(), ref.gmv.abs().sum())
    cancelled = int((o.status == "CANCELLED").sum())
    # ---- derived fields ----
    d["hour"] = d.ts_ist.dt.hour; d["night"] = d.hour < 4; d["since_launch"] = d.ts_ist >= LAUNCH
    d["date"] = d.ts_ist.dt.normalize()
    d["week"] = (d.ts_ist - pd.Timestamp("2026-08-03")).dt.days // 7 + 1
    d["on_time"] = d.delivered_minutes <= d.promised_minutes
    exp = pd.read_csv(RAW / "experiment_assignment.csv")
    assert exp.customer_id.is_unique and d.customer_id.isin(exp.customer_id).all()
    d["group"] = d.customer_id.map(exp.set_index("customer_id").experiment_group)
    night_stores = set(stores[stores.night_enabled].store_id)
    post_night = d[d.night & d.since_launch]
    assert post_night.store_id.isin(night_stores).all()
    assert not (d.night & ~d.since_launch).any()
    assert d[["city", "group", "delivered_minutes"]].notna().all().all()
    assert d.week.between(1, 16).all() and np.allclose(lag_h, lag_h.max())
    d.drop(columns=["created_at", "source_system", "is_test", "status"]).to_parquet(OUT / "orders_clean.parquet", index=False)
    assert len(o) == len(d) + n_ref + cancelled

    md = lambda df: df.to_markdown()
    recon = pd.DataFrame([
        ("Raw rows", raw["rows"], 0, raw["rows"]),
        ("Remove duplicate rows", raw["rows"], -dups, raw["rows"] - dups),
        ("Remove test orders (after dedup)", raw["rows"] - dups, -tests, len(o)),
        ("Move refund rows into a column", len(o), -n_ref, len(o) - n_ref),
        ("Set aside cancelled orders", len(o) - n_ref, -cancelled, len(d)),
    ], columns=["step", "rows before", "change", "rows after"])
    ba = pd.DataFrame([("rows", raw["rows"], len(d)), ("delivered rows", raw["delivered"], len(d)),
        ("city spellings", raw["cities"], 4), ("distinct order_id", raw["ids"], len(d)),
        ("delivered GMV (₹)", f'{raw["gmv"]:,.0f}', f"{d.gmv.sum():,.0f}")], columns=["measure", "before", "after"])
    issues = pd.DataFrame([
        ("UTC timestamps (legacy_pos) mixed with IST", raw["utc"], f"+05:30 before bucketing; {moved:,} rows changed night/day"),
        ("Non-canonical city spellings", changed_city, "trim, lower-case, map to 4 cities; checked against store city"),
        ("Duplicate rows", dups, f"{raw['exact']:,} exact + {dups-raw['exact']:,} that differ only by clock/city spelling/source"),
        ("Test orders (₹1, C_TEST_QA)", raw["test"], f"excluded ({tests} left after dedup)"),
        ("Refunds as negative rows (-R ids)", n_ref, f"joined to original order; exactly {lag_h.max():.0f} h later, {ref_shift:,} would change night/day if left on own timestamp"),
        ("Cancelled orders", cancelled, "excluded from delivered metrics"),
    ], columns=["issue", "rows affected", "fix"])
    (ROOT / "docs/data_quality_audit.md").write_text("\n\n".join([
        "# Data quality audit", "## 1. Raw schema (before any change)", md(schema),
        "Timestamp formats (9 = any digit):", md(fmts.to_frame()), "City spellings:", md(spellings.to_frame()),
        f"Raw duplicate order_id rows: {raw['rows']-raw['ids']:,}. Negative-GMV rows: {raw['neg']:,}. Test rows: {raw['test']:,}.",
        "## 2. Issues and fixes", issues.to_markdown(index=False), "## 3. Row reconciliation", recon.to_markdown(index=False),
        "## 4. Before and after", ba.to_markdown(index=False),
        "## 5. Checks asserted in `src/clean.py`\n- order_id unique after dedup\n- every refund matches one delivered order and never exceeds its GMV\n- city equals the store's city\n- no delivered night order before launch or at a night-disabled store"]) + "\n")
    pd.Series(dict(raw_utc=raw["utc"], dups=dups, delivered=len(d))).to_json(OUT / "audit.json")
    print(issues.to_string()); print(recon.to_string())

if __name__ == "__main__":
    main()
