# Data quality audit

## 1. Raw schema (before any change)

|                   | dtype   |   nulls |   distinct |
|:------------------|:--------|--------:|-----------:|
| order_id          | str     |       0 |     336547 |
| customer_id       | str     |       0 |      40403 |
| store_id          | str     |       0 |         28 |
| rider_id          | str     |       0 |        240 |
| city              | str     |       0 |         13 |
| created_at        | str     |       0 |     333070 |
| source_system     | str     |       0 |          2 |
| status            | str     |       0 |          3 |
| gmv               | float64 |       0 |     105242 |
| discount          | float64 |       0 |       5120 |
| delivery_fee      | float64 |       0 |          3 |
| promo_code        | str     |  280899 |          2 |
| promised_minutes  | int64   |       0 |          2 |
| delivered_minutes | float64 |   18921 |         24 |
| is_test           | bool    |       0 |          2 |

Timestamp formats (9 = any digit):

| created_at           |   count |
|:---------------------|--------:|
| 9999-99-99 99:99:99  |  238025 |
| 9999-99-99T99:99:99Z |  102224 |

City spellings:

| city      |   count |
|:----------|--------:|
| Bengaluru |   80300 |
| Mumbai    |   72839 |
| Gurugram  |   42640 |
| Hyderabad |   42111 |
| Bombay    |   15687 |
| mumbai    |   15577 |
| bengaluru |   11624 |
| Bangalore |   11578 |
| BLR       |   11501 |
| Gurgaon   |    9228 |
| gurugram  |    9088 |
| hyderabad |    9041 |
| Hyd       |    9035 |

Raw duplicate order_id rows: 3,702. Negative-GMV rows: 10,128. Test rows: 917.

## 2. Issues and fixes

| issue                                      |   rows affected | fix                                                                                                |
|:-------------------------------------------|----------------:|:---------------------------------------------------------------------------------------------------|
| UTC timestamps (legacy_pos) mixed with IST |          102224 | +05:30 before bucketing; 17,710 rows changed night/day                                             |
| Non-canonical city spellings               |          102359 | trim, lower-case, map to 4 cities; checked against store city                                      |
| Duplicate rows                             |            3702 | 1,133 exact + 2,569 that differ only by clock/city spelling/source                                 |
| Test orders (₹1, C_TEST_QA)                |             917 | excluded (900 left after dedup)                                                                    |
| Refunds as negative rows (-R ids)          |           10005 | joined to original order; exactly 6 h later, 4,303 would change night/day if left on own timestamp |
| Cancelled orders                           |            8661 | excluded from delivered metrics                                                                    |

## 3. Row reconciliation

| step                             |   rows before |   change |   rows after |
|:---------------------------------|--------------:|---------:|-------------:|
| Raw rows                         |        340249 |        0 |       340249 |
| Remove duplicate rows            |        340249 |    -3702 |       336547 |
| Remove test orders (after dedup) |        336547 |     -900 |       335647 |
| Move refund rows into a column   |        335647 |   -10005 |       325642 |
| Set aside cancelled orders       |        325642 |    -8661 |       316981 |

## 4. Before and after

| measure           |      before |       after |
|:------------------|------------:|------------:|
| rows              |      340249 |      316981 |
| delivered rows    |      321328 |      316981 |
| city spellings    |          13 |           4 |
| distinct order_id |      336547 |      316981 |
| delivered GMV (₹) | 181,599,936 | 179,631,206 |

## 5. Checks asserted in `src/clean.py`
- order_id unique after dedup
- every refund matches one delivered order and never exceeds its GMV
- city equals the store's city
- no delivered night order before launch or at a night-disabled store
