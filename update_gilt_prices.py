"""Fetch current UK conventional gilt prices and save them to data/gilt_prices.json.

Run:  nix develop -c python update_gilt_prices.py [--rebuild]
      --rebuild also regenerates and re-executes gilts.ipynb with the new prices.

Source: https://www.dividenddata.co.uk/uk-gilts-prices-yields.py (clean prices, end of day).
The site's own after-tax yields are saved too, as an independent cross-check.
Standard library only, so it runs anywhere.
"""
import json
import subprocess
import sys
import urllib.request
from datetime import date, datetime
from html.parser import HTMLParser
from pathlib import Path

URL = "https://www.dividenddata.co.uk/uk-gilts-prices-yields.py"
OUT = Path(__file__).parent / "data" / "gilt_prices.json"


class GiltTable(HTMLParser):
    """Collects <tr data-rowid=...> rows: cell text plus data-* attributes of each <td>."""

    def __init__(self):
        super().__init__()
        self.rows, self.row, self.cell, self.updated, self._in_updated = [], None, None, None, False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "tr" and "data-rowid" in a:
            self.row = []
        elif tag == "td" and self.row is not None:
            self.cell = {"text": "", "attrs": a}
        elif tag == "span" and "update-by" in (a.get("class") or ""):
            self._in_updated = True

    def handle_endtag(self, tag):
        if tag == "td" and self.cell is not None:
            self.row.append(self.cell)
            self.cell = None
        elif tag == "tr" and self.row is not None:
            self.rows.append(self.row)
            self.row = None
        elif tag == "span":
            self._in_updated = False

    def handle_data(self, data):
        if self.cell is not None:
            self.cell["text"] += data
        if self._in_updated and "updated" in data.lower():
            self.updated = data.split(":", 1)[1].strip()


def pct(s):
    return float(s.strip().rstrip("%"))


def fetch():
    req = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0 (gilt-price-updater)"})
    with urllib.request.urlopen(req, timeout=30) as r:
        html = r.read().decode("utf-8", errors="replace")
    parser = GiltTable()
    parser.feed(html)

    gilts = []
    for row in parser.rows:
        if len(row) < 8:
            continue
        ticker, name = row[0]["text"].strip(), row[1]["text"].strip()
        if "index" in name.lower():          # conventional gilts only
            continue
        ytm_attrs = row[7]["attrs"]
        gilts.append({
            "ticker": ticker,
            "name": name,
            "coupon": pct(row[2]["text"]),
            "maturity": datetime.strptime(row[3]["text"].strip(), "%d-%b-%Y").date().isoformat(),
            "clean_price": float(row[5]["text"].replace("£", "").replace("\xa3", "").strip()),
            "gry": pct(row[7]["text"]),
            # site's own after-tax YTMs ("2" = rates from April 2027), for cross-checking
            "site_after_tax": {k[5:]: pct(v) for k, v in ytm_attrs.items() if k.startswith("data-") and v},
        })
    if not gilts:
        sys.exit("No gilts parsed: the page layout may have changed.")

    price_date = (datetime.strptime(parser.updated, "%d %b %Y").date().isoformat()
                  if parser.updated else date.today().isoformat())
    return {"source": URL, "price_date": price_date,
            "fetched": datetime.now().isoformat(timespec="seconds"),
            "gilts": sorted(gilts, key=lambda g: g["maturity"])}


def main():
    data = fetch()
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(data, indent=1) + "\n")
    print(f"Saved {len(data['gilts'])} conventional gilts, prices as of {data['price_date']} -> {OUT}")
    if "--rebuild" in sys.argv:
        here = Path(__file__).parent
        subprocess.run([sys.executable, "build_gilts.py"], cwd=here, check=True)
        subprocess.run(["jupyter-nbconvert", "--to", "notebook", "--execute", "--inplace",
                        "--ExecutePreprocessor.kernel_name=python3", "gilts.ipynb"], cwd=here, check=True)


if __name__ == "__main__":
    main()
