# Zippto Night Owl: analysis report

**Verdict:** night delivery loses ₹21.52 per order. Free delivery adds orders only temporarily and lowers margin. See the CFO memo for the decision.

## 1. Data quality (M1)
| issue                                      |   rows affected | fix                                                                                                |
|:-------------------------------------------|----------------:|:---------------------------------------------------------------------------------------------------|
| UTC timestamps (legacy_pos) mixed with IST |          102224 | +05:30 before bucketing; 17,710 rows changed night/day                                             |
| Non-canonical city spellings               |          102359 | trim, lower-case, map to 4 cities; checked against store city                                      |
| Duplicate rows                             |            3702 | 1,133 exact + 2,569 that differ only by clock/city spelling/source                                 |
| Test orders (₹1, C_TEST_QA)                |             917 | excluded (900 left after dedup)                                                                    |
| Refunds as negative rows (-R ids)          |           10005 | joined to original order; exactly 6 h later, 4,303 would change night/day if left on own timestamp |
| Cancelled orders                           |            8661 | excluded from delivered metrics                                                                    |

Row reconciliation:

| step                             |   rows before |   change |   rows after |
|:---------------------------------|--------------:|---------:|-------------:|
| Raw rows                         |        340249 |        0 |       340249 |
| Remove duplicate rows            |        340249 |    -3702 |       336547 |
| Remove test orders (after dedup) |        336547 |     -900 |       335647 |
| Move refund rows into a column   |        335647 |   -10005 |       325642 |
| Set aside cancelled orders       |        325642 |    -8661 |       316981 |

Judgment calls: refunds are assigned to the original order's time and city; duplicates are matched after time and city are normalised; cancelled orders carry no cost because the cost sheet gives none.

## 2. Unit economics (M2)
CM = 22% × (GMV − discount) + delivery fee − rider (by IST hour) − ₹7 packaging − store share. Store share = ₹2,300 ÷ orders in that store-night. All 896 store-nights had orders. Day carries no store cost because the cost sheet gives none, so night and day are not fully like-for-like: before store cost, night makes ₹48.71 and day ₹97.17.

![waterfall](assets/cm_waterfall.png)

![heatmap](assets/cm_heatmap.png)

By city:

| city      | bucket   | orders   | net_revenue   | rider   | store_cost   | cm_pre_store   | cm     |
|:----------|:---------|:---------|:--------------|:--------|:-------------|:---------------|:-------|
| Bengaluru | day      | 48679    | 138.8         | 34.81   | 0.0          | 96.98          | 96.98  |
| Bengaluru | night    | 10070    | 114.39        | 58.0    | 51.16        | 49.39          | -1.77  |
| Gurugram  | day      | 25770    | 139.44        | 34.81   | 0.0          | 97.63          | 97.63  |
| Gurugram  | night    | 5239     | 112.68        | 58.0    | 98.34        | 47.68          | -50.65 |
| Hyderabad | day      | 25581    | 138.94        | 34.8    | 0.0          | 97.14          | 97.14  |
| Hyderabad | night    | 5061     | 114.65        | 58.0    | 101.8        | 49.65          | -52.14 |
| Mumbai    | day      | 44353    | 138.96        | 34.82   | 0.0          | 97.14          | 97.14  |
| Mumbai    | night    | 8973     | 113.01        | 58.0    | 57.42        | 48.01          | -9.41  |

### Break-even (orders per store-night for night CM = ₹0)
| scenario                     | cm_before_store   | current_orders   | breakeven_orders   | uplift_needed_pct   |
|:-----------------------------|:------------------|:-----------------|:-------------------|:--------------------|
| Actual, all night            | 48.71             | 32.7             | 47.2               | 44                  |
| Actual, Bengaluru            | 49.39             | 45.0             | 46.6               | 4                   |
| Actual, Gurugram             | 47.68             | 23.4             | 48.2               | 106                 |
| Actual, Hyderabad            | 49.65             | 22.6             | 46.3               | 105                 |
| Actual, Mumbai               | 48.01             | 40.1             | 47.9               | 20                  |
| Actual, control arm          | 61.99             | n/a              | 37.1               | n/a                 |
| Actual, free_delivery arm    | 37.26             | n/a              | 61.7               | n/a                 |
| Static: everyone pays ₹25    | 62.13             | 32.7             | 37.0               | 13                  |
| Static: everyone pays ₹15    | 52.13             | 32.7             | 44.1               | 35                  |
| Static: everyone pays ₹0     | 37.13             | 32.7             | 61.9               | 89                  |
| Static: ₹25 fee, no NIGHT15  | 64.52             | 32.7             | 35.6               | 9                   |
| Actual, less refunds in full | 35.79             | 32.7             | 64.3               | 96                  |

