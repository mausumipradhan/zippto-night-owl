"""Free night delivery vs control: randomisation checks, ITT effects, novelty, spillover."""
from common import *
from scipy import stats

def diff(t, c):
    t, c = np.asarray(t, float), np.asarray(c, float)
    mt, mc = t.mean(), c.mean(); vt, vc = t.var(ddof=1) / len(t), c.var(ddof=1) / len(c)
    return summary(mt, mc, vt, vc)

def ratio(tn, td, cn, cd):
    """Ratio metric (e.g. AOV) with user-clustered delta-method variance."""
    def one(n, d):
        r = n.sum() / d.sum(); return r, np.var(n - r * d, ddof=1) / len(n) / d.mean() ** 2
    (mt, vt), (mc, vc) = one(tn, td), one(cn, cd)
    return summary(mt, mc, vt, vc)

def summary(mt, mc, vt, vc):
    e = mt - mc; se = np.sqrt(vt + vc)
    lift = 100 * e / abs(mc) if mc else np.nan
    lse = 100 * np.sqrt(vt / mc**2 + mt**2 * vc / mc**4)     # delta method
    return dict(control=mc, treatment=mt, diff=e, ci_low=e - 1.96 * se, ci_high=e + 1.96 * se,
                p_value=2 * stats.norm.sf(abs(e / se)), lift_pct=lift,
                lift_low=lift - 1.96 * lse, lift_high=lift + 1.96 * lse)

def user_frame(d):
    u = pd.read_csv(ROOT / "data/raw/experiment_assignment.csv").set_index("customer_id")[["experiment_group"]]
    c = pd.read_csv(ROOT / "data/raw/customers.csv").set_index("customer_id")
    u["city"] = c.city; u["tenure_days"] = (pd.Timestamp("2026-09-28") - pd.to_datetime(c.signup_date)).dt.days
    pre, post = d[~d.since_launch], d[d.since_launch]
    def add(name, x, col=None):
        g = x.groupby("customer_id")
        u[name] = (g.size() if col is None else g[col].sum()).reindex(u.index).fillna(0)
    add("pre_orders", pre); add("pre_gmv", pre, "gmv")
    for k, x in [("night", post[post.night]), ("day", post[~post.night]), ("all", post)]:
        add(f"{k}_orders", x); add(f"{k}_gmv", x, "gmv"); add(f"{k}_cm_var", x, "cm_pre_store")
        add(f"{k}_cm_full", x, "cm"); add(f"{k}_refund", x, "refund")
        u[f"{k}_cm_after_refunds"] = u[f"{k}_cm_var"] - u[f"{k}_refund"]
    u["night_converted"] = (u.night_orders > 0).astype(float); u["any_converted"] = (u.all_orders > 0).astype(float)
    return u

def main():
    d = load(); u = user_frame(d)
    t, c = u[u.experiment_group == "free_delivery"], u[u.experiment_group == "control"]
    srm = stats.chisquare([len(t), len(c)])
    bal = []
    for m in ["pre_orders", "pre_gmv", "tenure_days"]:
        r = diff(t[m], c[m]); smd = r["diff"] / u[m].std()
        bal.append(dict(covariate=m, control=r["control"], treatment=r["treatment"], smd=smd, p_value=r["p_value"]))
    for city in sorted(u.city.unique()):
        r = diff(t.city == city, c.city == city)
        bal.append(dict(covariate=f"share in {city}", control=r["control"], treatment=r["treatment"],
                        smd=r["diff"] / (u.city == city).std(), p_value=r["p_value"]))
    bal = pd.DataFrame(bal)
    res = {}
    for m, label in [("night_converted", "Night conversion (share of users)"), ("any_converted", "Any-order conversion"),
                     ("night_orders", "Night orders per user"), ("night_cm_var", "Night CM per user, before store cost (₹)"),
                     ("night_cm_after_refunds", "Night CM per user, less refunds (₹)"),
                     ("night_cm_full", "Night CM per user, store cost allocated (₹)"),
                     ("day_orders", "Day orders per user (spillover)"), ("all_orders", "All orders per user"),
                     ("day_cm_var", "Day CM per user (₹)"), ("all_cm_var", "All CM per user, before store cost (₹)")]:
        res[label] = diff(t[m], c[m])
    res["Night AOV (₹), users who ordered"] = ratio(t.night_gmv, t.night_orders, c.night_gmv, c.night_orders)
    res["Night CM per order before store (₹)"] = ratio(t.night_cm_var, t.night_orders, c.night_cm_var, c.night_orders)
    res = pd.DataFrame(res).T
    # variance reduction with pre-period orders (CUPED), as a robustness check
    cuped = {}
    for m in ["night_orders", "night_cm_var", "day_orders", "all_orders", "all_cm_var"]:
        theta = np.cov(u[m], u.pre_orders)[0, 1] / u.pre_orders.var()
        adj = u[m] - theta * (u.pre_orders - u.pre_orders.mean())
        cuped[m] = diff(adj[t.index], adj[c.index])
    cuped = pd.DataFrame(cuped).T
    # weekly novelty check
    post = d[d.since_launch & d.night]
    w = post.groupby(["customer_id", "week"]).size().unstack(fill_value=0).reindex(u.index, fill_value=0)
    weekly = pd.DataFrame([dict(week=k - 8, **diff(w.loc[t.index, k], w.loc[c.index, k])) for k in range(9, 17)])
    x = np.arange(8) - 3.5; slope = pd.Series(w.values @ x / (x @ x), index=w.index)   # per-user weekly slope
    trend = diff(slope[t.index], slope[c.index])
    for name, df in [("balance", bal), ("results", res), ("cuped", cuped), ("weekly", weekly)]:
        df.to_csv(ROOT / f"outputs/experiment_{name}.csv", index=(name in ("results", "cuped")))
        print(name); print(df.astype(float, errors="ignore").to_string())
    pd.Series(dict(treatment=len(t), control=len(c), srm_chi2=srm.statistic, srm_p=srm.pvalue,
                   slope_diff=trend["diff"], slope_low=trend["ci_low"], slope_high=trend["ci_high"], slope_p=trend["p_value"])
              ).to_csv(ROOT / "outputs/experiment_checks.csv", header=False)
    print("SRM", len(t), len(c), srm, "trend", trend)
    # Habit and bonus: do night users order more in the day too? (observational, self-selected)
    u["adopter"] = np.where(u.night_orders > 0, "ordered at night", "never at night")
    h = u.groupby(["experiment_group", "adopter"])[["pre_orders", "day_orders", "night_orders"]].mean()
    b = u.groupby("adopter")[["pre_orders", "day_orders"]].mean(); b["change"] = b.day_orders - b.pre_orders
    b["users"] = u.adopter.value_counts(); b.round(3).to_csv(ROOT / "outputs/bonus_night_vs_day.csv")
    print(h.round(3).to_string()); print(b.round(3).to_string())
    print("overall pre/post day per user", u.pre_orders.mean(), u.day_orders.mean())

if __name__ == "__main__":
    main()
