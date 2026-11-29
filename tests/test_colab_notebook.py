"""Test that notebooks/CatalogIQ_Colab.ipynb executes cleanly top to bottom."""

import json
from pathlib import Path

import pytest

NOTEBOOK_PATH = Path(__file__).resolve().parent.parent / "notebooks" / "CatalogIQ_Colab.ipynb"


def test_colab_notebook_top_to_bottom():
    assert NOTEBOOK_PATH.exists(), f"Notebook not found at {NOTEBOOK_PATH}"

    with open(NOTEBOOK_PATH, "r", encoding="utf-8") as f:
        nb = json.load(f)

    global_ns = {"__name__": "__main__"}
    code_cells = [c for c in nb["cells"] if c["cell_type"] == "code"]
    assert len(code_cells) >= 10, f"Expected at least 10 code cells, got {len(code_cells)}"

    for idx, cell in enumerate(code_cells, 1):
        source = "".join(cell["source"])
        clean_lines = []
        for line in source.split("\n"):
            if line.strip().startswith("!") or line.strip().startswith("%"):
                clean_lines.append(f"# {line}")
            else:
                clean_lines.append(line)
        clean_source = "\n".join(clean_lines)

        try:
            exec(clean_source, global_ns)
        except Exception as e:
            pytest.fail(f"Cell {idx} in CatalogIQ_Colab.ipynb failed with error: {e}")
