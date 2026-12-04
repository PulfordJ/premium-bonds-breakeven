"""Generates gilts.ipynb. Run: nix develop -c python build_gilts.py"""
import nbformat as nbf

md, code = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell
cells = []

cells.append(md("""# Short low-coupon gilts vs Premium Bonds vs savings, after tax

For individuals, **gains on UK gilts are free of capital gains tax**; only the coupon is taxed as
savings income. A gilt with a tiny coupon that trades below £100 returns almost everything as a
tax-free rise to par at maturity, which makes it a tax-efficient home for cash for higher and
additional-rate taxpayers.

This notebook computes the **after-tax yield to maturity** of short-dated gilts for each tax band
and compares it with Premium Bonds and a taxable easy-access account.

**Assumptions**

* Buy on the price date and settle T+1, paying the dirty price (clean price + accrued interest).
* Hold to maturity. If you sell earlier you get the market price, which may be lower.
* Coupons are taxed at your savings rate for the tax year they're paid in. Under the Accrued Income
  Scheme, the accrued interest you pay on purchase is deducted from the first coupon's taxable amount.
* Tax is treated as paid on the coupon date (slightly conservative).
* The Personal Savings Allowance is assumed **already used** by other interest. If it isn't,
  small gilt coupons may be untaxed, which makes gilts look even better.
* Only gilts held **directly** get the CGT exemption. Gilt funds and ETFs don't.

> Not financial advice. Prices change daily; re-run with current prices before acting."""))

cells.append(code('''import json
from calendar import monthrange
from datetime import date, timedelta
import matplotlib.pyplot as plt

# Prices come from data/gilt_prices.json; refresh with: python update_gilt_prices.py --rebuild
PRICES = json.load(open("data/gilt_prices.json"))
PRICE_DATE = date.fromisoformat(PRICES["price_date"])
SETTLE = PRICE_DATE + timedelta(days=1)                 # T+1 settlement (next business day)
while SETTLE.weekday() >= 5:
    SETTLE += timedelta(days=1)
TAX_CHANGE = date(2027, 4, 6)   # savings rates rise by 4pp (Budget 2025 + Budget 2026, announced)

# Selection: low-coupon (<= 2%) gilts maturing between 1 month and 5 years out,
# plus the high-coupon (>= 4%) gilt maturing nearest to 1 year out, for contrast.
MAX_COUPON, MAX_YEARS = 2.0, 5
rows = [dict(g, maturity=date.fromisoformat(g["maturity"])) for g in PRICES["gilts"]]
low = [g for g in rows if g["coupon"] <= MAX_COUPON
       and SETTLE + timedelta(days=30) < g["maturity"] <= SETTLE + timedelta(days=365 * MAX_YEARS)]
high = [g for g in rows if g["coupon"] >= 4 and g["maturity"] > SETTLE + timedelta(days=30)]
contrast = min(high, key=lambda g: abs((g["maturity"] - SETTLE).days - 365)) if high else None
GILTS = [(g["ticker"], g["coupon"], g["maturity"], g["clean_price"], g["gry"]) for g in low]
if contrast:
    GILTS.append((contrast["ticker"], contrast["coupon"], contrast["maturity"],
                  contrast["clean_price"], contrast["gry"]))
CONTRAST = contrast["ticker"] if contrast else None
SITE_AFTER_TAX = {g["ticker"]: g["site_after_tax"] for g in rows}
print(f"Prices as of {PRICE_DATE:%d %b %Y} ({PRICES['source']}); settlement {SETTLE:%d %b %Y}")
print(f"{len(low)} low-coupon gilts selected" + (f", plus {CONTRAST} for contrast" if CONTRAST else ""))

BANDS = {  # band: (savings tax before 6 Apr 2027, after)
    "Basic rate": (0.20, 0.24),
    "Higher rate": (0.40, 0.44),
    "Additional rate": (0.45, 0.49),
}

PB_AVERAGE = 0.0435          # prize fund rate (tax-free)
PB_TYPICAL_30K = 0.0367      # median year on a £30k holding (see analysis.ipynb)
EASY_ACCESS = 0.044          # roughly the best easy-access AER, Nov 2026
CPI = 0.036                  # UK CPI, Oct 2026, for real (after-inflation) returns

COLOURS = {"Basic rate": "#257de0", "Higher rate": "#f47230", "Additional rate": "#00b894"}
plt.rcParams.update({"figure.dpi": 130, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.color": "#e6e6e6", "grid.linewidth": 0.8,
                     "axes.edgecolor": "#9c9c9c", "font.size": 10})'''))

cells.append(md("""## After-tax yield to maturity

Cash flows: pay the dirty price, receive half-yearly coupons (net of tax), and receive £100 at
maturity (tax-free). The after-tax yield is the annual IRR of those flows, comparable with an AER."""))

