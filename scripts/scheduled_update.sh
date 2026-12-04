#!/usr/bin/env bash
# Fetch today's gilt prices, rebuild gilts.ipynb, and commit + push if prices changed.
# Meant for a scheduled job on a machine whose connection the price site accepts.
set -euo pipefail
export PATH="/nix/var/nix/profiles/default/bin:$HOME/.nix-profile/bin:$PATH"
cd "$(dirname "$0")/.."

# Under systemd, output goes to the journal; otherwise append to a log file.
if [ -z "${INVOCATION_ID:-}" ]; then
  log="${XDG_STATE_HOME:-$HOME/.local/state}/gilt-price-update.log"
  mkdir -p "$(dirname "$log")"
  exec >>"$log" 2>&1
fi
echo "=== $(date -Is)"

git pull --rebase --quiet
nix develop --command python update_gilt_prices.py --rebuild
nix develop --command python update_readme.py

# Ignore runs where only the fetch timestamp changed
if [ -z "$(git diff -U0 -- data/gilt_prices.json | grep -E '^[+-] ' | grep -v '"fetched"')" ]; then
  git checkout -- data/gilt_prices.json gilts.ipynb figures/gilts_after_tax.png README.md
  echo "No price changes."
  exit 0
fi

price_date=$(python3 -c 'import json; print(json.load(open("data/gilt_prices.json"))["price_date"])')
git add data/gilt_prices.json gilts.ipynb figures/gilts_after_tax.png README.md
git commit --quiet -m "chore: update gilt prices to ${price_date}"
git push --quiet
echo "Committed prices for ${price_date}."
