---
title: Larmor Rotation
short_title: Larmor Rotation
---

The magnetic force on an electron is perpendicular to its velocity.
In a round lens the axial field $B_z$ acts on the electron's motion towards or away from the axis, and so pushes it around the axis.
Every ray that crosses a magnetic lens therefore turns about the axis while it is focused, and the image the lens forms is rotated with respect to the object.

## The Larmor Angle

To first order all rays turn at the same rate, which depends only on the axial field where they are:

:::{math}
:label: eq-larmor
\theta(z) = \int_{z_o}^{z} \frac{\eta\, B(\zeta)}{2\sqrt{\hat\phi(\zeta)}}\, d\zeta .
:::

In a frame that turns by $\theta(z)$, each ray stays in a plane through the axis, which is how @eq-paraxial on the [previous page](02_field-lenses.md) could be written for a single coordinate $r$.
The focusing depends on $B^2$ and the rotation on $B$.
Reversing the lens current leaves the focus where it was and reverses the rotation, which is why two lenses of opposite polarity can focus without rotating the image.
An electrostatic lens has no axial magnetic field and does not rotate at all.

The image a single lens forms is also inverted, which is a rotation by another $180°$.
The rotation of an image measured from its rays should therefore be the Larmor integral, taken from the object to the image, plus $\pi$.
The widget checks exactly that, measuring the rotation from the traced rays and comparing it with @eq-larmor, which `system.larmor_angle` evaluates on the system's own fields.

```{code} python
import torch

from em_ray_tracer import IntegratorParams, ODESolver, OpticalSystem, Plane, Rays, RayTracer
from em_ray_tracer import RoundFieldLens

a, voltage = 2e-3, 10e3
z_object = -14 * a  # the object plane, upstream of the lens centre at z = 0
lens = RoundFieldLens.glaser(B0=0.25, a=a, z=0.0)
solver = ODESolver.paraxial(IntegratorParams.RK4(dz=a / 20))

# the Gaussian image: where a cone from the axial object point is narrowest
cone = Rays.from_cone(semiangle=2e-3, n_azimuthal=4, n_shells=1, z=z_object, voltage=voltage)
tracer = RayTracer.from_models(OpticalSystem.from_components(lens), cone, solver=solver, z_end=30 * a)
z_image, _ = tracer.trace(record=True).trajectory.least_rms(domain=(0.0, 30 * a))

# cones from object points, traced to a plane at the image
points = torch.tensor([[0.0, 25e-6], [15e-6, 25e-6]])  # (x, y) in the object plane [m]
system = OpticalSystem.from_components(lens, Plane(z=float(z_image), name="image"))
rays = Rays.from_object_points(points, semiangle=2e-3, n_azimuthal=4, n_shells=1,
                               z=z_object, voltage=voltage)
image = RayTracer.from_models(system, rays, solver=solver).trace().planes["image"]

system.larmor_angle(z_object, float(z_image), voltage=voltage)  # θ at the image [rad]
```

## Interactive Widget

:::{figure} #app:larmor_rotation
:label: fig-larmor
:placeholder: ./figures/larmor_rotation_placeholder.png

A letter F, traced point by point through a Glaser lens to its Gaussian image.
**Top:** the letter at six planes between the object and the image, each scaled to the same size, taken at equal steps of rotation.
**Middle left:** the axial field, with the object and image planes marked.
**Bottom left:** the Larmor angle accumulated from the object, @eq-larmor, with the six planes as dots.
**Right:** the object (grey) and the traced image scaled by $1/|M|$ (green), with the rotation between them.
The line below the figure compares the rotation fitted to the image with the Larmor integral plus the inversion.

:::

Some things worth trying, in the following order:

1. **Follow the letter along the top row.**
   It turns only while it is inside the field, where $\theta(z)$ climbs, and comes out of the crossover of its rays upside down.
2. **Raise `peak field B₀`** from 120 to 450 mT.
   The Larmor integral up to the image grows from about $59°$ to $140°$, but not in proportion to the field, because the stronger lens also pulls its image back into the field, from 18 mm to under 1 mm past the centre, where less of the field lies before it.
   The image shrinks too, from $|M| = 0.66$ to $0.08$.
3. **Flip `+B` to `−B`.**
   The image stays at the same plane with the same size, and turns the other way.
4. **Switch to `electrostatic (Schiske)`.**
   The letter is focused and inverted, and does not turn.

### Observations

The fitted rotation of the image and the Larmor integral agree to a tenth of a degree over the whole range, which is a check on the solver, since the integral is computed from the fields alone and the rotation from the traced rays.

The rotation matters well beyond the orientation of an image.
Higher-order aberrations of a magnetic lens are naturally described in the turning frame, and its anisotropic aberrations, which have no counterpart in an electrostatic lens, arise from the same azimuthal force.
When the package fits aberration coefficients, `rotation="larmor"` turns the traced positions back by the Larmor angle before fitting, so that the angles of the coefficients are measured in the frame of the elements upstream of the lens.
The [aberration fitting](05_aberration-fitting.md) page reads them that way.
