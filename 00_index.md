---
title: 'em-ray-tracer: Differentiable Electron Ray Tracing'
short_title: Overview
---

`em-ray-tracer` traces electrons through the lenses, apertures, deflectors and multipoles of an electron microscope.
It is written in [PyTorch](https://pytorch.org), so a trace is a chain of tensor operations: it runs on a batch of rays at once, on a CPU or a GPU, and any number computed from it can be differentiated with respect to any parameter of the column.
These pages are an interactive tour of what the package does and of how it is built.

## Three Swappable Parts

The package separates three things that are often tangled together in ray-tracing scripts.

1. **The optical system** is an ordered list of components, each at a position $z$ along the axis.
   Components range from thin elements (a lens, an aperture, a deflector, a recording plane) to extended fields: closed-form models, functions you write yourself, sampled profiles from a field solver, multipoles, and full three-dimensional field maps.
2. **The solver** moves rays through that system.
   Thin elements are applied as transfer matrices, and fields are crossed by integrating the ray equations, either paraxially or with the off-axis field expanded to a chosen order.
3. **The analyses** read the result: spot sizes, the aberration coefficients of a fitted aberration function, image rotation, and any objective you write as a function of the rays.

Each part can be exchanged without touching the other two.
The same system can be traced with a different solver, and the same solver does not need to know where a field came from.

A complete trace, from a point source through one magnetic lens to a screen, looks like this:

```{code} python
from em_ray_tracer import ODESolver, OpticalSystem, Plane, Rays, RayTracer, RoundFieldLens

lens = RoundFieldLens.glaser(B0=0.1, a=4e-3, z=0.06)  # a bell-shaped magnetic field [T, m]
system = OpticalSystem.from_components(lens, Plane(z=0.12, name="screen"))
rays = Rays.from_cone(semiangle=5e-3, voltage=10e3)  # a cone of rays from the origin, 10 kV

tracer = RayTracer.from_models(system, rays, solver=ODESolver.nonparaxial(3))
trace = tracer.trace()
trace.planes["screen"].x[:4]  # x at the screen of the first four rays [m], a torch tensor
```

## How the Pages Are Organized

Each page shows the code that builds one system, explains what it does, and then hands it to a widget that lets you change it.

**Optics with the package.**
[Ray diagrams](01_ray-diagrams.md) draws scanning and transmission microscope columns with thin lenses and transfer matrices.
[Lenses are fields](02_field-lenses.md) replaces the thin lens with the magnetic field that makes it, and finds its focal lengths.
[Larmor rotation](03_larmor-rotation.md) follows an image as a magnetic lens turns it.
[Beyond the paraxial approximation](04_non-paraxial.md) traces wide-angle rays, where spherical aberration appears.
[Aberration fitting](05_aberration-fitting.md) recovers the aberration coefficients of a probe from the rays alone.

**How the code is built.**
[Where fields come from](06_field-sources.md) feeds the same solver five different kinds of field.
[Overlapping components](07_overlapping-fields.md) shows how fields that share the same stretch of axis are added together and scheduled.

**Differentiable optics.**
[Gradients and optimization](08_optimization.md) designs a two-lens probe-forming column by gradient descent.
[Scaling](09_scaling.md) measures how the cost grows with the number of rays on CPUs and GPUs, and what float32 and checkpointing buy.

## Running the Widgets

Every widget is shown as a static image of its opening state.
To use it, start compute from the page's toolbar: the page then connects to a Python kernel with `em-ray-tracer` installed, runs the notebook behind the widget, and the controls come alive.
The code shown on each page is a simplified version of the widget's setup, and runs as it stands in any environment with `em-ray-tracer` installed.

The notebooks behind the widgets are listed at the end of the table of contents.
They hold the full versions of the setup code, along with the plotting, and can be downloaded and run locally.

The source of `em-ray-tracer`, with its tests and design notes, is at [github.com/curiousbeams/em-ray-tracer](https://github.com/curiousbeams/em-ray-tracer).
