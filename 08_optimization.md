---
title: Gradients and Optimization
short_title: Optimization
---

Everything on the previous pages, from the transfer matrices to the integration through fields and the aberration fit, is a chain of torch operations.
Torch can differentiate such a chain backwards: after one trace, a single backward pass gives the derivative of any number computed from the rays with respect to every parameter that asked for it, at a cost comparable to a trace, however many parameters there are.
That turns the ray tracer into a design tool, where the column is adjusted by gradient descent until it does what is asked of it.

## Learnable Parameters and Objectives

Every physical quantity in em-ray-tracer, a focal length, a field strength, a position, an aperture radius, is stored as a torch parameter that does not require gradients.
Calling `learn` on a component opts one of them in:

```python
condenser.learn("field.B0")  # the peak field of a field lens
thin_lens.learn("power")  # the power of a thin lens
plane.learn("z")  # where a plane sits
```

An objective is any function of a trace that returns a scalar.
The package provides the common ones, among them `SpotSize`, `RayTarget`, `Transmission`, `Magnification`, `ImagePlane`, `FocalLength` and `AberrationTarget`, and a new one is a small dataclass with a `loss` method.
`RayTracer.optimize` then traces, evaluates the weighted sum of the objectives, back-propagates, and steps the parameters, with LBFGS by default.

## A Probe-Forming Column

The widget designs a two-lens probe-forming column.
A point source emits a 3 mrad cone, a condenser lens C at 60 mm forms a crossover, and an objective lens O at 140 mm focuses it onto the specimen.
Two numbers are asked for at the specimen: the smallest possible probe, and a chosen probe semi-angle, which sets the trade between current and aberrations.
The two lens strengths are the unknowns.

The probe angle is not one of the built-in objectives, so the page defines it:

```{code} python
from dataclasses import dataclass

import torch

from em_ray_tracer import IntegratorParams, ODESolver, OpticalSystem, Plane, Rays, RayTracer
from em_ray_tracer import RoundFieldLens, SpotSize
from em_ray_tracer.optimize import Objective


@dataclass
class ProbeAngle(Objective):
    """The probe's RMS semi-angle at ``plane``, relative to ``target``."""

    target: float
    plane: str | None = None

    def loss(self, evaluation):
        rays = evaluation.rays(self.plane)
        angle = torch.sqrt((rays.xp**2 + rays.yp**2).mean())
        return (angle / self.target - 1) ** 2


# starting strengths from the thin-lens design (stage 1 of the widget)
condenser = RoundFieldLens.glaser(B0=0.0695, a=4e-3, z=0.06, name="C")
objective = RoundFieldLens.glaser(B0=0.0521, a=4e-3, z=0.14, name="O")
for lens in (condenser, objective):
    lens.learn("field.B0")

system = OpticalSystem.from_components(condenser, objective, Plane(z=0.2, name="specimen"))
rays = Rays.from_cone(3e-3, n_azimuthal=8, n_shells=3, voltage=10e3)
solver = ODESolver.paraxial(IntegratorParams.RK4(dz=1e-3))
tracer = RayTracer.from_models(system, rays, solver=solver)

spot = SpotSize(plane="specimen")
spot.weight = 1 / 100e-6**2  # a 100 µm spot weighs as much as a 100% error in the angle
tracer.optimize([spot, ProbeAngle(5e-3, plane="specimen")], num_iters=3)
float(condenser.field.B0), float(objective.field.B0)  # [T]
```

## Three Stages

The widget solves the problem three times, each time with a more faithful model and starting from the previous answer.

1. **Thin lenses**, whose powers are learned and traced with transfer matrices.
   This is cheap, and finds the right neighbourhood from a poor first guess.
2. **Glaser fields, paraxial.**
   Each thin focal length is converted to the peak field of a Glaser lens with that projective focal length, using @eq-glaser-focal on its weak branch, and the fields' $B_0$ are learned through the paraxial ODE solver.
3. **Glaser fields, third order.**
   The same lenses, traced with `ODESolver.nonparaxial(3)`, so that the optimizer now sees the spherical aberration it has to live with.

The same objectives and the same `optimize` call serve all three stages: only the system and the solver change.
Starting from a good guess matters here, as it does in any non-convex design problem.
A Glaser lens has two strengths for every projective focal length (@fig-field-lenses), and thin lenses admit solutions of negative power, so a poor start can end on the wrong one.

The widget's buttons run LBFGS one iteration at a time, redrawing in between.
Each call is `optimize(objectives, num_iters=1, optimizer_params=OptimizerParams.LBFGS(max_iter=1, max_eval=10))`, and the optimizer's history carries over from one call to the next.
The `max_eval` matters: with a single iteration, torch otherwise allows only one function evaluation per step, leaving no room for the line search, and the first steps on field strengths then overshoot.

## Interactive Widget

:::{figure} #app:optimization
:label: fig-optimization
:placeholder: ./figures/optimization_placeholder.png

The probe-forming column after 14 LBFGS steps of the thin-lens stage, which bring the loss from about 4 to $10^{-22}$.
**Top left:** the rays from the source through the condenser C and the objective O to the specimen, in the frame that turns with them once the lenses are fields.
**Top right:** the probe at the specimen, at the scale in its title.
**Bottom:** the loss on a logarithmic scale and the two focal lengths against the step, coloured by stage, with the condenser solid and the objective dashed.

:::

Some things worth trying, in the following order:

1. **Press `start over`, then `one LBFGS step`** a few times, and watch the thin-lens design converge from its starting guess of 15 and 40 mm.
2. **Choose `2 · fields, paraxial`.**
   The thin focal lengths are converted to fields and the probe's RMS radius is 7 µm, because a field lens is not a thin lens of the same focal length.
   Ten steps bring it below 10 nm, with the focal lengths moving by a fraction of a millimetre.
3. **Choose `3 · fields, third order`.**
   The loss jumps, then settles within a step or two at a probe of 0.6 µm.
   This is the floor that the lenses' spherical aberration sets for a 5 mrad probe, and no choice of the two strengths can go below it.
   Each step takes about half a second here, against a fraction of that in the paraxial stage.
4. **Change the `semi-angle α`** to 3 mrad and run ten more steps.
   The optimizer finds new strengths, and the probe shrinks to about 0.2 µm, since spherical aberration falls as the cube of the angle.
5. **Move the `specimen z`** and step again: the design follows from wherever it is.

### Observations

The optimizer does not know any optics.
It sees a loss and its gradient, and the gradient comes from differentiating the same code that traces the rays, through the transfer matrices, the RK4 steps and the field expansions.
Asking for something else is a matter of writing another objective: a minimum current through an aperture, a target $C_{30}$ or $C_{12}$, a magnification, or any combination with weights.

The parameters can be anything the system holds, positions included, and the same machinery scales to many parameters at once, such as the multipole strengths of an aberration corrector.
What it costs to do so on large batches of rays, and on which hardware, is the subject of the [last page](09_scaling.md).
