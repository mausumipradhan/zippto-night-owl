from common import *

def main():
    d = load(); p = d[d.since_launch].copy(); p["bucket"] = np.where(p.night, "night", "day")
    cols = ["gmv", "net_revenue", "rider", "packaging", "store_cost", "cm_pre_store", "cm", "refund"]
    wf = p.groupby("bucket")[cols].mean(); wf["cm_after_refunds"] = wf.cm - wf.refund
    wf["orders"] = p.groupby("bucket").size(); wf.round(2).to_csv(ROOT / "outputs/unit_economics_bucket.csv")
    for k, name in [(["city", "bucket"], "city"), (["band"], "band"), (["city", "band"], "city_band")]:
        t = p.groupby(k)[cols].mean(); t["orders"] = p.groupby(k).size()
        t.round(2).to_csv(ROOT / f"outputs/unit_economics_{name}.csv")
        print(t[["orders", "net_revenue", "rider", "store_cost", "cm_pre_store", "cm"]].round(2).to_string())
    # break-even orders per store-night = 2300 / contribution per order before store cost
    n = p[p.night]
    def row(label, x, cm):
        stores = x.store_id.nunique(); cur = len(x) / (stores * NIGHTS); c = cm.mean()
        be = NIGHT_STORE_COST / c if c > 0 else np.nan
        return dict(scenario=label, cm_before_store=round(c, 2), current_orders=round(cur, 1),
                    breakeven_orders=round(be, 1) if c > 0 else "never",
                    uplift_needed_pct=round(100 * (be / cur - 1)) if c > 0 else "never")
    base = n.cm_pre_store
    rows = [row("Actual, all night", n, base)]
    rows += [row(f"Actual, {c}", g, g.cm_pre_store) for c, g in n.groupby("city")]
    for g, x in n.groupby("group"):
        rows.append(row(f"Actual, {g} arm", x, x.cm_pre_store))
    # static scenarios: same orders, price changed. They ignore lost demand.
    for fee in (25, 15, 0):
        rows.append(row(f"Static: everyone pays ₹{fee}", n, base - n.delivery_fee + fee))
    rows.append(row("Static: ₹25 fee, no NIGHT15", n, base - n.delivery_fee + 25 + MARGIN * n.discount))
    rows.append(row("Actual, less refunds in full", n, base - n.refund))
    be = pd.DataFrame(rows).astype(object)
    # arm rows: each arm is half the users, so 'current_orders' for an arm is not a store-night volume
    be.loc[be.scenario.str.contains("arm"), ["current_orders", "uplift_needed_pct"]] = "n/a"
    be.to_csv(ROOT / "outputs/breakeven.csv", index=False)
    wk = p[p.night].groupby("week").agg(orders=("order_id", "size"), cm=("cm", "mean"), pre=("cm_pre_store", "mean"))
    wk["per_store_night"] = wk.orders / (16 * 7)
    wk.round(2).to_csv(ROOT / "outputs/night_weekly.csv")
    print(wf.T.round(2).to_string()); print(be.to_string(index=False)); print(wk.round(2).to_string())
    loss = -(n.cm.sum()); print("night total CM", -loss, "per week", -loss / 8)
    print("night CM by store", n.groupby("store_id").cm.sum().round().to_dict())

if __name__ == "__main__":
    main()
