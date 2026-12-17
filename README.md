# em-ray-tracer playground

An interactive tour of [em-ray-tracer](https://github.com/curiousbeams/em-ray-tracer), a
torch package for differentiable electron ray tracing, by Stijn Kempen and Georgios
Varnavides.

Ten pages, each with a short block of setup code and one Jupyter widget. They go from thin-lens
ray diagrams, through field lenses, Larmor rotation, non-paraxial tracing and aberration
fitting, to how the code takes in fields of every kind and adds overlapping ones, and finally
to gradient-based design and scaling on CPUs and GPUs.

## Running it

```bash
uv sync
uv run myst start
```

The widgets need a kernel. For live widgets locally, start a Jupyter server in this folder,

```bash
uv run jupyter lab --no-browser --IdentityProvider.token=playground \
  --ServerApp.allow_origin='http://localhost:3000'
```

and uncomment the `jupyter.server` block in `myst.yml` before `myst start`. Hosted on
Curvenote, the `Dockerfile` and `requirements.txt` build the kernel's image instead.

## Layout

- `00_index.md` to `09_scaling.md`: the pages.
- `notebooks/`: one notebook per widget, cell labelled `app:<name>` and embedded by the page
  with `:::{figure} #app:<name>`. `playground.py` holds the plotting and widget helpers only;
  every em-ray-tracer call is in the notebooks.
- `notebooks/data/`: `loop_map.npz`, the 3D field of a tilted current loop
  (`scripts/make_loop_map.py`), and `benchmarks.json`, the measured timings, memory and
  float32 precision that the scaling page plots.
- `figures/`: each widget's opening state as a static placeholder, and the thumbnail.
  `uv run python scripts/make_placeholders.py` regenerates them by running every notebook,
  and saves each notebook with the output of its `app:` cell, which the pages embed. Without
  that output a page shows neither the widget nor its placeholder, so rerun the script after
  editing a notebook.

## Dependencies

em-ray-tracer is installed from a commit tarball, pinned in `pyproject.toml` to `61e8d54`
on its `device-support` branch, which adds the device, float32 and checkpointing support the
scaling page uses. Bump the pin once that branch is merged. Torch comes from the CPU wheel
index, which keeps the image free of the CUDA libraries.

After changing `pyproject.toml`:

```bash
uv lock
uv export --no-dev --emit-index-url --output-file requirements.txt
```
