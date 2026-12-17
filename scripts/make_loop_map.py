"""Sample the magnetic field of a tilted, off-axis current loop on a 3D grid.

The "3D map" source on the field-sources page traces rays through this map with
``FieldLens.from_3D_samples``. Computing it takes a few seconds, so it is stored once in
``notebooks/data/loop_map.npz`` rather than recomputed every time the notebook starts.

The loop is a circle of radius 8 mm, carrying the current that gives 20 mT at its centre. Its
centre sits off the z axis by (1.0, -0.8) mm and its normal is tilted 20 degrees from z, so
the field has no rotational symmetry about the axis: there are transverse components on the
axis itself, and the field around the axis is a mix of multipoles with their own profiles.
The field is the Biot-Savart sum over 720 straight pieces of the wire, so it is an exact
vacuum field away from the wire, which stays more than 8 mm from every grid point.

The grid spans +-15 mm in x and y and +-60 mm in z, with 41 x 41 x 101 points, in the lens's
own coordinates (the lens centre at the origin). B is stored in float32, which is ample for an
interpolating spline.

Run from the site's root: uv run python scripts/make_loop_map.py
"""

import math
from pathlib import Path

import numpy as np

OUT = Path(__file__).resolve().parent.parent / "notebooks" / "data" / "loop_map.npz"

MU0 = 4e-7 * math.pi
RADIUS = 8e-3  # m
B_CENTRE = 0.02  # T, at the centre of the loop
CENTRE = np.array([1.0e-3, -0.8e-3, 0.0])  # m
TILT = math.radians(20.0)  # between the loop's normal and z, towards +x
PIECES = 720
CURRENT = 2 * RADIUS * B_CENTRE / MU0  # A, from B = mu0 I / (2 R) at the centre

HALF = (15e-3, 15e-3, 60e-3)  # m
SHAPE = (41, 41, 101)


def wire():
    """Midpoints and length vectors of the straight pieces, running counter-clockwise about
    the loop's normal."""
    normal = np.array([math.sin(TILT), 0.0, math.cos(TILT)])
    e1 = np.cross([0.0, 1.0, 0.0], normal)
    e1 /= np.linalg.norm(e1)
    e2 = np.cross(normal, e1)
    phi = (np.arange(PIECES) + 0.5) * 2 * math.pi / PIECES
    c, s = np.cos(phi)[:, None], np.sin(phi)[:, None]
    points = CENTRE + RADIUS * (c * e1 + s * e2)
    lengths = RADIUS * (2 * math.pi / PIECES) * (-s * e1 + c * e2)
    return points, lengths


def biot_savart(p, chunk=2000):
    """B [T] at the points p (M, 3)."""
    points, lengths = wire()
    out = np.empty_like(p)
    for i in range(0, len(p), chunk):
        d = p[i : i + chunk, None, :] - points[None]
        r3 = np.linalg.norm(d, axis=-1) ** 3
        out[i : i + chunk] = (np.cross(lengths[None], d) / r3[..., None]).sum(axis=1)
    return MU0 * CURRENT / (4 * math.pi) * out


def main():
    axes = [np.linspace(-h, h, n) for h, n in zip(HALF, SHAPE)]
    grid = np.stack(np.meshgrid(*axes, indexing="ij"), axis=-1).reshape(-1, 3)
    B = biot_savart(grid).reshape(*SHAPE, 3).astype(np.float32)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        OUT,
        B=B,
        origin=np.array([a[0] for a in axes]),
        spacing=np.array([a[1] - a[0] for a in axes]),
    )
    print(f"wrote {OUT} ({OUT.stat().st_size / 1e6:.1f} MB), |B| up to {np.abs(B).max() * 1e3:.0f} mT")


if __name__ == "__main__":
    main()
