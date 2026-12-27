from common import *
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, matplotlib.colors as mc

plt.rcParams.update({"figure.dpi": 200, "font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.titleweight": "bold", "axes.titlelocation": "left", "savefig.bbox": "tight"})
GOOD, BAD, INK = "#1b7f5c", "#c0392b", "#34495e"

def main():
    A = ROOT / "assets"
    w = pd.read_csv(ROOT / "outputs/unit_economics_bucket.csv").set_index("bucket")
    fig, ax = plt.subplots(1, 2, figsize=(11, 4.4), sharey=True)
    for a, b in zip(ax, ["night", "day"]):
        r = w.loc[b]; steps = [("Net\nrevenue", r.net_revenue), ("Rider", -r.rider), ("Packaging", -r.packaging), ("Night\nstore", -r.store_cost)]
        run = 0
        for i, (name, v) in enumerate(steps):
            a.bar(i, abs(v), bottom=min(run, run + v), color=GOOD if v > 0 else BAD)
            a.text(i, max(run, run + v) + 2, f"{'+' if v > 0 else '−' if v < 0 else ''}₹{abs(v):.0f}", ha="center"); run += v
        a.bar(4, r.cm, color=INK); a.text(4, max(r.cm, 0) + 2, f"{'−' if r.cm < 0 else ''}₹{abs(r.cm):.2f}", ha="center", weight="bold")
        a.axhline(0, color="black", lw=.8); a.set_xticks(range(5), [s[0] for s in steps] + ["CM"]); a.set_title(f"{b.title()} order")
    ax[0].set_ylabel("₹ per order")
    fig.suptitle("Night orders lose money once the store is paid for (since 28 Sep 2026)", weight="bold")
    fig.savefig(A / "cm_waterfall.png"); plt.close(fig)

    h = pd.read_csv(ROOT / "outputs/unit_economics_city_band.csv").pivot(index="city", columns="band", values="cm")
    h = h[["00-01", "01-02", "02-03", "03-04", "06-12", "12-18", "18-24"]]
    fig, a = plt.subplots(figsize=(9, 3.6))
    a.imshow(h, cmap="RdYlGn", norm=mc.TwoSlopeNorm(0, -100, 100), aspect="auto")
    for i in range(h.shape[0]):
        for j in range(h.shape[1]):
            v = h.iat[i, j]; a.text(j, i, f"{v:.0f}", ha="center", va="center", color="white" if abs(v) > 70 else "black")
    a.axvline(3.5, color="black", lw=2); a.set_xticks(range(7), h.columns); a.set_yticks(range(4), h.index)
    a.set_title("Contribution margin per order (₹), city × hour band. Left of the line = night")
    fig.savefig(A / "cm_heatmap.png"); plt.close(fig)

    k = pd.read_csv(ROOT / "outputs/experiment_weekly.csv")
    fig, a = plt.subplots(figsize=(8, 4))
    a.errorbar(k.week, k.lift_pct, yerr=[k.lift_pct - k.lift_low, k.lift_high - k.lift_pct], fmt="o-", color=INK, capsize=4)
    a.axhline(0, color=BAD, lw=1, ls="--")
    for x, v in zip(k.week, k.lift_pct):
        a.annotate(f"{v:.0f}%" if round(v) else "0%", (x, v), textcoords="offset points", xytext=(8, 4))
    a.set_xlabel("Week since launch"); a.set_ylabel("Lift in night orders per assigned user (%)")
    a.set_title("Free-delivery lift fades to zero by week 8 (95% CI)")
    fig.savefig(A / "experiment_weekly_lift.png"); plt.close(fig)

if __name__ == "__main__":
    main()
