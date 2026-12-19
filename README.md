# Aircraft Asset Quick Calc ✈

**Lease or buy the aircraft? Answer in 15 seconds.**

A zero-login, single-file web tool for airline fleet & asset managers, built for
NERDCONF Merry Shipmas OPEN BUILD. Open `index.html` — a sample narrowbody is
already loaded and the verdict is on screen. No sign-up, no network calls, works
offline and on GitHub Pages / Cloudflare Pages / Netlify as-is.

## 30-second judge walkthrough

1. **0–5s** — Read the blue verdict banner: cheapest option, the NPV gap, and the
   breakeven monthly rent vs your quote (your negotiating headroom).
2. **5–15s** — Drag the **Monthly lease rate** or **Residual value** slider. The
   verdict, KPI cards, charts and sensitivity table update live; push rent past
   ~$483k/mo on the sample and the verdict flips from lease to financed purchase.
3. **15–25s** — Tap **Widebody** or **Regional** presets, or open *Advanced
   assumptions* (finance rate, down payment, tax, maintenance reserve).
4. **25–30s** — Hit **🔗 Copy share link**: your exact scenario is encoded in the
   URL query string. Scroll for *How to read this number*, the ship log, and
   what I learned.

## What it computes

Three scenarios over the same term, annual end-of-year cash flows, USD:

| Scenario | Cash flows |
|---|---|
| Operating lease | Rent × 12 + maintenance each year, minus tax shield on both. No residual. |
| Financed purchase | Down payment at year 0; level annual debt service on the balance; maintenance; tax shields on maintenance, straight-line depreciation and interest; residual sale (net of simplified disposal tax, plus any remaining loan balloon) at term end. |
| Direct purchase | Full price at year 0; maintenance and depreciation shield; residual sale at term end. |

Outputs: NPV of cost per scenario, monthly equivalent cost (EAC ÷ 12),
breakeven monthly lease rate vs each ownership route, residual-value
sensitivity table (±20 pts), NPV bar chart and annual cash-cost lines (inline
SVG, no libraries).

## Formulas

```
annuity_factor(r, n)   = (1 − (1+r)^−n) / r          (n if r = 0)
loan_payment(P, r, n)  = P·r / (1 − (1+r)^−n)        (P/n if r = 0)
maintenance/yr         = monthly_reserve×12 + per_hour_rate × annual_hours
depreciation/yr        = price × (1 − residual_rate) / depreciation_years
NPV                    = Σ net_cost(year) / (1 + discount_rate)^year
EAC                    = NPV / annuity_factor(discount_rate, term)
monthly equivalent     = EAC / 12
breakeven rent         = (NPV_buy − NPV_lease_at_zero_rent)
                         / ((1 − tax_rate) × 12 × annuity_factor(discount_rate, term))
disposal (final year)  = −sale_price + (sale_price − book_value) × tax_rate
                         (+ remaining loan balance if loan outlives the term)
```

The JS is a faithful port of a tested Python model
(`pi-jarvis/projects/2026-12-18-aircraft-lease-calc/lease_calc.py`, 12 unit
tests). In the web UI the loan amortisation period equals the term; the Python
model also supports a longer loan with a balloon at the horizon.

## Assumptions — read this before trusting a number

- **All preset values are illustrative reference figures** for a mid-life
  aircraft of each class (narrowbody ~$55M / $450k/mo, widebody ~$160M /
  $1.25M/mo, regional ~$28M / $250k/mo). They are **not** market quotes,
  valuations, or advice. Replace them with your own deal terms.
- Aircraft **age** is shown as context (entry → exit age); the model takes the
  end-of-term residual % directly rather than inventing a depreciation curve.
- Simplified tax: rent, maintenance, depreciation and interest are deductible
  at one flat rate; shields are usable immediately. No jurisdiction specifics,
  loss carry-forwards, VAT or withholding.
- Maintenance is a monthly reserve + per-flight-hour rate, identical in every
  scenario, so it moves absolute NPV but mostly cancels in the lease-vs-buy gap.
- Not modelled: lease return conditions & reserve settlements, engine overhaul
  timing, financing fees, FX, inflation, insurance, crew/fuel, revenue.
  Use it to frame the decision and find the breakeven — then underwrite the deal.

## Verify the math

```sh
python3 test_formulas.py   # needs Node + the source Python model
```

Extracts the script from `index.html`, runs it under Node, and compares
NPV / EAC / breakeven against `lease_calc.py` for 7 scenarios (Pi example,
three presets, zero-discount, zero-finance-rate, high-residual), anchored to
the published example output (lease NPV $40,424,276; financed $87,005,594;
direct $101,510,104; breakeven $1,032,016 / $1,235,041 per month).
Result at ship time: **all checks passed, JS = Python to the dollar.**

## Ship log

- **v1 — Dec 19, 2026 (Merry Shipmas week).** Shipped during the event window:
  three aircraft-class presets, live lease / financed-buy / cash-buy NPV,
  monthly equivalent cost, breakeven rent, residual sensitivity, shareable URL
  state, input validation, fully offline single file. Formulas ported from the
  tested Python model and re-verified in JS against its example output.
- **Next (v2):** AI analyst note explaining your scenario in plain language
  (placeholder section is in the page; no keys, no fake metrics), maintenance
  reserve settlement at lease return, monthly cash-flow timing.

## What I learned

The hardest part wasn't the finance — it was honesty about scope. A
lease-vs-buy model can absorb endless realism, but a fleet manager's first
question is always just: *"At what rent does this flip?"* Shipping the
breakeven, clearly labelled assumptions, and a sensitivity table beats a black
box with more inputs. Porting a tested model and pinning the web version to
its example numbers also catches sign errors that eyeballing never would.

## Files

- `index.html` — the whole app (inline CSS/JS, zero dependencies).
- `test_formulas.py` — formula verification against the source model.
- `README.md` — this file.
