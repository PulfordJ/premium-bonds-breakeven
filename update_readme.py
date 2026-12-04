"""Copy the summary table printed by gilts.ipynb into README.md.

Run after gilts.ipynb has been executed:  nix develop -c python update_readme.py
Standard library only.
"""
import json
import re
from pathlib import Path

HERE = Path(__file__).parent
START, END = "<!-- gilt-table:start -->", "<!-- gilt-table:end -->"


def main():
    cells = json.loads((HERE / "gilts.ipynb").read_text())["cells"]
    [cell] = [c for c in cells if "readme-table" in c["metadata"].get("tags", [])]
    table = "".join("".join(o["text"]) for o in cell["outputs"] if o.get("name") == "stdout").strip()
    if "|---|" not in table:
        raise SystemExit("No table in gilts.ipynb output: execute the notebook first.")

    readme = HERE / "README.md"
    new, n = re.subn(f"{START}.*?{END}", lambda _: f"{START}\n{table}\n{END}",
                     readme.read_text(), flags=re.S)
    if n != 1:
        raise SystemExit("README.md must contain exactly one pair of gilt-table markers.")
    readme.write_text(new)


if __name__ == "__main__":
    main()
