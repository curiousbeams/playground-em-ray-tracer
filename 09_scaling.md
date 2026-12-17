---
title: Scaling, Devices and Memory
short_title: Scaling
---

The widgets on the previous pages trace tens to hundreds of rays, which is enough to see what a lens does.
Other questions need far more: the current distribution in a probe, the transmission of an aperture to a part in a thousand, or an optimization whose objective averages over a realistic source.
Because a batch of rays is a torch tensor, the same code that traces ten rays on a laptop traces ten million on a GPU, and this page measures what that costs.

## Batches and Devices

Every operation in a trace acts on all rays at once, so a batch adds a dimension to each tensor rather than a loop in Python.
The cost of a trace then has two parts.
A fixed part, per integration step, pays for the Python that drives the step and for launching its operations on the device.
A part proportional to the number of rays pays for the arithmetic.
On a CPU the fixed part is small and the arithmetic is slow; on a GPU the fixed part is larger, since every operation is launched as a kernel, and the arithmetic is fast.

Moving to a GPU means building there, or building on the CPU and moving:

```{code} python
import torch

from em_ray_tracer import IntegratorParams, ODESolver, OpticalSystem, Plane, Rays, RoundFieldLens

device = "cuda" if torch.cuda.is_available() else "cpu"

lens = RoundFieldLens.glaser(B0=1.0, a=1e-3, z=60e-3, extent=60)
lens.learn("field.B0")
system = OpticalSystem.from_components(lens, Plane(z=0.0602114, name="image")).to(device)
rays = Rays.from_disk(semiangle=10e-3, num_rays=2_000, voltage=10e3, device=device)

# checkpoint=True keeps the state only every ~sqrt(n) steps for the backward pass
solver = ODESolver.nonparaxial(3, IntegratorParams.RK4(dz=1e-4, checkpoint=True))
image = solver.trace(system, rays)["image"]
spot = (image.x**2 + image.y**2).mean().sqrt()
spot.backward()
lens.field.B0.grad  # d(spot RMS) / dB0 [m/T]
```

Apple GPUs (MPS) have no float64, so the package can build everything in float32 instead.
The switch is global, and has to come before anything is built, since every parameter keeps the dtype it was made in:

```python
import em_ray_tracer

em_ray_tracer.set_default_dtype(torch.float32)  # then build, and move to "mps"
```

## Interactive Widget

The curves are measured times for five workloads, each traced through 600 RK4 steps, on five configurations of hardware and precision.
The paraxial and non-paraxial workloads trace a filled 10 mrad cone through a strong Glaser lens to its image, and the gradient workload adds a backward pass from the spot's RMS radius to the lens's $B_0$, as in the code above, without checkpointing.
The 3D-map workload integrates through a sampled three-dimensional field on a $41 \times 41 \times 61$ grid, and the hexapole workload through a magnetic hexapole lens.

:::{figure} #app:scaling
:label: fig-scaling
:placeholder: ./figures/scaling_placeholder.png

Wall time of a trace against the number of rays in the batch, for the workload chosen above the figure, measured in December 2026.
**Left:** one line per device, colour for the hardware, dashed for float32 and dotted for a checkpointed gradient, with a cross at the top edge where a run did not finish.
The dotted grey guide is time proportional to the number of rays.
The button times the same workload on the CPU behind this page, and adds it as a white line.
**Right:** the peak GPU memory of a gradient on the A40, with and without checkpointing, extrapolated to the batch where each runs out of the card's 48 GB.

:::

Some things worth trying, in the following order:

1. **Read the flat parts** of the `non-paraxial` curves.
   The CPUs take a fixed time up to about $10^3$ rays and the GPUs up to $10^5$, set by each device's per-step overhead, which is smallest on the CPUs.
   For small batches the CPUs are therefore fastest, and the GPUs pull ahead only once the arithmetic dominates, from about $10^5$ rays.
2. **Compare `paraxial` and `hexapole`** at $10^6$ rays and beyond.
   The A40 is two to three times faster than the Mac CPU in float64.
   On the Mac, float32 halves the CPU's time, and the Mac's own GPU (MPS) comes within 10–35% of the A40.
3. **Choose `3D map`**, the exception: each step interpolates the map in three dimensions for every ray, the arithmetic dominates early, and the A40 is ahead from $10^4$ rays.
4. **Choose `gradient`.**
   The backward pass needs the intermediate values of all 600 steps, about 1.2 MB per ray, and without checkpointing the A40 runs out of its 48 GB at $10^5$ rays, and the Mac starts swapping.
   Only the EPYC server, with far more memory, finishes.
   The dotted line is the same gradient with `checkpoint=True`, which reaches $10^6$ rays on the A40, at 1.5 to 2 times the time.
5. **Press `time it on this kernel`.**
   The button traces $10^2$, $10^3$, … rays until a run takes more than a second and a half, and draws the result.
   Its flat part shows this machine's per-step overhead and its slope the arithmetic, and comparing with the other curves tells you which side of the crossover your own problem is on.

## Precision

Float32 has about seven significant digits, which is less than it sounds for aberrations: third-order ray aberrations sit about $10^{-6}$ below the paraxial terms, and fifth-order ones further still.
The same probe traced in both precisions on the same CPU differs by:

| quantity | float32 against float64 |
|---|---|
| paraxial magnification $\lvert M \rvert$ | $1.4 \times 10^{-4}$ |
| third-order coefficient $C_{30}$ | $2.9 \times 10^{-4}$ |
| fifth-order coefficient $C_{50}$ | 28% |
| RMS radius of a 10 mrad spot | $2 \times 10^{-5}$ |
| gradient of that radius with respect to $B_0$ | $9 \times 10^{-7}$ |
| ray positions after a 3D field map | $3 \times 10^{-5}$ |

:::{note}
Float32 is enough for ray diagrams, spot sizes, gradients, and third-order coefficients to a few parts in $10^4$.
It is not enough for fifth-order coefficients, which drown in rounding error.
float64 remains the default.
:::

### Observations

A GPU pays off for large batches, and for anything below about $10^4$ rays a laptop CPU is as fast or faster, except where every ray is expensive, as in a three-dimensional map.
Most design work, including the optimization of the previous page, lives in that regime.
Large batches matter when the answer is a distribution rather than a few rays, and that is where the GPU, float32 on Apple hardware, and checkpointing for gradients come in.

Memory, more than time, is the limit for gradients.
Checkpointing trades one for the other: with `checkpoint=True` only the state every $\sqrt{n}$ steps is kept, and the steps in between are recomputed during the backward pass, which cut the A40's peak memory per ray about 45-fold in these measurements.
An integer, `checkpoint=k`, keeps every $k$-th step instead.
The gradients are the same with and without it.
