#!/usr/bin/env python3
"""Verify the web app's JS formulas against the source Python model.

Extracts the <script> from index.html, runs it under Node, and compares
NPV / EAC / breakeven rent with lease_calc.py for the Pi example plus
several preset-shaped scenarios. Exit code 0 = all match within $1.
"""
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
PI_DIR = HERE.parents[1] / "pi-jarvis" / "projects" / "2026-12-18-aircraft-lease-calc"
sys.path.insert(0, str(PI_DIR))
from lease_calc import Assumptions, break_even_rents, calculate, example_assumptions  # noqa: E402

# (label, Assumptions) — Pi example first, then the three web presets and edge cases.
CASES = [
    ("pi-example", example_assumptions()),
    ("narrowbody-preset", Assumptions(price=55e6, monthly_rent=450e3, lease_years=12,
        residual_rate=0.45, maintenance_monthly=40e3, maintenance_per_hour=500)),
    ("widebody-preset", Assumptions(price=160e6, monthly_rent=1_250e3, lease_years=12,
        residual_rate=0.45, maintenance_monthly=90e3, maintenance_per_hour=1100,
        annual_flight_hours=4200)),
    ("regional-preset", Assumptions(price=28e6, monthly_rent=250e3, lease_years=10,
        finance_years=10, residual_rate=0.40, maintenance_monthly=25e3,
        maintenance_per_hour=350, annual_flight_hours=2800)),
    ("zero-discount", Assumptions(discount_rate=0.0, maintenance_monthly=40e3,
        maintenance_per_hour=500)),
    ("zero-finance-rate", Assumptions(finance_rate=0.0, maintenance_monthly=40e3,
        maintenance_per_hour=500)),
    ("high-residual", Assumptions(residual_rate=0.65, maintenance_monthly=40e3,
        maintenance_per_hour=500)),
]

# Expected values from Pi example_output.md (independent anchor).
EXPECTED_EXAMPLE = {
    "operating_lease": (40_424_276, 5_364_100),
    "financed_purchase": (87_005_594, 11_545_209),
    "direct_purchase": (101_510_104, 13_469_885),
}
EXPECTED_BE = {"financed_purchase": 1_032_016, "direct_purchase": 1_235_041}
KEYMAP = {"operating_lease": "operating_lease", "financed_lease": "financed_purchase",
          "direct_purchase": "direct_purchase"}


def to_js(a: Assumptions) -> dict:
    return dict(price=a.price, monthlyRent=a.monthly_rent, termYears=a.lease_years,
                residualRate=a.residual_rate, discountRate=a.discount_rate,
                financeRate=a.finance_rate, financeYears=a.finance_years,
                downPaymentRate=a.down_payment_rate, taxRate=a.tax_rate,
                depreciationYears=a.depreciation_years,
                maintenanceMonthly=a.maintenance_monthly,
                maintenancePerHour=a.maintenance_per_hour,
                annualFlightHours=a.annual_flight_hours)


def main() -> int:
    html = (HERE / "index.html").read_text(encoding="utf-8")
    js = re.search(r"<script>(.*?)</script>", html, re.S).group(1)
    payload = json.dumps([to_js(a) for _, a in CASES])
    runner = (
        "const m=require(process.argv[1]);const cases=JSON.parse(process.argv[2]);"
        "console.log(JSON.stringify(cases.map(a=>({"
        "res:Object.fromEntries(Object.entries(m.calculate(a)).map(([k,s])=>[k,[s.npv,s.eac]])),"
        "be:m.breakEvenRents(a)}))));"
    )
    with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False) as f:
        f.write(js)
        js_path = f.name
    out = subprocess.run(["node", "-e", runner, js_path, payload],
                         capture_output=True, text=True, timeout=60)
    if out.returncode != 0:
        print("Node failed:\n", out.stderr)
        return 1
    js_results = json.loads(out.stdout)

    failures = 0
    for (label, a), jr in zip(CASES, js_results):
        py = calculate(a)
        be = break_even_rents(a)
        for py_key, js_key in KEYMAP.items():
            for i, what in enumerate(("NPV", "EAC")):
                want = (py[py_key].npv, py[py_key].eac)[i]
                got = jr["res"][js_key][i]
                ok = abs(got - want) <= 1.0
                failures += not ok
                print(f"{'PASS' if ok else 'FAIL'} {label} {js_key} {what}: JS={got:,.0f} PY={want:,.0f}")
        for py_key, js_key in (("financed_lease", "financed_purchase"),
                               ("direct_purchase", "direct_purchase")):
            ok = abs(jr["be"][js_key] - be[py_key]) <= 1.0
            failures += not ok
            print(f"{'PASS' if ok else 'FAIL'} {label} breakeven vs {js_key}: "
                  f"JS={jr['be'][js_key]:,.0f} PY={be[py_key]:,.0f}")

    # Anchor: JS Pi-example must also match the published example_output.md numbers.
    ex = js_results[0]
    for key, (npv, eac) in EXPECTED_EXAMPLE.items():
        ok = abs(ex["res"][key][0] - npv) <= 1 and abs(ex["res"][key][1] - eac) <= 1
        failures += not ok
        print(f"{'PASS' if ok else 'FAIL'} anchor example_output.md {key}: "
              f"JS NPV={ex['res'][key][0]:,.0f} EAC={ex['res'][key][1]:,.0f} (doc {npv:,}/{eac:,})")
    for key, want in EXPECTED_BE.items():
        ok = abs(ex["be"][key] - want) <= 1
        failures += not ok
        print(f"{'PASS' if ok else 'FAIL'} anchor breakeven {key}: JS={ex['be'][key]:,.0f} (doc {want:,})")

    # Hygiene: no external resources, no keys.
    for bad in ("http://", "https://cdn", "api_key", "apikey", "sk-"):
        if bad in html:
            failures += 1
            print(f"FAIL hygiene: found {bad!r} in index.html")
    print("PASS hygiene: single-file, no external deps / keys" if failures == 0 else "")
    print(f"\n{'ALL CHECKS PASSED' if failures == 0 else str(failures) + ' FAILURES'} "
          f"({len(CASES)} scenarios × NPV/EAC/breakeven + anchors)")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
