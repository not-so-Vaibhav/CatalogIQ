"""Verify that notebooks/CatalogIQ_Colab.ipynb runs top-to-bottom without error."""

import json
import re
from pathlib import Path

NOTEBOOK_PATH = Path(__file__).resolve().parent.parent / "notebooks" / "CatalogIQ_Colab.ipynb"

with open(NOTEBOOK_PATH, "r", encoding="utf-8") as f:
    nb = json.load(f)

global_ns = {"__name__": "__main__"}

code_cells = [c for c in nb["cells"] if c["cell_type"] == "code"]
print(f"Executing {len(code_cells)} code cells sequentially...")

for idx, cell in enumerate(code_cells, 1):
    source = "".join(cell["source"])
    # Strip ipython magic commands (!pip, !unzip) for local execution test
    clean_lines = []
    for line in source.split("\n"):
        if line.strip().startswith("!") or line.strip().startswith("%"):
            clean_lines.append(f"# {line}")
        else:
            clean_lines.append(line)
    clean_source = "\n".join(clean_lines)

    print(f"\n--- Running Cell {idx}/{len(code_cells)} ---")
    try:
        exec(clean_source, global_ns)
        print(f"Cell {idx} passed.")
    except Exception as e:
        print(f"❌ Cell {idx} failed with error: {e}")
        raise e

print("\n🎉 ALL NOTEBOOK CELLS EXECUTED CLEANLY TOP TO BOTTOM!")
