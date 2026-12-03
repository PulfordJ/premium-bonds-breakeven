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

cells.append(code('''from datetime import date
import matplotlib.pyplot as plt

PRICE_DATE = date(2026, 11, 30)
SETTLE = date(2026, 12, 1)
TAX_CHANGE = date(2027, 4, 6)   # savings rates rise by 4pp (Budget 2025 + Budget 2026, announced)

# Clean prices and quoted gross redemption yields, 30 Nov 2026
# Source: https://www.dividenddata.co.uk/uk-gilts-prices-yields.py
GILTS = [  # ticker, coupon %, maturity, clean price, quoted GRY %
    ("TG27", 1.25,  date(2027, 7, 22),  98.05, 4.351),
    ("TN28", 0.125, date(2028, 1, 31),  95.65, 3.972),
    ("TG28", 1.625, date(2028, 10, 22), 94.46, 4.718),
    ("TG29", 0.5,   date(2029, 1, 31),  91.53, 4.651),
    ("TR29", 0.875, date(2029, 10, 22), 89.60, 4.766),
    ("TG30", 0.375, date(2030, 10, 22), 84.69, 4.727),
    ("TR27", 4.25,  date(2027, 12, 7),  99.66, 4.594),   # high coupon, for contrast
]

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
    return date(d.year + y, mo + 1, d.day)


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
          + "".join(f"{row[b]:>15.2%}" for b in BANDS) + f"{-md_ / 100:>11.1%}")'''))

cells.append(md("""**Rates +1pp** is the approximate price fall if gilt yields rise by one percentage point,
which is what you'd lose if you had to sell early after such a rise (modified duration). It doesn't
matter if you hold to maturity.

The high-coupon **TR27** shows why the coupon matters: its gross yield is similar to the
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
ax.set_title("Short gilts: after-tax yield by tax band (prices 30 Nov 2026)", loc="left", fontsize=11)
ax.set_ylim(2, 5.2)
ax.legend(frameon=False, loc="lower left", ncols=3)
fig.tight_layout()
fig.savefig("figures/gilts_after_tax.png", bbox_inches="tight")
plt.show()'''))

cells.append(md("""## Head to head

The cell below takes the best short gilts and puts them beside Premium Bonds and a taxable
easy-access account for each band. **Real** means after tax and after inflation (CPI)."""))

cells.append(code('''def real(r):
    return (1 + r) / (1 + CPI) - 1


PICKS = ["TN28", "TG29"]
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
  TN28 (Jan 2028) is the most cash-like; TG29 (Jan 2029) pays about half a point more for one more year.
* **Basic-rate taxpayers:** the tax saving is smaller, so the gap narrows. Under the PSA,
  savings interest may be tax-free anyway.
* **Low-coupon gilts trade at a premium.** TN28's gross yield is below its neighbours because
  other high-rate taxpayers want it too. After tax it still comes out level with or ahead of them.
* **Practicalities:** you need a general investment account, and percentage-based platform fees
  come straight off the yield. Coupons must be declared to HMRC. Selling before maturity exposes
  you to price moves (see *Rates +1pp*)."""))

nb = nbf.v4.new_notebook(cells=cells, metadata={
    "kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"},
    "language_info": {"name": "python"}})
nbf.write(nb, "gilts.ipynb")
print("wrote gilts.ipynb")
