"""What if everyone paid ₹25? Demand and margin taken from the randomised control arm, scaled to all users."""
from common import *
import statsmodels.formula.api as smf

def main():
    d = load(); n = d[d.night & d.since_launch]
    exp = pd.read_csv(ROOT / "data/raw/experiment_assignment.csv").experiment_group.value_counts()
    scale = exp.sum() / exp["control"]
    rows = []
    for label, weeks in [("weeks 1-8", range(9, 17)), ("weeks 5-8", range(13, 17))]:
        x = n[(n.group == "control") & n.week.isin(weeks)]
        for city, g in [("All", x)] + list(x.groupby("city")):
            stores = 16 if city == "All" else 4
            sn = stores * 7 * len(weeks); orders = len(g) * scale / sn
            for refunds in (False, True):
                cm = (g.cm_pre_store - (g.refund if refunds else 0)).mean()
                rows.append(dict(window=label, city=city, refunds_deducted=refunds, orders_per_store_night=orders,
                                 cm_before_store=cm, profit_per_store_night=orders * cm - NIGHT_STORE_COST))
    s = pd.DataFrame(rows).round(1); s.to_csv(ROOT / "outputs/scenario_fee25.csv", index=False)
    print(s.to_string(index=False))
    # ---- 4-week night demand forecast (assumes the current 50/50 fee mix, and no price change) ----
    y = n.groupby("date").size().rename("y").reset_index(); y["t"] = np.arange(len(y)); y["dow"] = y.date.dt.dayofweek
    y = y[y.t >= 14]                                   # drop the novelty fortnight
    train, test = y.iloc[:-14], y.iloc[-14:]
    models = {"weekday average": "y ~ C(dow)", "weekday + trend": "y ~ t + C(dow)"}
    mae = {k: np.abs(smf.ols(f, train).fit().predict(test) - test.y).mean() for k, f in models.items()}
    last = train.set_index("t").y.iloc[-7:].values
    mae["repeat last week"] = np.abs(np.tile(last, 2) - test.y.values).mean()
    best = min(models, key=mae.get); m = smf.ols(models[best], y).fit()
    f = pd.DataFrame(dict(date=pd.date_range("2026-11-23", periods=28))); f["t"] = np.arange(56, 84); f["dow"] = f.date.dt.dayofweek
    pr = m.get_prediction(f).summary_frame(alpha=.2)
    f["forecast"], f["low80"], f["high80"] = pr["mean"], pr.obs_ci_lower, pr.obs_ci_upper
    f[["date", "forecast", "low80", "high80"]].round(0).to_csv(ROOT / "outputs/night_forecast.csv", index=False)
    pd.Series({**mae, "chosen": best, "mean_actual_test": test.y.mean()}).to_csv(ROOT / "outputs/forecast_backtest.csv", header=False)
    print(mae, best, test.y.mean()); print(f.groupby((f.t - 56) // 7).forecast.sum().round())

if __name__ == "__main__":
    main()
