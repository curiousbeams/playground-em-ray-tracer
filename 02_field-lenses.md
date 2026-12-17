---
title: Lenses Are Fields
short_title: Lenses Are Fields
---

The thin lenses of the previous page bend every ray at a single plane.
A real magnetic lens is a coil in an iron yoke, whose field leaks out of a narrow gap and fills a few millimetres of the axis.
The electrons are bent continuously while they cross that field, and the lens's focal properties follow from the field's shape and strength.

## Glaser's Field

A convenient model of a pole-piece lens is Glaser's bell-shaped field,

:::{math}
:label: eq-glaser
B(z) = \frac{B_0}{1 + (z/a)^2},
:::

with peak field $B_0$ and half-width $a$.
It is not the field of any particular coil, but it is close enough to real lenses that much of analytical aberration theory is built on it, and its ray equation can be solved in closed form.

Close to the axis, and in a frame that turns with the electrons about the axis (the subject of the [next page](03_larmor-rotation.md)), a ray's distance $r$ from the axis obeys the paraxial ray equation

:::{math}
:label: eq-paraxial
r'' + \frac{\eta^2 B(z)^2}{4 \hat\phi}\, r = 0,
\qquad \eta = \sqrt{\frac{e}{2m}},
:::

where $\hat\phi$ is the beam's accelerating potential with its relativistic correction.
The field enters only through $B^2/\hat\phi$, so a lens is characterized by one dimensionless strength,

:::{math}
:label: eq-k2
k^2 = \frac{\eta^2 B_0^2 a^2}{4 \hat\phi}.
:::

For Glaser's field, with $\omega = \sqrt{1 + k^2}$, the projective and objective focal lengths are

:::{math}
:label: eq-glaser-focal
f_p = -\frac{\omega a}{\sin \omega\pi},
\qquad
f_o = \frac{a}{\sin(\pi/\omega)}.
:::

The projective focal length describes a lens used from outside its field: a ray that enters parallel to the axis leaves along a straight line, and $f_p$ is the distance from the principal plane $H'$, where that line is back at the ray's height, to the focal point $F'$, where it crosses the axis.
The objective focal length describes a specimen immersed in the field, and is set by the slope at which the ray crosses the axis at the real focus $F$, inside the field.
For a weak lens the two coincide.

An electrostatic lens bends electrons by changing their speed rather than their direction of motion about the axis, and adds terms in $\phi'$ and $\phi''$ to @eq-paraxial.
The widget's electrostatic option is Schiske's model of an einzel lens, $\phi(z) = \phi_0 \left(1 - k^2 / (1 + (z/a)^2)\right)$, in which the electron slows down through the middle electrode and leaves at the energy it entered with.

## Tracing Through a Field

A field lens is a `RoundFieldLens`: a component that holds an axial profile and knows how far its field extends.
The solver is chosen separately.
`ODESolver.paraxial` integrates @eq-paraxial, and its electrostatic counterpart, with fourth-order Runge-Kutta steps of length `dz`:

```{code} python
import math

from em_ray_tracer import IntegratorParams, ODESolver, OpticalSystem, Rays, RayTracer
from em_ray_tracer import RoundFieldLens
from em_ray_tracer.constants import ETA, relativistic_potential

a, k2, voltage = 4e-3, 1.5, 10e3
B0 = math.sqrt(4 * relativistic_potential(voltage) * k2) / (ETA * a)  # inverting k²
lens = RoundFieldLens.glaser(B0=B0, a=a, z=0.0, extent=40)  # the field is cut at ±40a

system = OpticalSystem.from_components(lens)
rays = Rays.from_parallel(radius=0.3 * a, num_rays=9, z=-40 * a, voltage=voltage)
solver = ODESolver.paraxial(IntegratorParams.RK4(dz=a / 10))
trace = RayTracer.from_models(system, rays, solver=solver).trace(record=True)

# the same system with the default solver, which uses the lens's transfer matrix
matrices = RayTracer.from_models(system, rays).trace()
(trace.final.state - matrices.final.state).abs().max()
```

The two traces agree to the integration error, which is no coincidence.
@eq-paraxial is linear in $r$, so a field lens has a transfer matrix like any thin element, only with all four entries non-trivial.
The package builds it by integrating the paraxial equations for four unit rays, whose final states are the matrix's columns, and the transfer-matrix solver then treats the field lens as a thick lens.
The ODE solver is still needed for everything beyond first order, which is where the following pages go.

## Interactive Widget

:::{figure} #app:field_lenses
:label: fig-field-lenses
:placeholder: ./figures/field_lenses_placeholder.png

A parallel bundle entering a Glaser lens at $k^2 = 1.5$, traced with the paraxial solver.
**Top left:** the axial field.
**Bottom left:** the rays in the frame that turns with them, so each stays in its plane.
Dashed lines are the equivalent thick lens, bending at the principal plane $H'$ towards $F'$, and the real focus $F$ is where the rays actually cross the axis.
**Right:** the projective (green) and objective (blue) focal lengths in units of $a$ against the strength, Glaser's closed forms as lines and traced lenses as points, with the current lens circled.

:::

Some things worth trying, in the following order:

1. **Sweep `strength k²`** from weak to strong.
   The projective focal length falls to a minimum of about $1.47a$ near $k^2 = 1$, then grows again and diverges at $k^2 = 3$.
   The rays cross the axis at $z_F = -a \cot(\pi/\omega)$, which moves into the middle of the field as the lens strengthens.
   The field after the crossing keeps bending them towards the axis, now from the other side, which lowers the slope they leave with, so beyond the minimum a stronger lens is not a shorter one.
2. **Watch $F$ and $F'$ separate.**
   For a weak lens they coincide, and the thin lens of the previous page is a good description.
   For a strong one, $F$ lies inside the field and the objective focal length keeps falling towards $a$.
3. **Change `half-width a`** at a fixed strength.
   The rays, the focal points and the field all scale with $a$, and the right panel does not move: at fixed $k^2$ only the size of the lens changes, while $B_0$ rises as $1/a$.
4. **Switch to `electrostatic (Schiske)`** and raise `strength k`.
   The potential dips to $\phi_0(1 - k^2)$ in the middle, so as $k$ approaches 1 the electrons nearly stop there and the lens becomes very strong.
   Nothing turns: an electrostatic lens has no Larmor rotation.

### Observations

A thin lens is the limit of a weak field, and it is the strong lenses that matter in practice, objective lenses in particular, which are run strong enough that the specimen sits inside their field.
In this regime the description by a single focal plane breaks down, and the position of the specimen relative to the field matters.
The magnetic lens also rotates every ray about the axis on its way through, which the figure hides by plotting in the turning frame.
The next page shows that rotation directly.
