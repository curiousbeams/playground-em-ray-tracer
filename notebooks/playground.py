"""Plotting and widget helpers shared by the playground notebooks.

Only presentation lives here. Every em-ray-tracer call is made in the notebooks themselves,
so what the package does can be read there without opening this file.
"""

import os
from pathlib import Path

import ipywidgets
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Ellipse, Rectangle

# One width for every widget, matched to the site theme's content column, with every panel and
# control derived from it so the layout stays consistent if the theme changes.
WIDTH = 615
DPI = 72

# The pages are mostly read dark and the figures are transparent, so the page shows through.
INK = "#d6d6d1"  # text
INK_2 = "#8f8f8a"  # axes, ticks and guides
FAINT = "#4d4d4a"  # grids and outlines that should recede

# The lab's ordered categorical colours, as in the em-widgets kit: the beam green, the accent
# blue, an orange and a violet. The orange is stepped into the dark-mode lightness band.
# Checked as a set against a dark surface: every pair clears the normal-vision floor, but green
# and orange are close for deuteranopes (Delta E 6.3), so wherever the two meet they also
# differ by panel, line style or label.
BEAM = "#00b863"
BLUE = "#04a1cd"
ORANGE = "#e57d33"
VIOLET = "#7b52d3"
SERIES = (BEAM, BLUE, ORANGE, VIOLET)

STYLE = {"description_width": "initial"}
FIGURES = Path(__file__).resolve().parent.parent / "figures"


def style() -> None:
    """Transparent figures with light ink, and the series colours in their fixed order."""
    plt.rcParams.update(
        {
            "figure.facecolor": "none",
            "axes.facecolor": "none",
            "savefig.facecolor": "none",
            "savefig.transparent": True,
            "font.size": 9,
            "axes.titlesize": 9,
            "axes.labelsize": 9,
            "legend.fontsize": 8,
            "legend.frameon": False,
            "text.color": INK,
            "axes.labelcolor": INK,
            "axes.edgecolor": INK_2,
            "xtick.color": INK_2,
            "ytick.color": INK_2,
            "xtick.labelcolor": INK,
            "ytick.labelcolor": INK,
            "grid.color": FAINT,
            "grid.linewidth": 0.6,
            "lines.linewidth": 1.0,
            "axes.prop_cycle": plt.cycler(color=SERIES),
        }
    )


def figure(height: int, width: int = WIDTH, **subplots):
    """A figure for an ipympl canvas, sized in pixels, with the canvas chrome hidden."""
    with plt.ioff():
        fig, axes = plt.subplots(figsize=(width / DPI, height / DPI), dpi=DPI, **subplots)
    canvas = fig.canvas
    canvas.header_visible = False
    canvas.footer_visible = False
    canvas.toolbar_visible = False
    canvas.resizable = False
    canvas.capture_scroll = False
    canvas.layout.width = f"{width}px"
    return fig, axes


def layout(width: int, height: int = 30) -> ipywidgets.Layout:
    return ipywidgets.Layout(width=f"{width}px", height=f"{height}px")


def slider(description, value, low, high, step, width=WIDTH // 2, label_width=None, fmt=".3g",
           continuous=True):
    """A float slider with its label beside it.

    Left to itself, each label takes the width its text needs and the track gets what is left,
    so sliders in one group end up with tracks of different lengths. ``label_width`` fixes the
    label's width in pixels, so that a group lines up.
    """
    style = STYLE if label_width is None else {"description_width": f"{label_width}px"}
    return ipywidgets.FloatSlider(
        value=value,
        min=low,
        max=high,
        step=step,
        description=description,
        readout_format=fmt,
        continuous_update=continuous,
        style=style,
        layout=layout(width),
    )


def toggles(options, value, width=WIDTH, description=""):
    """A row of toggle buttons that share ``width`` between them."""
    return ipywidgets.ToggleButtons(
        options=options,
        value=value,
        description=description,
        style={"button_width": f"{width // len(options) - 6}px", **STYLE},
        layout=ipywidgets.Layout(width=f"{width}px"),
    )


def readout(width: int = WIDTH) -> ipywidgets.HTML:
    """A line of text under a figure, for numbers the figure doesn't show."""
    return ipywidgets.HTML(layout=ipywidgets.Layout(width=f"{width}px"))


def stack(*rows, width: int = WIDTH) -> ipywidgets.VBox:
    """The widget the page embeds: rows of controls, then the figure, centred."""
    return ipywidgets.VBox(
        list(rows), layout=ipywidgets.Layout(align_items="center", width=f"{width + 10}px")
    )


def save_placeholder(fig, name: str) -> None:
    """Write the widget's opening figure as the page's static placeholder.

    Only when ``PLAYGROUND_PLACEHOLDERS`` is set (``scripts/make_placeholders.py``), so that
    running a notebook never touches the site's figures by accident.
    """
    if os.environ.get("PLAYGROUND_PLACEHOLDERS"):
        fig.savefig(FIGURES / f"{name}_placeholder.png", dpi=2 * DPI, transparent=True)


# --- column drawings, z pointing down as in a microscope -----------------------------------


def draw_lens(ax, z, half_width, height, label=None, color=INK_2, label_x=None):
    """A lens as a flat ellipse across the column, named at its right."""
    ax.add_patch(
        Ellipse((0, z), 2 * half_width, height, facecolor="none", edgecolor=color, lw=1.2)
    )
    if label:
        ax.annotate(
            label, (label_x if label_x is not None else half_width, z), xytext=(4, 0),
            textcoords="offset points", ha="left", va="center", fontsize=8, color=INK,
            annotation_clip=False,
        )


def draw_aperture(ax, z, radius, extent, label=None, thickness=None):
    """An aperture as two plates leaving a hole of ``radius``."""
    thickness = thickness if thickness is not None else 0.004 * (ax.get_ylim()[0] or 1)
    for x0 in (-extent, radius):
        ax.add_patch(
            Rectangle((x0, z - thickness / 2), extent - radius, thickness, color=INK_2, lw=0)
        )
    if label:
        ax.annotate(
            label, (extent, z), xytext=(4, 0), textcoords="offset points", ha="left",
            va="center", fontsize=8, color=INK, annotation_clip=False,
        )


def draw_plane(ax, z, extent, label=None, style="-", color=INK_2, lw=2.0):
    """A specimen, detector or recording plane as a bar across the column."""
    ax.plot([-extent, extent], [z, z], style, color=color, lw=lw, solid_capstyle="butt")
    if label:
        ax.annotate(
            label, (extent, z), xytext=(4, 0), textcoords="offset points", ha="left",
            va="center", fontsize=8, color=INK, annotation_clip=False,
        )


def ray_segments(z, x, alive):
    """Rays as polylines that stop where they die, with the first dead sample kept so a ray
    visibly ends on the plate that stopped it. ``z`` (K,), ``x`` and ``alive`` (K, N)."""
    was_alive = np.vstack([alive[:1], alive[:-1]])
    return np.where(was_alive, x, np.nan)


def code(source: str, width: int = WIDTH) -> ipywidgets.HTML:
    """A block of Python, highlighted for a dark page."""
    from pygments import highlight
    from pygments.formatters import HtmlFormatter
    from pygments.lexers import PythonLexer

    body = highlight(source, PythonLexer(), HtmlFormatter(noclasses=True, style="monokai"))
    return ipywidgets.HTML(
        f'<div style="font-size:11px; line-height:1.35">{body}</div>',
        layout=ipywidgets.Layout(width=f"{width}px"),
    )
