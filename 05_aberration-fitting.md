---
title: Aberration Fitting
short_title: Aberration Fitting
---

A probe that leaves the [previous page](04_non-paraxial.md)'s lens carries more than spherical aberration.
It is defocused when the specimen is not at the image, astigmatic when the lens or a stigmator breaks its round symmetry, and three-fold when a hexapole field acts on it.
Microscopists describe all of these with one aberration function, and em-ray-tracer recovers that function from the traced rays alone, without any aberration theory of the elements that produced them.

## The Aberration Function

The aberration function $\chi(\omega)$ is the path difference a ray picks up, as a function of its complex slope $\omega = x' + i y' = \alpha e^{i\varphi}$.
In the polar notation of wave-optics codes, its axial terms are

:::{math}
:label: eq-chi
\chi(\alpha, \varphi) = \sum_{n, m} \frac{C_{nm}}{n+1}\, \alpha^{n+1} \cos\bigl(m(\varphi - \varphi_{nm})\bigr),
:::

where $n$ is the order and $m$ the rotational symmetry of a term: $C_{10}$ is defocus, $C_{12}$ two-fold astigmatism, $C_{21}$ coma, $C_{23}$ three-fold astigmatism, $C_{30}$ spherical aberration, and so on.
A ray does not land on the ideal image point, but displaced by the gradient of $\chi$ with respect to the slope,

:::{math}
:label: eq-deviation
\delta w = \delta x + i\, \delta y = 2\, \frac{\partial \chi}{\partial \bar\omega}.
:::

Every coefficient enters @eq-deviation linearly.
Given the slope of each ray going in and its position coming out, `fit_aberrations` builds one column per real or imaginary part of each term, the displacement that term produces for every ray, and solves for the coefficients by linear least squares.
Fitting $\chi$ rather than free polynomials in $\delta w$ builds in the constraint that all ray aberrations derive from one function, as they do in Hamiltonian optics.
The fit uses the rays as they came out of the trace, so whatever the solver captured shows up in the coefficients, including terms nobody put in on purpose.

## Dialling In Aberrations

The widget puts three elements in front of the probe-forming lens of the previous page.
A thin `Quadrupole` acts as a stigmator, a thin `Multipole` of order 3 is a hexapole, and the recording plane is moved off the Gaussian image to defocus the probe.
Their strengths are set from the coefficients you dial, with first-order theory: a thin $n$-fold element at distance $z_q$ after the source gives the probe a coefficient $C_{n-1,n} = K z_q^{\,n} |M|^n$.
The fit knows nothing of that relation, so when the fitted values match the dialled ones, theory and trace agree.

```{code} python
import math

from em_ray_tracer import AberrationBasis, IntegratorParams, Multipole, ODESolver
from em_ray_tracer import OpticalSystem, Plane, Quadrupole, Rays, RayTracer, RoundFieldLens
from em_ray_tracer.constants import ETA, relativistic_potential

a, voltage = 1e-3, 10e3
B0 = math.sqrt(4 * relativistic_potential(voltage)) / (ETA * a)  # k² = 1
lens = RoundFieldLens.glaser(B0=B0, a=a, z=20 * a)
z_image, M = 0.0208436, 0.06513  # Gaussian image and |M|, found as on the previous page

c10, c12, phi12, alpha = -150e-9, 150e-9, math.radians(30), 20e-3  # the probe we want
z_q = 6 * a  # the stigmator's distance from the source
system = OpticalSystem.from_components(
    Quadrupole(c12 / (z_q**2 * M**2), z=z_q, orientation=phi12),
    Multipole(3, 0.0, z=8 * a, orientation=0.0),  # a hexapole, switched off
    lens,
    Plane(z=z_image + c10, name="probe"),
)
rays = Rays.from_cone(alpha * M, n_azimuthal=24, n_shells=6, voltage=voltage)
solver = ODESolver.nonparaxial(3, IntegratorParams.RK4(dz=a / 50))
tracer = RayTracer.from_models(system, rays, solver=solver)

fit = tracer.fit_aberrations(AberrationBasis.axial(order=3), plane="probe", rotation="larmor")
fit.rescaled(slope_scale=1 / M).to_polar()  # per slope at the probe: magnitudes [m], angles [rad]
```

Two details of that call matter.
`rotation="larmor"` turns the traced positions back by the [Larmor angle](03_larmor-rotation.md) before fitting, so the stigmator's angle comes back in the frame it was set in.
`rescaled(slope_scale=1 / M)` converts the coefficients from slopes at the source to slopes at the probe, which are larger by $1/|M|$.

## Interactive Widget

:::{figure} #app:aberration_fitting
:label: fig-aberration-fitting
:placeholder: ./figures/aberration_fitting_placeholder.png

A 20 mrad probe with $C_{10} = -150$ nm and $C_{12} = 150$ nm at $30°$, on top of the lens's own spherical aberration, traced to third order and fitted with the axial basis to third order.
**Top left:** where the 144 rays land (dots) and where the fitted aberration function sends them (rings), in the frame turned back by the Larmor angle.
**Top right:** the fitted $\chi$ over the aperture, in units of the wavelength, with its zero contour.
**Bottom:** how far each term moves the outermost ray, $|C_{nm}|\,\alpha^n$, fitted (bars) against dialled (white ticks).
The table below the figure lists dialled and fitted values, and the RMS of what the fit leaves unexplained.

:::

Some things worth trying, in the following order:

1. **Read the table.**
   Every fitted coefficient matches what was dialled to about 1%, and the residual is a few picometres, against a probe tens of nanometres across.
   The spherical aberration comes from the Glaser lens alone, and matches the value fitted from that lens with nothing in front of it.
2. **Dial in `three-fold C23`** and turn `its angle φ23`.
   The three-fold component appears in the spot, in $\chi$ and in the bars, at the angle it was set to.
3. **Change the basis to `fit to order 1`.**
   Without $C_{30}$ to explain the outer rays, the fit borrows defocus instead: the fitted $C_{10}$ jumps from $-150$ to $+92$ nm, the defocus that best balances the missing spherical aberration, and the residual rises from picometres to over a nanometre.
   The rings no longer sit on the dots.
4. **Open the semi-angle `α`.**
   The bars rescale as $\alpha^n$, so the higher-order terms grow fastest, and spherical aberration takes over the spot.
5. **Set `two-fold C12` to zero** and watch the small $C_{32}$ bar, under 0.1 nm at the edge of the aperture, disappear with it.
   It is a combination aberration of the stigmator and the lens's spherical aberration, which no one dialled, and which the trace and the fit find anyway.

### Observations

The fit is a linear least-squares problem on a handful of columns, and refitting after a change of basis takes milliseconds, without retracing.
What the fit recovers is limited by the trace and the basis, not by the elements: a term the solver includes but the basis omits shows up as a shifted lower-order coefficient and a larger residual, which is how the residual tells you to fit to a higher order.

Coefficients are also differentiable.
The fit is built from torch operations on the traced rays, so a coefficient such as $C_{30}$ can be the objective of an optimization, `AberrationTarget("C30")`, with its gradient flowing back through the trace to the field that produced it.
The [optimization](08_optimization.md) page uses the same machinery with simpler objectives.
