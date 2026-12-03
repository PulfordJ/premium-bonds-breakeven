# Premium Bonds vs taxable savings: the break-even interest rate

**At what savings rate does it make sense to move money out of UK Premium Bonds?**

Premium Bond prizes are tax-free and savings interest isn't, so the answer depends on your tax band, the size of your holding, and whether you count on *average* luck or *typical* luck. This repo works it out exactly. The full analysis is in **[analysis.ipynb](analysis.ipynb)**, which GitHub renders with all outputs.

![Break-even savings rate by holding and tax band](figures/breakeven.png)

## Headline (£30k held, savings tax rates from April 2027)

| Tax band | Beat a *typical* Premium Bonds year | Beat the *average* (4.35% prize fund rate) |
|---|---|---|
| Basic (24%, £1,000 PSA) | 3.77% | 4.67% |
| Higher (44%, £500 PSA) | 5.24% | 6.46% |
| Additional (49%, no PSA) | 7.19% | 8.53% |

If you might buy back in later, you need a bit more, because new bonds wait a full calendar month before their first draw. For an additional-rate taxpayer on £30k, leaving for 6 months only pays above **8.4%**.

**Rule of thumb:** leave only if `savings AER > Premium Bonds rate ÷ (1 − your tax rate on savings)`, adjusted for your Personal Savings Allowance.

## What the typical holder actually wins

The prize fund rate is a mean that rare big prizes pull up. The median ("typical year") is lower, especially for small holdings:

![Premium Bonds return distribution by holding](figures/pb_returns.png)

## Method

* **Exact winnings distribution:** prize counts per draw are Poisson with mean *H·N<sub>v</sub>/B*. Every prize is a multiple of £25, so the yearly total is computed by exact convolution on a £25 grid, with no Monte Carlo noise. Prize table: NS&I, November 2026 draw.
* **Tax:** savings rates of 20/40/45% for 2026/27 and 24/44/49% from 6 April 2027 (Budget 2025 + Budget 2026, announced but not yet legislated), with the Personal Savings Allowance applied.
* **Round trips:** cashing in is free, but re-entry costs one month without draws.

Change the inputs in the first code cell (prize table, tax year, bands) and re-run.

## Run it

```bash
nix develop                      # Python + Jupyter + matplotlib
python build_notebook.py         # regenerate analysis.ipynb from source
jupyter-nbconvert --to notebook --execute --inplace analysis.ipynb
```

*Not financial advice. Rates, prize tables and tax rules change, so check current figures before acting.*

Sources: [NS&I November 2026 draw](https://www.nsandi.com/about-us/press-releases/2026/november-premium-bonds-two-millionaires-outer-london-and-shropshire) · [Deloitte: Budget 2026 savings tax rates](https://taxscape.deloitte.com/measures-budget-2026/savings-and-property-income-tax-rate-increases.aspx) · [Which?: best easy-access rates](https://www.which.co.uk/news/article/where-can-you-get-the-highest-interest-rate-on-your-savings-aonpP4Y2hOaW)