Fee scenarios marked static keep orders unchanged, so they ignore lost demand. The arm rows use each arm's margin per order.

### Demand-adjusted ₹25 scenario (control arm scaled to all users, weeks 1-8)
| city      | refunds_deducted   | orders_per_store_night   | cm_before_store   | profit_per_store_night   |
|:----------|:-------------------|:-------------------------|:------------------|:-------------------------|
| All       | False              | 30.5                     | 62.0              | -411.0                   |
| All       | True               | 30.5                     | 49.0              | -806.5                   |
| Bengaluru | False              | 42.4                     | 61.8              | 324.0                    |
| Bengaluru | True               | 42.4                     | 48.1              | -257.4                   |
| Gurugram  | False              | 21.4                     | 61.1              | -993.3                   |
| Gurugram  | True               | 21.4                     | 47.3              | -1287.1                  |
| Hyderabad | False              | 21.6                     | 63.3              | -934.3                   |
| Hyderabad | True               | 21.6                     | 53.4              | -1148.0                  |
| Mumbai    | False              | 36.5                     | 61.9              | -40.5                    |
| Mumbai    | True               | 36.5                     | 48.4              | -533.7                   |

## 3. The 12 questions (M3)
Queries are in `sql/` and `docs/answer_table.md`.

| question                                        | answer                                                                                                                                                               |
|:------------------------------------------------|:---------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Q1. Delivered orders after cleaning             | delivered_orders=316,981                                                                                                                                             |
| Q2. Net GMV by city since launch                | Bengaluru, net_gmv=32,123,771.74; Mumbai, net_gmv=29,164,027.49; Gurugram, net_gmv=17,017,372.66; Hyderabad, net_gmv=16,815,852.52                                   |
| Q3. Night share of orders since launch (%)      | night_share_pct=16.89                                                                                                                                                |
| Q4. AOV (GMV), night vs day                     | night, aov=475.08; day, aov=575.30                                                                                                                                   |
| Q5. On-time %, night vs day                     | night, on_time_pct=80.31; day, on_time_pct=66.58                                                                                                                     |
| Q6. Contribution margin per order, night vs day | night, cm_per_order=-21.52; day, cm_per_order=97.17                                                                                                                  |
| Q7. City with most negative CM per night order  | Hyderabad, night_cm_per_order=-52.14; Gurugram, night_cm_per_order=-50.65; Mumbai, night_cm_per_order=-9.41; Bengaluru, night_cm_per_order=-1.77                     |
| Q8. Night repeat rate (%)                       | night_customers=8,968, repeaters=7,687, repeat_rate_pct=85.72                                                                                                        |
| Q9. Refund rate (%), night vs day               | night, refund_rate_pct=2.72; day, refund_rate_pct=1.81                                                                                                               |
| Q10. Duplicate rows removed                     | duplicate_rows_removed=3,702                                                                                                                                         |
| Q11. Raw rows stamped in UTC                    | utc_rows=102,224                                                                                                                                                     |
| Q12. Night orders per assigned user, and lift   | control, users=20,902, orders=13,589, night_orders_per_user=0.65, lift_pct=0; free_delivery, users=21,098, orders=15,754, night_orders_per_user=0.75, lift_pct=14.85 |

## 4. Experiment (M4)
21,098 free delivery and 20,902 control. Sample-ratio test p = 0.34. Pre-launch orders, GMV and city mix are balanced. Signup tenure differs slightly (standardised difference −0.026, p = 0.009): too small to explain the result.

