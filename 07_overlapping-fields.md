---
title: Overlapping Components
short_title: Overlapping Fields
---

In a real column, fields do not stop where one component ends and the next begins.
The objective lens of a transmission microscope immerses the specimen in its field, condenser lenses sit close enough that their stray fields meet, and stigmators and deflectors are placed inside lenses.
On the [ray diagrams](01_ray-diagrams.md) page, the S/TEM objective was split by hand into a thin pre-field and post-field on either side of the specimen.
This page shows how em-ray-tracer handles the real thing, with fields that share the same stretch of axis and planes that sit inside them.

## Superposition

Every round field component knows its axial profile and how far it extends.
Where the extents of several components overlap, the solver adds their profiles,

:::{math}
:label: eq-superposition
B(z) = \sum_i B_i(z), \qquad \phi(z) = \phi_0 + \sum_i \Delta\phi_i(z),
:::

where $\phi_0$ is the beam's potential and $\Delta\phi_i$ each electrostatic component's change to it.
The solver integrates the ray equations with the sums, including the off-axis expansion of @eq-laplace, which is linear in the profile.
The sum is taken before the ray equation sees it, and that matters because the ray equation is not linear in the field.
Focusing goes as $B^2$ (@eq-paraxial) and rotation as $B$ (@eq-larmor), so two overlapping lenses are not two lenses one after the other, and two lenses of opposite polarity placed on top of each other are no lens at all.

Superposition is exact wherever the fields obey linear equations, as they do in vacuum and in unsaturated magnetic materials.
It is an approximation for real lenses whose iron saturates, where the field of one coil depends on the current in another, and for electrodes, whose potentials depend on the presence of their neighbours.
In both cases the combined field should come from one field calculation, which the package takes in as a single sampled or 3D component.
Multipole and three-dimensional components are always integrated on their own, and do not superpose with other fields.

## The Schedule

Before tracing, the system splits the axis into a schedule, which `system.segments` returns:

- `Gap`: no field, which every solver crosses as an exact drift;
- `FieldSpan`: one or more overlapping fields, integrated together with their sum;
- `Element`: a thin component at a single $z$, applied between integration steps.

A thin element inside a field, such as a recording plane at the specimen, splits the field span in two: the solver integrates up to it, applies it, and continues from there.
The schedule depends only on positions and extents, and is rebuilt when a component moves.

```{code} python
import math

from em_ray_tracer import OpticalSystem, Plane, RoundFieldLens
from em_ray_tracer.constants import ETA, relativistic_potential
from em_ray_tracer.system import Element, FieldSpan, Gap

B0 = math.sqrt(4 * relativistic_potential(10e3) * 0.03) / (ETA * 4e-3)  # k² = 0.03, about 30 mT
system = OpticalSystem.from_components(
    RoundFieldLens.glaser(B0=B0, a=4e-3, z=0.06, name="lens 1"),  # each reaches ±40 mm
    RoundFieldLens.glaser(B0=B0, a=4e-3, z=0.10, name="lens 2"),
    Plane(z=0.09, name="plane"),  # inside both fields
)
for segment in system.segments(0.0, 0.2):
    match segment:
        case Gap(z0, z1):
            print(f"Gap        {1e3 * z0:3.0f} to {1e3 * z1:3.0f} mm")
        case FieldSpan(z0, z1):
            names = " + ".join(c.name for c in segment.components)
            print(f"FieldSpan  {1e3 * z0:3.0f} to {1e3 * z1:3.0f} mm   {names}")
        case Element(component):
            print(f"Element    {1e3 * component.z:3.0f} mm          {component.name}")
```

## Interactive Widget

:::{figure} #app:overlapping_fields
:label: fig-overlapping
:placeholder: ./figures/overlapping_fields_placeholder.png

Two weak Glaser lenses, 40 mm apart, and a recording plane at 160 mm, traced with the paraxial solver.
**Top:** each lens's axial field (dashed) and their sum (filled), which is what the solver integrates.
**Second row:** the electrostatic potential, flat until an einzel lens is added.
**Third row:** the schedule, with field spans shaded by how many fields they carry, gaps as thin lines and thin elements as ticks, and on the right the list `system.segments` returns.
**Bottom:** a '+' of parallel rays, in the frame that turns with them, and on the right the '+' as it arrives at the plane, at the scale given in its title.

:::

Some things worth trying, in the following order:

1. **Close the `separation`** from 90 mm to 0.
   The overlap grows into a single span carrying both fields, and the summed profile changes from two bells into one twice as high.
   The rotation of the '+' does not change at all, $57.4°$ at every separation, since @eq-larmor is linear in $B$ and the integral of a sum is the sum of the integrals.
   The focusing does change, since it goes as $B^2$, and the coincident pair is a single lens four times as strong as either.
2. **Choose `opposite polarity`.**
   The '+' still focuses, since $B^2$ does not care about sign, but it turns one way through the first lens and back through the second, and arrives unrotated.
   Close the separation again: when the two fields coincide they cancel exactly, there is no lens left, and the '+' arrives as it started.
3. **Add an `einzel lens`** on top of the second lens, with opposite polarity still selected.
   The schedule now carries three fields where they overlap, and the rotations no longer cancel: the electrons slow down inside the einzel lens, so they spend longer in the second lens's field and turn further in it, which leaves about a degree of net rotation.
4. **Move the `recording plane`** into the fields.
   The schedule splits the field span at the plane, and the '+' is recorded part-way through its rotation, at the Larmor angle accumulated up to that $z$.

### Observations

Adding fields is the simplest way to combine components, and it is the right one for the many cases where fields are computed or measured one component at a time.
It keeps every component independent, and positions remain continuous, differentiable parameters: moving a lens moves its field, and the schedule follows.
Where components interact, through saturating iron or neighbouring electrodes, the interaction belongs in the field calculation, not the ray tracer.
