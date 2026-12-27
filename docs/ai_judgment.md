# AI judgment (M7)

**Where AI helped.** Claude (Anthropic) profiled the files, wrote the pipeline, SQL, statistics, charts, dashboard and drafts.

**How it was checked.**
- Q1-Q12 are computed in DuckDB SQL from the raw CSVs, separately from the pandas cleaning, and `src/answers.py` asserts the two agree on the main figures.
- Assertions cover unique order IDs, refund-to-order matching, city = store city, a store-night grid of 16 × 56 = 896, and no rows added by the cost join.
- The dashboard was run headlessly and its night-view cards and experiment table matched Q4, Q5, Q6, Q8 and Q12.

**Where it was wrong.**
- An early AI check bucketed every row by its own timestamp. It reported 1,473 "night orders before launch" and about 640 at stores with night delivery off. These were refund rows, which are stamped exactly 6 hours after the order. The fix was to attach each refund to its order. Left alone, 4,303 refunds would have sat in the wrong night/day bucket.
- The first margin waterfall showed day CM as ₹97.18 while SQL said ₹97.17, because it added up rounded parts. Looking at the chart caught it.

**What a human should still confirm.** Whether refunds should reduce margin (the cost sheet does not say), and whether ₹2,300 per store-night is avoidable if night closes.
