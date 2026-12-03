"""Generates analysis.ipynb from the cells below. Run: nix develop -c python build_notebook.py"""
import nbformat as nbf

md, code = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell
cells = []

cells.append(md("""# When does a savings account beat Premium Bonds?

Premium Bond prizes are **tax-free**; savings interest is **taxable**. So the question
*"at what interest rate should I move money out of Premium Bonds?"* depends on your tax band,
how much you hold, and whether you'd judge Premium Bonds by their **average** return or by what a
**typical** holder actually wins.

This notebook works out the break-even gross interest rate (the AER a taxable account must pay
to match Premium Bonds after tax), for each UK tax band and holding size, including:

* the **exact distribution** of Premium Bond winnings (not a Monte Carlo estimate), from the NS&I prize table;
* the **Personal Savings Allowance** (interest below it is tax-free);
* the **one-month wait** before newly bought bonds enter a draw, which is a cost of moving *back* in later.

All inputs are in the next cell. Change them and re-run.

> Not financial advice. Rates, prize tables and tax rules change. Check current figures before acting."""))

cells.append(code('''from math import exp, lgamma, log
import matplotlib.pyplot as plt

# --- NS&I prize table, November 2026 draw (prize fund rate 4.35%) -------------------------
# Source: https://www.nsandi.com/about-us/press-releases/2026/november-premium-bonds-two-millionaires-outer-london-and-shropshire
PRIZES = {1_000_000: 2, 100_000: 96, 50_000: 192, 25_000: 385, 10_000: 962, 5_000: 1_922,
          1_000: 20_020, 500: 60_060, 100: 2_381_417, 50: 2_381_417, 25: 1_728_702}
ELIGIBLE_BONDS = 138_078_654_170
MAX_HOLDING = 50_000

# --- Tax on savings interest (England, Wales & NI) ----------------------------------------
# 2026/27 rates, and the rates announced for 6 April 2027 (Budget 2025 + Budget 2026, +4pp).
# Source: https://taxscape.deloitte.com/measures-budget-2026/savings-and-property-income-tax-rate-increases.aspx
BANDS = {            # band: (rate 2026/27, rate from Apr 2027, Personal Savings Allowance)
    "Basic rate":      (0.20, 0.24, 1_000),
    "Higher rate":     (0.40, 0.44,   500),
    "Additional rate": (0.45, 0.49,     0),
}
TAX_YEAR = 1         # 0 = 2026/27 rates, 1 = rates from April 2027

BEST_EASY_ACCESS = 0.044   # roughly the top of the easy-access market, Nov 2026 (Which?)

# Chart colours: validated default categorical palette, slots 1-3 in fixed order
COLOURS = {"Basic rate": "#257de0", "Higher rate": "#f47230", "Additional rate": "#00b894"}
plt.rcParams.update({"figure.dpi": 130, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.color": "#e6e6e6", "grid.linewidth": 0.8,
                     "axes.edgecolor": "#9c9c9c", "font.size": 10})'''))

cells.append(md("""## 1. What Premium Bonds actually pay

Each £1 bond has the same chance in each monthly draw. With a holding of *H* bonds, the number of
prizes of value *v* won in a year is Poisson with mean 12·*H*·*N<sub>v</sub>*/*B*. Every prize is a
multiple of £25, so the distribution of total winnings can be computed **exactly** by convolving
those Poisson distributions on a £25 grid.

The headline *prize fund rate* is the **mean**. Rare big prizes pull the mean up, so the **median**
(what a typical holder gets) is lower, and the gap shrinks as the holding grows."""))

cells.append(code('''UNIT = 25
MEAN_RATE = 12 * sum(v * n for v, n in PRIZES.items()) / ELIGIBLE_BONDS


def winnings_pmf(holding, draws=12, cap_rate=0.15):
    """Exact P(total winnings = k * £25) for k up to cap_rate * holding (Poisson model)."""
    top = int(holding * cap_rate // UNIT)
    pmf = [1.0] + [0.0] * top
    for value, count in PRIZES.items():
        step, lam = value // UNIT, draws * holding * count / ELIGIBLE_BONDS
        kmax = top // step
        pk = [exp(-lam + k * log(lam) - lgamma(k + 1)) for k in range(kmax + 1)]
        pmf = [sum(pmf[w - k * step] * pk[k] for k in range(min(kmax, w // step) + 1))
               for w in range(top + 1)]
    return pmf


def quantile_rate(holding, q, draws=12):
    total = 0.0
    for k, p in enumerate(winnings_pmf(holding, draws)):
        total += p
        if total >= q:
            return k * UNIT / holding * 12 / draws
    return float("nan")


HOLDINGS = [1_000, 2_000, 5_000, 10_000, 15_000, 20_000, 30_000, 40_000, 50_000]
typical = {h: quantile_rate(h, 0.5) for h in HOLDINGS}
print(f"Prize fund rate (mean): {MEAN_RATE:.2%}\\n")
print(f"{'Holding':>9} {'Unlucky (p10)':>14} {'Typical (median)':>17} {'Lucky (p90)':>12}")
for h in HOLDINGS:
    print(f"£{h:>8,} {quantile_rate(h, .1):>14.2%} {typical[h]:>17.2%} {quantile_rate(h, .9):>12.2%}")'''))

