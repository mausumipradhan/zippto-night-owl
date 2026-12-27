from pathlib import Path
import pandas as pd, numpy as np
ROOT = Path(__file__).resolve().parents[1]
NIGHT_STORE_COST, PACKAGING, MARGIN, NIGHTS = 2300.0, 7.0, 0.22, 56

def load():
    """Cleaned delivered orders with per-order economics."""
    d = pd.read_parquet(ROOT / "data/processed/orders_clean.parquet")
    rider = pd.read_csv(ROOT / "data/raw/cost_rider_by_hour.csv").set_index("hour").rider_cost_per_order
    d["net_revenue"] = MARGIN * (d.gmv - d.discount) + d.delivery_fee
    d["rider"] = d.hour.map(rider); d["packaging"] = PACKAGING
    d["cm_pre_store"] = d.net_revenue - d.rider - d.packaging
    night = d.night & d.since_launch
    per_sn = d[night].groupby(["store_id", "date"]).order_id.transform("size")
    d["store_cost"] = 0.0
    d.loc[night, "store_cost"] = NIGHT_STORE_COST / per_sn
    stores = pd.read_csv(ROOT / "data/raw/stores.csv")
    total = stores.night_enabled.sum() * NIGHTS * NIGHT_STORE_COST
    empty_cost = total - d.store_cost.sum()          # cost of store-nights with no orders
    assert abs(empty_cost) < 1e-3 or empty_cost > 0, "fixed cost double counted"
    assert np.isclose(empty_cost % NIGHT_STORE_COST, 0, atol=1e-3) or np.isclose(empty_cost % NIGHT_STORE_COST, NIGHT_STORE_COST)
    d["cm"] = d.cm_pre_store - d.store_cost
    d["band"] = pd.cut(d.hour, [-1, 0, 1, 2, 3, 11, 17, 23], labels=["00-01", "01-02", "02-03", "03-04", "06-12", "12-18", "18-24"]).astype(str)
    return d
