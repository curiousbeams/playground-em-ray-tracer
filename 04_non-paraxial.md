---
title: Beyond the Paraxial Approximation
short_title: Beyond Paraxial
---

The paraxial ray equation of the [Lenses are fields](02_field-lenses.md) page is linear in the ray's position and slope.
It describes a perfect lens: every ray from a point meets at the same image point, whatever angle it left at.
Real lenses focus their outer rays more strongly than their inner ones, and the first correction to the paraxial picture is spherical aberration, which grows as the cube of the angle.
Finding it means solving the ray equation without linearizing it, through the field away from the axis.

## The Off-Axis Field

The package describes a round lens by its axial profile $B(z)$ alone.
Away from the axis the field is fixed by Laplace's equation, term by term in the distance $r$ from the axis:

:::{math}
:label: eq-laplace
B_z(r, z) = B - \frac{r^2}{4} B'' + \frac{r^4}{64} B'''' - \dots,
\qquad
B_r(r, z) = -\frac{r}{2} B' + \frac{r^3}{16} B''' - \dots
:::

`ODESolver.nonparaxial(order)` keeps these series to the given order in $r$ and integrates the full ray equation with them,

:::{math}
:label: eq-nonparaxial
x'' = \frac{\eta}{\sqrt{\hat\phi}}\, w \left[ (1 + x'^2)\, B_y - y' B_z - x' y' B_x \right],
\qquad w = \sqrt{1 + x'^2 + y'^2},
:::

and the same for $y''$ with $x$ and $y$ exchanged and the sign reversed.
An electrostatic field adds the corresponding terms in $E$.
Two approximations are separated here that are easy to confuse.
Order 1 keeps only the paraxial field, but the kinematics of @eq-nonparaxial, the factors of $w$ and of the slopes, are exact, and those alone already produce third-order aberrations.
Order 3 adds the field's own third-order terms, which are needed for the exact third-order aberrations, and order 5 the next ones.
The paraxial solver linearizes both.

## A Probe-Forming Lens

The widget forms a probe: a cone of rays leaves a point source 20 half-widths before a Glaser lens and is focused to a demagnified image of the source.
The axial derivatives the expansion needs come from the field itself, here from Glaser's closed form.

```{code} python
import math

from em_ray_tracer import AberrationBasis, IntegratorParams, ODESolver, OpticalSystem, Plane
from em_ray_tracer import Rays, RayTracer, RoundFieldLens
from em_ray_tracer.constants import ETA, relativistic_potential

a, voltage = 1e-3, 10e3
B0 = math.sqrt(4 * relativistic_potential(voltage) * 1.0) / (ETA * a)  # k² = 1
lens = RoundFieldLens.glaser(B0=B0, a=a, z=20 * a)  # the source is at z = 0
integrator = IntegratorParams.RK4(dz=a / 50)

# the Gaussian image of the source, from a narrow paraxial cone
cone = Rays.from_cone(1e-3, n_azimuthal=4, n_shells=1, voltage=voltage)
first = RayTracer.from_models(OpticalSystem.from_components(lens), cone,
                              solver=ODESolver.paraxial(integrator), z_end=30 * a)
z_image, _ = first.trace(record=True).trajectory.least_rms(domain=(18 * a, 30 * a))

# eight cones up to 6 mrad from the source, traced to that plane to third order
system = OpticalSystem.from_components(lens, Plane(z=float(z_image), name="gaussian"))
rays = Rays.from_cone(6e-3, n_azimuthal=16, n_shells=8, voltage=voltage)
tracer = RayTracer.from_models(system, rays, solver=ODESolver.nonparaxial(3, integrator))
trace = tracer.trace()
fit = tracer.fit_aberrations(AberrationBasis.axial(order=3), plane="gaussian", trace=trace,
                             rotation="larmor")
fit["C30"]  # spherical aberration, per slope at the source [m]
```

The last two lines anticipate the [next page](05_aberration-fitting.md): the spot at the Gaussian plane is fitted with the aberration function, and its third-order coefficient is the spherical aberration.
The fit works with the slopes at the source.
Since the lens demagnifies by $|M|$, the probe's semi-angle is larger than the source's by $1/|M|$, and the probe's spherical aberration is $C_s = C_{30}|M|^3$.

## Interactive Widget

:::{figure} #app:non_paraxial
:label: fig-non-paraxial
:placeholder: ./figures/non_paraxial_placeholder.png

A probe-forming Glaser lens at $k^2 = 1$ and a 6 mrad source cone, traced with the third-order solver.
**Top:** rays in a plane through the axis close to the focus, in the frame that turns with them, the outermost cone in green and the inner cones in blue.
The outer rays cross the axis first, and the narrowest RMS spot lies upstream of the Gaussian image.
**Bottom left:** the radius of each cone at the Gaussian image against its angle at the source, with the $\alpha^3$ law.
**Bottom middle and right:** the spot at the Gaussian image and at the least-RMS plane, on the same scale.

:::

Some things worth trying, in the following order:

1. **Choose `paraxial`.**
   Every ray meets at the Gaussian image to within a hundredth of a nanometre, and the fitted $C_s$ is zero: the paraxial equation has no aberrations to find.
2. **Step through `order 1`, `order 3` and `order 5`.**
   The fitted $C_s$ goes from 0.805 mm to 0.882 mm and stays there, so for this strong lens the kinematics alone give about 90% of the spherical aberration, and the field's own third-order terms supply the rest.
3. **Change the semi-angle `α`** between 3 and 12 mrad.
   The spot radius grows from 85 nm to 5.7 µm, a factor of 67 for a factor of 4 in angle, close to the $4^3 = 64$ of a pure third-order aberration.
   The fitted $C_s$ drifts upwards at the largest angles, where fifth-order terms the third-order fit cannot represent start to contribute.
4. **Change `strength k²`** from 0.4 to 2.2 at a fixed source angle.
   $C_s$ falls more than tenfold, from 5.0 to 0.38 mm, yet the probe barely shrinks.
   The stronger lens also demagnifies more, $|M|$ falls from 0.12 to 0.05, so the probe's semi-angle opens by a factor of 2.3, and its cube makes up the difference.

### Observations

The spot at the plane of least confusion is several times smaller than at the Gaussian image, and lies a few micrometres upstream of it, which is why a probe is focused slightly short of the Gaussian focus.
At a fixed source angle the probe size follows the coefficient referred to the source, $C_s/|M|^3$, rather than $C_s$ alone.
Comparing lenses by $C_s$ is meaningful at a fixed probe angle, which is how the objective lens of a microscope is operated.

The solver order is a choice made per trace, independent of the system.
A paraxial trace finds focal planes quickly, and the same system can then be traced to third or fifth order to find its aberrations.
