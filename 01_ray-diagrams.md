---
title: Ray Diagrams
short_title: Ray Diagrams
---

A ray diagram is the simplest model of an electron microscope.
Each lens is a thin lens that bends a ray by an angle proportional to its distance from the axis, each aperture is a hole in a plate, and between them the rays travel in straight lines.
It already answers the first questions one asks of a column: where the crossovers are, what the convergence angle at the specimen is, and how much of the beam an aperture lets through.

## Rays and Transfer Matrices

A batch of rays is a `Rays` object.
Its state holds, for every ray, the position $(x, y)$ and the slopes $(x', y') = (dx/dz, dy/dz)$ at the current $z$, plus the fractional energy deviation $\delta$.
To first order every thin element acts on that state as a matrix.
In one transverse direction, a drift of length $L$ followed by a thin lens of focal length $f$ is

:::{math}
:label: eq-transfer
\begin{pmatrix} x \\ x' \end{pmatrix}_\text{out}
= \begin{pmatrix} 1 & 0 \\ -1/f & 1 \end{pmatrix}
\begin{pmatrix} 1 & L \\ 0 & 1 \end{pmatrix}
\begin{pmatrix} x \\ x' \end{pmatrix}_\text{in}.
:::

The package stores these as $6 \times 6$ matrices acting on $(x, x', y, y', \delta, 1)$.
The constant 1 lets a deflector, which adds a fixed tilt, be a matrix too.
Drifts are not components: they are the gaps between component positions, so moving a lens changes the drifts on either side of it continuously, which matters once positions are optimized.

An aperture does not delete the rays it stops.
It marks them in a boolean `alive` mask that travels with the batch, so every tensor keeps one row per ray from the source to the end.
That keeps the trace a fixed-shape computation, and it lets later analyses pair the $i$-th ray going in with the $i$-th ray coming out.

The scanning microscope in the widget is built like this:

```{code} python
from em_ray_tracer import Aperture, OpticalSystem, Plane, Rays, RayTracer, ThinLens

system = OpticalSystem.from_components(
    ThinLens.from_focal_length(0.05, z=0.2, name="C1"),  # positions and focal lengths in m
    Aperture(radius=0.05, z=0.5, name="spray aperture"),
    ThinLens.from_focal_length(0.15, z=0.7, name="C2"),
    Aperture(radius=0.05, z=1.2, name="objective aperture"),
    ThinLens.from_focal_length(0.13, z=1.3, name="objective"),
    Plane(z=1.5, name="specimen"),
)
rays = Rays.from_fan(semiangle=0.15, num_rays=64)  # a fan in the x-z plane

trace = RayTracer.from_models(system, rays, z_end=1.5).trace(record=True)
trace.transmission("specimen")  # the fraction of the rays that reach the specimen
```

With no solver given, `RayTracer` uses the transfer matrices, and `record=True` keeps the state at every component for drawing.
The fan is far wider than a real beam, and the column is drawn at a scale where the rays can be told apart.

## Direct and Diffracted Beams

In a transmission microscope the specimen sends part of the beam on at the scattering angle.
The widget models this as a second trace through the same column with a `Deflector` at the specimen, which tilts the whole illumination by that angle.
Where the direct and diffracted beams cross the same point again is an image of the specimen.
Where each beam is focused to a point on its own is a diffraction plane, since every ray leaving the specimen at the same angle lands there together.
Changing the intermediate lens selects which of the two planes reaches the detector, which is the difference between imaging and diffraction.

## Interactive Widget

:::{figure} #app:ray_diagrams
:label: fig-ray-diagrams
:placeholder: ./figures/ray_diagrams_placeholder.png

A thin-lens electron column, with $z$ running down the page as in a microscope.
The source is the dot at the top, rays are drawn green until an aperture stops them, and dashed marks on the left label the crossovers.
In the S/TEM column the diffracted beam is drawn in blue below the specimen, and the planes where it rejoins the direct beam are labelled as images.
The sliders set each lens's focal length and each aperture's radius, and the line below the figure describes what the column is doing.
The columns, their positions and the slider ranges follow the [electron-column widget](https://curiousbeams.github.io/em-widgets/notebooks/electron-column.html) of our lab website, itself after the [EPFL LSME TEM ray diagrams](https://www.epfl.ch/labs/lsme/tem-ray-diagrams/) (© 2025 Duncan T.L. Alexander, CC-BY 4.0).

:::

Some things worth trying, in the following order:

1. **Weaken `C1`** in the SEM by raising its focal length.
   The first crossover moves down and the spray aperture stops fewer rays, so more current reaches the specimen.
   Every crossover below it moves too, so the probe is no longer focused on the specimen until `C2` or the `objective` is adjusted to match.
2. **Shrink the `objective aperture`.**
   The probe's semi-angle falls, and the readout counts the rays it stops.
   This is the trade between current and the aberrations of a large angle that the next pages make quantitative.
3. **Switch to `S/TEM`** and step through `TEM imaging`, `TEM diffraction` and `BF STEM`.
   Only three settings change between them.
   In imaging the two beams recombine on the detector, and in diffraction they land apart.
4. **Raise the `scattering` angle** in diffraction mode, and watch the diffracted spot move away from the direct one on the detector.
5. **In `BF STEM`, close the `objective aperture`** until it stops the diffracted beam, which leaves only the direct beam to form a bright-field signal.

### Observations

Every component in these diagrams is a matrix, so the whole column is a product of $2 \times 2$ blocks in each direction, and a trace takes a fraction of a millisecond.
That model has no notion of how a lens is made.
A real magnetic lens is a field that extends over millimetres, the rays rotate about the axis while they cross it, and its focusing strength depends on the ray's height beyond first order.
The following pages replace the thin lens with the field and follow those effects one at a time.