| metric                                      | control   | free    | difference   | CI_95              | lift   | p      |
|:--------------------------------------------|:----------|:--------|:-------------|:-------------------|:-------|:-------|
| Night conversion (share of users)           | 0.212     | 0.215   | 0.004        | -0.004 to 0.011    | +1.7%  | 0.377  |
| Any-order conversion                        | 0.895     | 0.895   | 0.000        | -0.005 to 0.006    | +0.0%  | 0.891  |
| Night orders per user                       | 0.650     | 0.747   | 0.097        | 0.067 to 0.126     | +14.9% | <0.001 |
| Night CM per user, before store cost (₹)    | 40.298    | 27.821  | -12.477      | -14.155 to -10.799 | -31.0% | <0.001 |
| Night CM per user, less refunds (₹)         | 31.861    | 18.217  | -13.644      | -15.384 to -11.905 | -42.8% | <0.001 |
| Night CM per user, store cost allocated (₹) | -5.406    | -24.577 | -19.171      | -20.500 to -17.842 | n/a    | <0.001 |
| Day orders per user (spillover)             | 3.421     | 3.454   | 0.033        | -0.026 to 0.091    | +1.0%  | 0.275  |
| All orders per user                         | 4.071     | 4.201   | 0.129        | 0.064 to 0.195     | +3.2%  | <0.001 |
| Day CM per user (₹)                         | 331.537   | 336.550 | 5.012        | -1.069 to 11.093   | +1.5%  | 0.106  |
| All CM per user, before store cost (₹)      | 371.836   | 364.371 | -7.465       | -13.772 to -1.158  | -2.0%  | 0.020  |
| Night AOV (₹), users who ordered            | 474.543   | 475.536 | 0.993        | -4.207 to 6.193    | +0.2%  | 0.708  |
| Night CM per order before store (₹)         | 61.985    | 37.258  | -24.727      | -25.868 to -23.586 | -39.9% | <0.001 |

Every row counts all assigned users except the last two, which describe only orders placed. Those two are not causal effects, because free delivery can change who orders. Store-cost-allocated CM spreads a fixed cost over orders, so use the before-store rows for incremental effect. Adjusting for pre-launch orders (CUPED) gives the same direction: see `outputs/experiment_cuped.csv`.

![weekly](assets/experiment_weekly_lift.png)

The weekly slope is lower in the free group than in control (p < 0.001): a novelty effect. Daytime orders per user show no detectable change (+1.0%, CI −0.8% to +2.7%), so there is no evidence of cannibalisation.

**Could it be wrong?** Both arms share stores and riders, so one group's demand can affect the other's service. Users know whether they pay. Week-by-week intervals are not adjusted for multiple tests. Eight weeks cannot show what happens later, and nothing here tests closing night delivery.

## 5. Dashboard (M5)
`streamlit run app.py`. Filters: city, hour band, week, experiment group. Drill-down: city to store to order.

## Bonus
**Do night users order more by day?** No. After launch, night users placed 3.439 day orders each and others 3.437 (8 weeks). This compares self-selected groups.

**4-week night forecast** (from 23 Nov, weekday averages fitted on weeks 3-8): about 3,605 orders a week. Mean daily error on a 14-day holdout was 18 orders on about 508. It assumes the current half-free pricing; ending the waiver would change demand.

The "ask the data" chat was not built.

## AI judgment (M7)
**Where AI helped.** Claude (Anthropic) profiled the files, wrote the pipeline, SQL, statistics, charts, dashboard and drafts.

**How it was checked.**
- Q1-Q12 are computed in DuckDB SQL from the raw CSVs, separately from the pandas cleaning, and `src/answers.py` asserts the two agree on the main figures.
- Assertions cover unique order IDs, refund-to-order matching, city = store city, a store-night grid of 16 × 56 = 896, and no rows added by the cost join.
- The dashboard was run headlessly and its night-view cards and experiment table matched Q4, Q5, Q6, Q8 and Q12.

**Where it was wrong.**
- An early AI check bucketed every row by its own timestamp. It reported 1,473 "night orders before launch" and about 640 at stores with night delivery off. These were refund rows, which are stamped exactly 6 hours after the order. The fix was to attach each refund to its order. Left alone, 4,303 refunds would have sat in the wrong night/day bucket.
- The first margin waterfall showed day CM as ₹97.18 while SQL said ₹97.17, because it added up rounded parts. Looking at the chart caught it.

**What a human should still confirm.** Whether refunds should reduce margin (the cost sheet does not say), and whether ₹2,300 per store-night is avoidable if night closes.
