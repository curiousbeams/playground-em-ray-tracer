---
title: Where Fields Come From
short_title: Field Sources
---

The pages so far used Glaser's field, because it has a closed form to check against.
Real work starts from somewhere else: a profile written down by hand, an axial field exported from a finite-element model, a measurement, or a full three-dimensional map of a magnet that has no symmetry at all.
This page shows how em-ray-tracer takes in each of these, and why the solvers do not have to care which one they are given.

## One Interface

A solver needs to know very little about a field.
For a round lens, @eq-laplace needs only the axial profile and its derivatives up to the expansion order, $B, B', B'', B''', \dots$ at the $z$ of each step.
For a multipole lens, it needs the same for each multipole strength $b_n(z)$.
For a three-dimensional map, it needs the field itself at each ray's position.
Every field component provides exactly that through a common interface, and everything else, how the derivatives are obtained and what they cost, stays inside the component.

The five sources in the widget differ only in how they answer:

- **A closed form**, `RoundFieldLens.glaser`, returns its derivatives from formulas.
  It is the cheapest and the reference for the rest.
- **Your own function**, `RoundFieldLens.from_axial_analytical`, takes any function of $z$ written in torch, and obtains its derivatives by automatic differentiation.
  Nothing has to be derived by hand, at the cost of differentiating the function several times over at every step.
- **Samples**, from a field solver or a measurement, go through a `SampledAxialField`, which fits a B-spline to them and differentiates the spline.
  Either the spline passes through every sample (`interpolate=True`), or it is a regression spline that smooths over a window of samples.
- **A multipole lens**, `MultipoleFieldLens`, holds one strength profile per multipole order, normal and skew, here a skew quadrupole.
  Its field is expanded off the axis like a round lens's, with the multipole's own series.
- **A three-dimensional map**, `FieldLens.from_3D_samples`, takes $\mathbf{B}$ (or $\mathbf{E}$) on a regular grid, and interpolates it in three dimensions with B-splines.
  There is no expansion: the solver evaluates the map at every ray.

All four of the axial sources can be traced with the same solver and the same rays:

```{code} python
import torch

from em_ray_tracer import IntegratorParams, MultipoleFieldLens, ODESolver, OpticalSystem
from em_ray_tracer import Plane, Rays, RayTracer, RoundFieldLens
from em_ray_tracer.fields.sampled import SampledAxialField


def flat_top(z, B0=0.1, L=12e-3, d=2e-3):  # any torch function of z
    return B0 / 2 * (torch.tanh((z + L / 2) / d) - torch.tanh((z - L / 2) / d))


def b2(z):  # the strength of a skew quadrupole along z [T/m]
    return 0.64 * torch.exp(-((z / 3e-3) ** 2))


z_samples = torch.linspace(-0.04, 0.04, 50, dtype=torch.float64)  # relative to the lens
B_samples = 0.17 / (1 + (z_samples / 4e-3) ** 2)  # e.g. exported from a field solver

lenses = {
    "closed form": RoundFieldLens.glaser(B0=0.17, a=4e-3, z=0.06),
    "your function": RoundFieldLens.from_axial_analytical(
        flat_top, "magnetic", z=0.06, half_extent=0.04),
    "samples": RoundFieldLens(SampledAxialField(
        z_samples, B_samples, "magnetic", interpolate=True, order=7, grounded_check=False),
        z=0.06),
    "multipole": MultipoleFieldLens.from_axial_analytical(
        {2: (lambda z: 0 * z, b2)}, "magnetic", z=0.06, half_extent=0.015),
}
solver = ODESolver.nonparaxial(3, IntegratorParams.RK4(dz=1e-3))
rays = Rays.from_parallel(radius=1e-3, num_rays=5, voltage=10e3)
for name, lens in lenses.items():
    system = OpticalSystem.from_components(lens, Plane(z=0.12, name="screen"))
    screen = RayTracer.from_models(system, rays, solver=solver).trace().planes["screen"]
    print(f"{name:14s} x at the screen [mm]:", (1e3 * screen.x).numpy().round(2))
```

The three-dimensional map in the widget is the field of a single current loop, tilted by $20°$ and displaced from the axis, computed with the Biot–Savart law on a $41 \times 41 \times 101$ grid by `scripts/make_loop_map.py`.
Its constructor is shown in the widget when that source is selected.

## Derivatives of Data

Sampled fields have a catch.
The third-order solver uses $B''$ and $B'''$ of the profile, and differentiating amplifies whatever error the samples carry: noise at the scale of the sample spacing $h$ turns into an error in the $k$-th derivative that grows as $h^{-k}$.
An interpolating spline follows every sample, noise included, so adding samples to a noisy profile makes its derivatives worse, not better.
A smoothing spline averages the noise away, but with too few samples per knot span it can no longer follow the profile.
The widget's sampled source is the Glaser field itself, sampled with a chosen amount of noise, and drawn over the Glaser lens's rays so that the difference is visible.

## Interactive Widget

:::{figure} #app:field_sources
:label: fig-field-sources
:placeholder: ./figures/field_sources_placeholder.png

One solver, `ODESolver.nonparaxial(3)`, and five sources of field, with five parallel rays started along $x$ (green) and five along $y$ (blue).
The box above the figure shows the code that builds the selected source.
**Left:** the field on the axis and its second derivative, as the solver sees them, with the component's extent shaded.
**Right:** the rays in the $x$–$z$ and $y$–$z$ planes.
Where a source has a reference, the Glaser lens for the samples and a thin quadrupole for the multipole, its rays are drawn underneath as grey bands.

:::

Some things worth trying, in the following order:

1. **Compare `Glaser` and `your function`** in the readout.
   The closed form traces in under 20 ms, and the same trace through a flat-topped profile, written in two lines, takes about 0.6 s, the price of obtaining every derivative by automatic differentiation at every step.
2. **Select `sampled`** with the noise at `0`, and lower the number of `samples`.
   At 100 samples the rays end within 0.01 µm of the Glaser lens's, at 50 within half a micrometre, and at 15 the spline misses the peak and the rays miss by a millimetre.
3. **Add `noise`, then add `samples`.**
   With 0.1% noise, 50 interpolated samples put the rays 6 µm off, and 200 make the second derivative so ragged that the third-order terms throw rays out of the column.
   Switching to `smooth` at 200 samples brings them back to within 60 µm.
   At 50 samples smoothing goes wrong in the other direction, averaging the peak itself away.
4. **Select `multipole`.**
   The skew quadrupole focuses the rays started along $y$ and defocuses those along $x$.
   Its thin-lens equivalent, a `Quadrupole` kick of the same integrated strength, ends up within 27 µm of it, under 1% of the beam's width there: a 3 mm wide field is nearly, but not quite, a kick at one plane.
5. **Select `3D map`** and change the `field strength`.
   The loop's tilt and offset give it transverse field on the axis, so it steers the beam as well as focusing it, here 10 mm off to the side by the end.
   Nothing about this field is round, and none of the axial machinery is involved.

### Observations

The solver code is the same in every case, and the decisions that depend on the source live with the source.
That is what makes it cheap to try a new kind of field: a new source needs to answer one question, the field and its derivatives at a given $z$, and the rest of the package, the solvers, the aberration fits and the gradients, comes with it.

Each choice has its cost.
Automatic differentiation of a user function is general but slow, and a three-dimensional map is general but memory-hungry, which the [scaling](09_scaling.md) page measures.
For measured or simulated profiles, smoothing has to be chosen with the derivatives in mind, since those are what the higher-order solvers consume.