cells.append(code('''def add_months(d, m):
    y, mo = divmod(d.month - 1 + m, 12)
    y, mo = d.year + y, mo + 1
    return date(y, mo, min(d.day, monthrange(y, mo)[1]))


def coupon_dates(maturity):
    ds, d = [], maturity
    while d > SETTLE:
        ds.append(d)
        d = add_months(d, -6)
    return [d] + sorted(ds)      # previous coupon, then remaining coupons


def irr(flows):
    def npv(r):
        return sum(a / (1 + r) ** ((d - SETTLE).days / 365) for d, a in flows)
    lo, hi = -0.5, 0.5
    for _ in range(200):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if npv(mid) > 0 else (lo, mid)
    return mid


def gilt_yields(coupon, maturity, clean, tax_before, tax_after):
    ds = coupon_dates(maturity)
    half = coupon / 2
    accrued = half * (SETTLE - ds[0]).days / (ds[1] - ds[0]).days
    dirty = clean + accrued
    gross, net = [(SETTLE, -dirty)], [(SETTLE, -dirty)]
    for i, d in enumerate(ds[1:]):
        taxable = half - accrued if i == 0 else half
        rate = tax_before if d < TAX_CHANGE else tax_after
        cash = half + (100 if d == maturity else 0)
        gross.append((d, cash))
        net.append((d, cash - rate * taxable))
    g = irr(gross)
    pv = [((d - SETTLE).days / 365, a / (1 + g) ** ((d - SETTLE).days / 365)) for d, a in gross[1:]]
    mod_duration = sum(t * v for t, v in pv) / sum(v for _, v in pv) / (1 + g)
    return g, irr(net), mod_duration


results = {}
print(f"Prices as of {PRICE_DATE:%d %b %Y}; yields are annual (AER-comparable).\\n")
print(f"{'Gilt':<6}{'Coupon':>7}{'Matures':>12}{'Price':>8}{'Gross':>8}"
      + "".join(f"{b.split()[0] + ' net':>15}" for b in BANDS) + f"{'Rates +1pp':>12}")
for t, c, m, p, _ in GILTS:
    row = {}
    for band, (before, after) in BANDS.items():
        g, n, md_ = gilt_yields(c, m, p, before, after)
        row[band] = n
    results[t] = (g, row, md_)
    print(f"{t:<6}{c:>6.3g}%{m.strftime('%b %Y'):>12}{p:>8.2f}{g:>8.2%}"
          + "".join(f"{row[b]:>15.2%}" for b in BANDS) + f"{-md_ / 100:>11.1%}")

# Cross-check against the price source's own after-tax YTM (additional rate, 2027 rates)
diffs = [abs(results[t][1]["Additional rate"] * 100 - SITE_AFTER_TAX[t]["additional2"])
         for t, *_ in GILTS if "additional2" in SITE_AFTER_TAX.get(t, {})]
if diffs:
    print(f"\\nCross-check vs source's additional-rate after-tax YTM: max difference {max(diffs):.2f}pp "
          "(conventions differ slightly: half-yearly vs annual compounding, tax timing)")'''))

cells.append(md("""**Rates +1pp** is the approximate price fall if gilt yields rise by one percentage point,
which is what you'd lose if you had to sell early after such a rise (modified duration). It doesn't
matter if you hold to maturity.

The last, high-coupon gilt shows why the coupon matters: its gross yield is similar to the
low-coupon gilts, but for higher and additional-rate taxpayers most of its return is taxed."""))

cells.append(code('''tickers = [g[0] for g in GILTS]
fig, ax = plt.subplots(figsize=(7.5, 4.2))
offsets = {"Basic rate": -0.18, "Higher rate": 0, "Additional rate": 0.18}
for band in BANDS:
    xs = [i + offsets[band] for i in range(len(tickers))]
    ax.scatter(xs, [results[t][1][band] * 100 for t in tickers], s=42, color=COLOURS[band],
               edgecolor="white", linewidth=1.5, zorder=3, label=band)
ax.axhline(PB_AVERAGE * 100, color="#6e6e6e", lw=1.2, ls="--")
ax.annotate(f"Premium Bonds average {PB_AVERAGE:.2%}", (-0.4, PB_AVERAGE * 100),
            textcoords="offset points", xytext=(0, 5), ha="left", color="#4a4a4a")
ax.axhline(PB_TYPICAL_30K * 100, color="#9c9c9c", lw=1.2, ls=":")
ax.annotate(f"Premium Bonds typical year, £30k ({PB_TYPICAL_30K:.2%})", (-0.4, PB_TYPICAL_30K * 100),
            textcoords="offset points", xytext=(0, -13), ha="left", color="#4a4a4a")
labels = [f"{t}\\n{c:g}% {m:%b %y}" for t, c, m, _, _ in GILTS]
ax.set_xticks(range(len(tickers)), labels, fontsize=8.5)
ax.set_ylabel("After-tax yield to maturity (%)")
ax.set_title(f"Short gilts: after-tax yield by tax band (prices {PRICE_DATE:%d %b %Y})", loc="left", fontsize=11)
lowest = min(min(r[1].values()) for r in results.values())
ax.set_ylim(min(2, lowest * 100 - 0.5), max(5.2, max(max(r[1].values()) for r in results.values()) * 100 + 0.4))
ax.legend(frameon=False, loc="lower left", ncols=3)
fig.tight_layout()
fig.savefig("figures/gilts_after_tax.png", bbox_inches="tight")
plt.show()'''))