cells.append(code('''fig, ax = plt.subplots(figsize=(7.5, 3.8))
xs = [h / 1000 for h in HOLDINGS]
p10 = [quantile_rate(h, .1) * 100 for h in HOLDINGS]
p90 = [quantile_rate(h, .9) * 100 for h in HOLDINGS]
ax.fill_between(xs, p10, p90, color="#b6d5f8", lw=0, label="80% of years fall in this band")
ax.plot(xs, [typical[h] * 100 for h in HOLDINGS], color="#257de0", lw=2, marker="o", ms=5,
        label="Typical year (median)")
ax.axhline(MEAN_RATE * 100, color="#6e6e6e", lw=1.2, ls="--")
ax.annotate(f"Average (prize fund rate) {MEAN_RATE:.2%}", (xs[-1], MEAN_RATE * 100),
            textcoords="offset points", xytext=(0, 6), ha="right", color="#4a4a4a")
ax.set_xlabel("Amount held in Premium Bonds (£ thousands)")
ax.set_ylabel("Return over one year (%)")
ax.set_title("Premium Bonds: what a year actually pays, by holding size", loc="left", fontsize=11)
ax.set_ylim(0, None)
ax.legend(frameon=False, loc="lower right")
fig.tight_layout()
fig.savefig("figures/pb_returns.png", bbox_inches="tight")
plt.show()'''))

cells.append(md("""## 2. The break-even interest rate

A taxable account paying gross rate *r* on balance *B* leaves you

  net = *r*·*B* − *t*·max(0, *r*·*B* − PSA)

where *t* is your marginal tax rate on savings and PSA your Personal Savings Allowance (assuming
it isn't already used up by other interest). Setting that equal to the Premium Bond return *p*·*B*
and solving for *r* gives the break-even AER:

* if *p*·*B* ≤ PSA: *r* = *p* (no tax either way, so equal rates break even);
* otherwise: *r* = (*p*·*B* − *t*·PSA) / ((1 − *t*)·*B*).

**Above this rate the savings account wins; below it, stay in Premium Bonds.**"""))

cells.append(code('''def breakeven(pb_rate, holding, tax, psa):
    pb_gbp = pb_rate * holding
    if pb_gbp <= psa:
        return pb_rate
    return (pb_gbp - tax * psa) / ((1 - tax) * holding)


year_label = ["2026/27", "from April 2027"][TAX_YEAR]
print(f"Break-even AER for a taxable account, {year_label} tax rates\\n")
print(f"{'Holding':>9}" + "".join(f"{b:>28}" for b in BANDS))
print(f"{'':>9}" + "".join(f"{'typical':>14}{'average':>14}" for _ in BANDS))
for h in HOLDINGS:
    row = f"£{h:>8,}"
    for band, rates in BANDS.items():
        t, psa = rates[TAX_YEAR], rates[2]
        row += f"{breakeven(typical[h], h, t, psa):>14.2%}{breakeven(MEAN_RATE, h, t, psa):>14.2%}"
    print(row)'''))

