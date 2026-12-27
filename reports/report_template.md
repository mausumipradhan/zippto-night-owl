# Zippto Night Owl: analysis report

**Verdict:** night delivery loses ₹21.52 per order. Free delivery adds orders only temporarily and lowers margin. See the CFO memo for the decision.

## 1. Data quality (M1)
{dq}

Row reconciliation:

{recon}

Judgment calls: refunds are assigned to the original order's time and city; duplicates are matched after time and city are normalised; cancelled orders carry no cost because the cost sheet gives none.

## 2. Unit economics (M2)
CM = 22% × (GMV − discount) + delivery fee − rider (by IST hour) − ₹7 packaging − store share. Store share = ₹2,300 ÷ orders in that store-night. All 896 store-nights had orders. Day carries no store cost because the cost sheet gives none, so night and day are not fully like-for-like: before store cost, night makes ₹48.71 and day ₹97.17.

![waterfall](assets/cm_waterfall.png)

![heatmap](assets/cm_heatmap.png)

By city:

{city}

### Break-even (orders per store-night for night CM = ₹0)
{be}

Fee scenarios marked static keep orders unchanged, so they ignore lost demand. The arm rows use each arm's margin per order.

### Demand-adjusted ₹25 scenario (control arm scaled to all users, weeks 1-8)
{sc}

## 3. The 12 questions (M3)
Queries are in `sql/` and `docs/answer_table.md`.

{answers}

## 4. Experiment (M4)
21,098 free delivery and 20,902 control. Sample-ratio test p = 0.34. Pre-launch orders, GMV and city mix are balanced. Signup tenure differs slightly (standardised difference −0.026, p = 0.009): too small to explain the result.

{exp}

Every row counts all assigned users except the last two, which describe only orders placed. Those two are not causal effects, because free delivery can change who orders. Store-cost-allocated CM spreads a fixed cost over orders, so use the before-store rows for incremental effect. Adjusting for pre-launch orders (CUPED) gives the same direction: see `outputs/experiment_cuped.csv`.

![weekly](assets/experiment_weekly_lift.png)

The weekly slope is lower in the free group than in control (p < 0.001): a novelty effect. Daytime orders per user show no detectable change (+1.0%, CI −0.8% to +2.7%), so there is no evidence of cannibalisation.

**Could it be wrong?** Both arms share stores and riders, so one group's demand can affect the other's service. Users know whether they pay. Week-by-week intervals are not adjusted for multiple tests. Eight weeks cannot show what happens later, and nothing here tests closing night delivery.

## 5. Dashboard (M5)
`streamlit run app.py`. Filters: city, hour band, week, experiment group. Drill-down: city to store to order.

## Bonus
**Do night users order more by day?** No. After launch, night users placed {a:.3f} day orders each and others {b:.3f} (8 weeks). This compares self-selected groups.

**4-week night forecast** (from 23 Nov, weekday averages fitted on weeks 3-8): about 3,605 orders a week. Mean daily error on a 14-day holdout was 18 orders on about 508. It assumes the current half-free pricing; ending the waiver would change demand.

The "ask the data" chat was not built.

## AI judgment (M7)
{ai}