cells.append(md("""## Head to head

The cell below takes the best short gilts and puts them beside Premium Bonds and a taxable
easy-access account for each band. **Real** means after tax and after inflation (CPI)."""))

cells.append(code('''def real(r):
    return (1 + r) / (1 + CPI) - 1


# Picks: best additional-rate after-tax yield maturing within ~18 months (most cash-like),
# and within ~30 months (a little more yield for a little more time)
def best_within(days):
    pool = [t for t, c, m, *_ in GILTS if t != CONTRAST and (m - SETTLE).days <= days]
    return max(pool, key=lambda t: results[t][1]["Additional rate"]) if pool else None


PICKS = list(dict.fromkeys(t for t in (best_within(550), best_within(915)) if t))
print("Picks:", ", ".join(f"{t} (matures {dict((g[0], g[2]) for g in GILTS)[t]:%b %Y})" for t in PICKS), "\\n")
for band, (before, after) in BANDS.items():
    print(f"--- {band} ({before:.0%} now, {after:.0%} from Apr 2027; PSA assumed used) ---")
    rows = [(f"Easy-access {EASY_ACCESS:.1%} AER", EASY_ACCESS * (1 - after)),
            ("Premium Bonds, typical (£30k)", PB_TYPICAL_30K),
            ("Premium Bonds, average", PB_AVERAGE)]
    rows += [(f"Gilt {t}", results[t][1][band]) for t in PICKS]
    for name, r in rows:
        print(f"  {name:<32}{r:>7.2%} after tax   {real(r):>+6.2%} real   £{r * 30_000:>6,.0f}/yr on £30k")
    print()'''))

cells.append(md("""## Takeaways

* **Higher and additional-rate taxpayers:** short low-coupon gilts lock in roughly the Premium
  Bonds *average* return with no luck involved, and comfortably beat a taxable savings account.
  The shortest picks above are the most cash-like; slightly longer ones usually pay a bit more.
* **Basic-rate taxpayers:** the tax saving is smaller, so the gap narrows. Under the PSA,
  savings interest may be tax-free anyway.
* **Low-coupon gilts trade at a premium.** The very lowest coupons often have a lower gross yield
  than their neighbours because high-rate taxpayers want them too. Compare after-tax yields, not gross.
* **Practicalities:** you need a general investment account, and percentage-based platform fees
  come straight off the yield. Coupons must be declared to HMRC. Selling before maturity exposes
  you to price moves (see *Rates +1pp*)."""))

cells.append(md("""## README summary

`update_readme.py` copies the output of the cell below into `README.md`."""))

cells.append(code('''after = BANDS["Additional rate"][1]
lines = [f"Prices as of {PRICE_DATE.day} {PRICE_DATE:%b %Y}.", "",
         f"| On £30k, additional-rate ({after:.0%}) | After tax | After tax & inflation |",
         "|---|---|---|"]


def table_row(name, r, bold=False):
    y = f"{r:.2%}"
    infl = f"{real(r):+.1%}".replace("-", "\\u2212")
    lines.append(f"| {name} | {f'**{y}**' if bold else y} | {infl} |")


table_row(f"Easy-access savings at {EASY_ACCESS:.1%}", EASY_ACCESS * (1 - after))
table_row("Premium Bonds, typical year", PB_TYPICAL_30K)
table_row("Premium Bonds, average", PB_AVERAGE)
for t, c, m, *_ in GILTS:
    if t in PICKS:
        table_row(f"**{t}** {c:g}% Treasury {m.year}", results[t][1]["Additional rate"], bold=True)
print("\\n".join(lines))''', metadata={"tags": ["readme-table"]}))

nb = nbf.v4.new_notebook(cells=cells, metadata={
    "kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"},
    "language_info": {"name": "python"}})
nbf.write(nb, "gilts.ipynb")
print("wrote gilts.ipynb")