cells.append(code('''fig, ax = plt.subplots(figsize=(7.5, 4.2))
for band, rates in BANDS.items():
    t, psa = rates[TAX_YEAR], rates[2]
    ys = [breakeven(typical[h], h, t, psa) * 100 for h in HOLDINGS]
    ax.plot(xs, ys, color=COLOURS[band], lw=2, marker="o", ms=5, label=f"{band} ({t:.0%})")
    ax.annotate(f"{ys[-1]:.1f}%", (xs[-1], ys[-1]), textcoords="offset points",
                xytext=(6, -3), color="#2b2b2b")
ax.axhline(BEST_EASY_ACCESS * 100, color="#6e6e6e", lw=1.2, ls="--")
ax.annotate(f"Best easy-access, Nov 2026 (~{BEST_EASY_ACCESS:.1%})",
            (48, BEST_EASY_ACCESS * 100), textcoords="offset points", xytext=(0, 5), ha="right", color="#4a4a4a")
ax.set_xlabel("Amount held in Premium Bonds (£ thousands)")
ax.set_ylabel("Break-even savings rate, AER (%)")
ax.set_title(f"Savings rate needed to beat a typical Premium Bonds year ({year_label} tax)",
             loc="left", fontsize=11)
ax.set_xlim(0, 56)
ax.set_ylim(0, None)
ax.legend(frameon=False, loc="lower right")
fig.tight_layout()
fig.savefig("figures/breakeven.png", bbox_inches="tight")
plt.show()'''))

cells.append(md("""Reading the chart: points **above** a line are rates at which the savings account wins.

* **Small holdings** (roughly under £10k for higher-rate payers) are mostly sheltered by the PSA,
  so the break-even is close to the Premium Bonds rate itself, and the typical Premium Bonds
  return is low because prizes are lumpy.
* **Larger holdings** outgrow the PSA, so tax takes its share of the interest. An additional-rate
  taxpayer needs about **7–8.5%** to match Premium Bonds. No easy-access account pays that."""))

cells.append(md("""## 3. Moving out and back again

Cashing in Premium Bonds costs nothing. Buying back in later does: new bonds sit out one full
calendar month before entering a draw (buy any time in December, first draw in February). If you
leave for *M* months and then return, the savings account has to earn *M* + 1 months' worth of
Premium Bond returns in *M* months:

  break-even (round trip of *M* months) = break-even × (1 + 1/*M*)

That isn't exact when the PSA applies, so the cell below solves it directly."""))

cells.append(code('''def breakeven_round_trip(pb_rate, holding, tax, psa, months):
    """Gross rate r so that M months of after-tax interest = (M+1) months of PB return."""
    target = pb_rate * holding * (months + 1) / 12          # £ the savings account must net
    psa_part = psa * months / 12                              # pro-rata allowance for the stint
    gross_needed = target if target <= psa_part else (target - tax * psa_part) / (1 - tax)
    return gross_needed / holding * 12 / months


H = 30_000
print(f"Break-even AER on £{H:,} (typical Premium Bonds year, {year_label} tax)\\n")
print(f"{'Leave for':>12}" + "".join(f"{b:>18}" for b in BANDS))
for m in (3, 6, 12, 24):
    row = f"{m:>9} mo "
    for band, rates in BANDS.items():
        row += f"{breakeven_round_trip(typical[H], H, rates[TAX_YEAR], rates[2], m):>18.2%}"
    print(row)
row = f"{'for good':>12}"
for band, rates in BANDS.items():
    row += f"{breakeven(typical[H], H, rates[TAX_YEAR], rates[2]):>18.2%}"
print(row)'''))

cells.append(md("""## 4. Rule of thumb

> **Move money out of Premium Bonds only if a savings account pays more than
> *(Premium Bonds rate) ÷ (1 − your tax rate on savings)*, plus a bit extra if you might come back.**

The cell below gives the figures for £30k. The exact figures depend on holding size and the
PSA, as computed in section 2. For basic-rate payers
with modest savings the PSA means ordinary accounts often win; for higher and additional-rate
payers with more than a few thousand pounds, Premium Bonds are very hard to beat with taxable
interest. The other tax-efficient option at those bands is short, low-coupon gilts, whose return
is mostly a capital gain that is free of CGT."""))

cells.append(code('''print(f"£{H:,} held, {year_label} tax: savings rate needed to beat Premium Bonds\\n")
print(f"{'Tax band':<26}{'average luck':>14}{'typical luck':>14}{'naive p/(1-t)':>15}")
for band, rates in BANDS.items():
    t, psa = rates[TAX_YEAR], rates[2]
    print(f"{band + f' ({t:.0%})':<26}{breakeven(MEAN_RATE, H, t, psa):>14.2%}"
          f"{breakeven(typical[H], H, t, psa):>14.2%}{MEAN_RATE / (1 - t):>15.2%}")'''))

nb = nbf.v4.new_notebook(cells=cells, metadata={
    "kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"},
    "language_info": {"name": "python"}})
nbf.write(nb, "analysis.ipynb")
print("wrote analysis.ipynb")
