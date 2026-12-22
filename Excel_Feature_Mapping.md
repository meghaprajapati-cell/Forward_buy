# Excel Feature Mapping

## What to tell the client

The app reproduces the workbook's **editable inputs** and **calculated outputs**. It does not display or read results as fixed values.

The table below maps each workbook feature to the matching app location.

## 1. Workbook assumptions → Settings

| Excel location | Workbook feature | App location | What the app does |
|---|---|---|---|
| `Options & DOH!B5` | Cost of capital, 10.6% | Settings → Annual cost of capital (%) | Recalculates carrying cost for every product and option. |
| `Options & DOH!B6` | Savings/deal rate, 13.4% | Settings → Deal savings rate (%) | Recalculates savings and net benefit for every option. |
| `Options & DOH!B7` | Floor stock, 60 days | Settings → Minimum stock floor (days) | Recalculates waiting time and carrying cost. |
| Workbook write-off logic, 365 days | Write-off line | Settings → Advanced → Write-off line (days) | Recalculates stock still on hand after the selected period. |
| Approval formula on row 25 | Approval thresholds | Settings → Advanced → CSCO/CPO and COO thresholds | Recalculates the approver for each option. |
| South Accessories special rule | Zero remaining stock at 2 trucks or fewer | Settings → Advanced → item-level-picking truck limit | Turns the South Accessories hand-picked special case on at the configured truck count. |

## 2. Product-line inputs → Product lines

| Excel location | Workbook feature | App location | Editable in app? |
|---|---|---|---|
| `Options & DOH!A10:A16` | Product-line names | Product lines → Product line dropdown | Name shown; not an independent calculated input. |
| `Options & DOH!B10:B16` | Cost per truck | Product lines → Edit line inputs → Cost per truck | Yes |
| `Options & DOH!C10:C16` | Stock on hand today | Product lines → Edit line inputs → Stock on hand | Yes |
| `Options & DOH!D10:D16` | Last-120-day annual sales rate | Product lines → 120-day annual sales | Yes |
| `Demand by Basis!C5:C11` | Last 12-month annual sales (TTM) | Product lines → TTM annual sales | Yes |
| `Options & DOH!E10:E16` / `Demand by Basis!F5:F11` | 12-month forecast | Product lines → F12M annual sales | Yes |
| `Options & DOH!F10:F16` | Full request trucks | Product lines → Full request trucks | Yes |
| `Options & DOH!G10:G16` | Option 2 trucks | Product lines → Option 2 trucks | Yes |
| `Options & DOH!H10:H16` | Recommended trucks | Product lines → Recommended trucks | Yes |

## 3. Sales-rate formulas → calculation basis

| Excel source | Formula/feature | App result |
|---|---|---|
| `Monthly Sales!G5:J11` | August–November monthly sales × 3 | Last-120-day annual sales used for 120-day DOH and carrying calculations. |
| `Monthly Sales!C5:J11` | April–November monthly sales × 12/8 | Since-launch annual rate, retained as part of the calculation model. |
| `Demand by Basis!C5:C11` | TTM annual sales | TTM days of stock. |
| `Demand by Basis!F5:F11` | F12M forecast annual sales | F12M days of stock. |

## 4. Option calculations → Overview

| Excel location | Workbook result | App location | Live calculation |
|---|---|---|---|
| `Options & DOH!B20:D20` | Spend | Overview → Selected spend and option table | Selected trucks × cost per truck. |
| `Options & DOH!B21:D21` | Carrying cost | Overview → carrying cost row | Uses waiting time, selling time and cost of capital. |
| `Options & DOH!B22:D22` | Stock remaining after 365 days | Overview → stock after 365 days row | Uses the write-off period and stock-selling timeline. |
| `Options & DOH!B23:D23` | Savings | Overview → savings row | Spend × savings rate. |
| `Options & DOH!B24:D24` | Net benefit | Overview → net benefit and financial chart | Savings − carrying cost. |
| `Options & DOH!B25:D25` | Approval tier | Overview → required approval | Uses CSCO/CPO and COO thresholds. |
| `Options & DOH!F17:H17` | Total truck counts | Overview → trucks in selected spend card | Sums selected-line truck quantities. |

## 5. Days-of-stock formulas → Product lines and Days of stock

| Excel location | Workbook feature | App location | Live calculation |
|---|---|---|---|
| `Options & DOH!B28:G34` | DOH before and after the buy | Product lines → line-level comparison; Days of stock → Today/After table | Stock ÷ annual sales × 365. |
| `Options & DOH!H28:H34` | Months until new stock sells | Product lines → months-to-sell card | Waiting time + purchase sell time. |
| `Accessories Items!J17:J29` | Months for fast-moving accessory items | South Accessories line detail | Uses the largest item-months result. |
| `Accessories Items!G17:G29` | Additions for recommended purchases | South Accessories item-level logic | Drives the fast-mover months-to-sell special case. |

## 6. South Accessories special rules

| Excel feature | App behavior |
|---|---|
| Only fast-moving items receive the recommended addition | The app keeps an item-level fast-mover list. |
| 2 trucks or fewer force remaining stock after 365 days to zero | The app applies the configurable item-level-picking limit. |
| Months to sell uses the largest fast-mover item result | The app calculates the maximum relevant item months for South Accessories. |

## 7. Dynamic behavior

Changing a value in the app does not replace the number with a saved answer. It reruns the relevant workbook formulas.

A change can immediately update:

- Spend
- Carrying cost
- Savings
- Net benefit
- Stock remaining after the write-off period
- Approval tier
- Total trucks
- TTM, 120-day and F12M DOH
- Months to sell
- Overview chart and planning insight

## 8. What was verified

The supplied practice workbook and `expected_results.csv` were used to validate option totals and South Membrane sensitivity. Automated tests cover the calculation functions and a South Membrane change from 12 to 13 trucks.
