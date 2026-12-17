"""Run every widget notebook, keep its widget output, and regenerate the static placeholders.

usage: uv run python scripts/make_placeholders.py [NAME ...]

Runs each notebook in notebooks/ (or only the ones named, without .ipynb) from top to bottom
with PLAYGROUND_PLACEHOLDERS set, so that ``playground.save_placeholder`` writes the widget's
opening figure to figures/<label>_placeholder.png. The thumbnail is a copy of the field-lens
widget's placeholder, whose landscape shape suits a card.

Each notebook is then saved with one output only: the widget view of the cell labelled
``app:<name>``. A page's ``:::{figure} #app:<name>`` embeds that output, and MyST shows the
placeholder in its place until compute is started; with no output there is nothing to embed,
and the page shows nothing. Every other output, and the widget state, is dropped.
"""

import os
import shutil
import sys
import time
from pathlib import Path

import nbformat
from nbclient import NotebookClient

ROOT = Path(__file__).resolve().parent.parent
NOTEBOOKS = ROOT / "notebooks"
FIGURES = ROOT / "figures"

os.environ["PLAYGROUND_PLACEHOLDERS"] = "1"  # the kernels inherit it
os.environ.pop("MPLBACKEND", None)  # let %matplotlib widget choose the backend

names = sys.argv[1:] or sorted(p.stem for p in NOTEBOOKS.glob("[0-9]*.ipynb"))
for name in names:
    start = time.perf_counter()
    path = NOTEBOOKS / f"{name}.ipynb"
    notebook = nbformat.read(path, as_version=4)
    client = NotebookClient(
        notebook, timeout=600, kernel_name="python3",
        resources={"metadata": {"path": str(NOTEBOOKS)}},
    )
    client.execute()

    apps = 0
    for cell in notebook.cells:
        if cell.cell_type != "code":
            continue
        if "#| label: app:" in cell.source:
            cell.outputs = [o for o in cell.outputs if o.output_type == "execute_result"]
            apps += len(cell.outputs)
        else:
            cell.outputs = []
            cell.execution_count = None
    notebook.metadata.pop("widgets", None)
    if apps != 1:
        raise RuntimeError(f"{name}: expected one widget output from the app cell, got {apps}")
    nbformat.write(notebook, path)
    print(f"{name}: {time.perf_counter() - start:.1f} s")

shutil.copyfile(FIGURES / "field_lenses_placeholder.png", FIGURES / "thumbnail.png")
