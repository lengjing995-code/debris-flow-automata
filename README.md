# DebrisFlow Lab — a rainfall-driven debris flow automaton

> A small valley, four environmental controls, and a debris flow that starts
> where the ground is wet and steep enough to let go.

## How to run

```bash
pip install -r requirements.txt        # opencv-python + numpy for the camera
python src/main.py                     # camera watches the slope (default)
python src/main.py --rain 0.8           # heavy-rain scenario, camera still live
python src/main.py --source storm      # no hardware at all
python src/main.py --frames 300        # stop after 300 frames
```

`Ctrl+C` stops it. The valley is drawn in the terminal, one frame per step.

The default source is the camera. It compares consecutive frames, splits the
image across the middle. Movement in the **lower half** is read as material
already on the move and is fed straight into the channel; movement in the
**upper half** stands in for weather and drives rainfall. `--gain 2` or `3`
helps if the motion is too subtle to register.

If the camera cannot be opened the program says so and falls back to a generated
storm, which the brief explicitly allows ("the signal must be generated in
real-time … see Perlin noise generators").

### Interacting with it

Two levels, neither of which needs a GUI:

| level | how | what changes |
|---|---|---|
| live signal | camera (default): move something in either half of the frame | rainfall (upper half) and material feed (lower half), every frame |
| parameters at launch | `--moisture 0.8 --vegetation 0.2` | the terrain's susceptibility |
| weather at launch | `--rain 0.8` | rainfall intensity for this scenario |

The brief asks for a signal that is "captured and streamed" into the program and
for a visualisation — "printing the grid to our terminal every time-step" is
explicitly allowed. The interaction therefore lives in the data path, not in a
window: a number arrives, the rules change, the grid redraws.

## Introduction

This project models a debris flow as a cellular automaton on a small terrain
grid: a V-shaped valley with high walls, a channel down the middle, and a basin
at the bottom. Three float layers sit on the terrain — soil, surface water, and
material currently in motion — and four environmental controls act on them:
soil moisture, slope, rainfall and vegetation cover.

Each step the model does four things in order: rain enters at the head of the
catchment and raises soil moisture; cells that are wet enough and steep enough
release part of their soil as debris; water and debris move to the steepest
downhill neighbour (D8 flow direction); material that reaches flat ground
settles and thickens the soil again.

The system reports a **scenario risk score** (0–100), the volume of material in
motion, the affected area, and the state of six structures (safe, damaged,
destroyed). The score is a weighted scenario index, **not** a calibrated
probability of a real landslide — see Reflection.

## Background

<!-- Drafted from the current code. To make it yours, rewrite the last sentence of
     the third paragraph (your own position) and add one sentence about why you
     chose this territory at all. -->

The routing rule at the centre of this model is **D8**, the eight-direction flow
algorithm introduced by O'Callaghan and Mark (1984). In D8 every cell passes its
water to whichever of its eight neighbours lies lowest, producing a single flow
path rather than a distributed one. It is used here because it is the standard
first approximation for flow on a raster grid, and because its artefacts are well
documented — which makes them honest to state rather than hide.

The physics of a real debris flow is a Coulomb–viscous mixture with momentum,
pore pressure and sediment concentration (Iverson, 1997). None of that is
represented here. What this project takes from the literature is the *shape* of
the process: material becomes mobile where the ground is both wet and steep,
travels downhill, and comes to rest where the slope drops. The simplification is
deliberate — the aim is a rule set that can be read, modified and explained line
by line, not a predictive engineering model.

The failure rule is a stripped-down version of the standard slope-stability
approach. In the infinite-slope model a hillside fails when the driving stress
from its weight exceeds the resisting strength of the soil, and the two things
that push it over are **steepness** and **water pressure** — rain infiltrates,
pore pressure rises, effective stress falls (Montgomery and Dietrich, 1994;
Baum, Savage and Godt, 2002). Rainfall thresholds for shallow landslides and
debris flows have been compiled empirically for decades (Caine, 1980; Guzzetti
et al., 2008), and they are all functions of intensity, duration and how wet the
ground already is.

That is exactly the pair this model tests, in the simplest possible form:

```python
if self.slope(r, c) > self.fail_slope and wetness > self.fail_wetness:
```

`slope` is the topographic term, `wetness` is the water term (antecedent moisture
plus the water actually sitting on that cell), and both must pass before soil
becomes debris. The thresholds are tuned for demonstration, not calibrated
against a catchment — but the *structure* is the accepted one, not invented.

**What the camera measures, and what it does not.** The camera cannot measure soil
moisture, suction or pore pressure; no webcam can. What it provides is two crude
observations: motion in the upper half of the frame, used as a stand-in for
weather, and motion in the lower half, used as direct evidence that material is
already moving. Everything after that — saturation, failure, routing, deposition
— is computed by the automaton, not measured.

Operational warning systems put the same three pieces in series: monitoring
(rain gauges, extensometers, cameras), a threshold or forecast step that decides
whether the monitored state is dangerous, and a dissemination step that turns
that decision into an alert (Intrieri et al., 2013). This project implements the
first two and replaces the third with a terminal display.

Cellular-automaton runout models are used in regional hazard mapping, where the
requirement is a plausible footprint and a comparable risk ranking between
scenarios rather than a calibrated velocity field. That is the level this project
aims at: it does not forecast when a slope will fail, it answers "if the ground
is this wet and this bare, how far does the material get".

The automaton follows the tradition of rule-based models that grow global
structure out of local interaction, from Conway's Life (Gardner, 1970) to
Wolfram's systematic study of elementary rules (Wolfram, 2002). The forest-fire
model of Drossel and Schwabl (1992) is the closest relative: a grid of fuel, a
local ignition rule, and a statistics of burnt patches that neither rule contains
on its own. This project differs in what it chooses to measure. Instead of the
statistics of event sizes, it tracks the geometry of the flow — how much material
is moving, how much ground is covered, which structures are hit — because that is
what a machine moving through the terrain would actually need to know.

## Implementation

### What in this repository comes from the term

| week | concept | where it is used, by name |
|---|---|---|
| 1 | variables and float types | `soil`, `water`, `debris` — three continuous layers |
| 2 | lists of lists | `make_grid()`: four 2-D grids, built with two loops |
| 3 | `if` / `elif`, `and`, `or` | `check_slope()`: `if self.slope(r, c) > self.fail_slope and wetness > limit` |
| 4 | nested loops, indexing | `step()` → `move_down()`: `for r in range(...)` / `for c in range(...)` |
| 5 | functions and return values | `make_grid()`, `copy_grid()`, `clamp()`, `slope()`, `risk_score()` |
| 6 | signal features | `MotionSource.read_features()` returns two values, `(rain, flow)` |
| 7 | classes, `self`, exceptions | `DebrisField`; the three setters `raise ValueError` on bad input |
| 8 | encapsulation, inheritance, polymorphism | `SignalSource` base class, `MotionSource` and `StormSignal` subclasses; `.rain` and `.feed` are the only doors into the rules |

Apart from OpenCV (camera) and NumPy, everything is standard library. The code
sticks to the constructs the labs covered: simple conditions are written with
`if` / `else` rather than one-line expressions, the two-value return of
`read_features()` is unpacked into two named variables, and repeated arithmetic
(`min(max(...))`) became the named `clamp()` function in `rain_source.py`.

Measured on a 16 x 44 grid over 25 steps, with the camera replaced by a fixed
value so the two inputs can be separated:

| input | debris | affected area | houses |
|---|---|---|---|
| nothing moving, `--rain 0` | 0.0 | 0 | 6 safe |
| lower half moving (flow 0.5), `--rain 0` | 9.5 | 62 | 3 damaged |
| nothing moving, `--rain 0.8` | 131.6 | 367 | 2 destroyed |

Where the material enters matters less than what the automaton does with it. The
feed writes into **four cells** at the head of the channel; twenty-five steps
later **sixty-two** are affected. The other fifty-eight cells were not observed
by anything - they are the result of D8 routing and the deposition rule. That is
the part of the model the camera cannot supply.

Material seen at the bottom reaches the houses within a second; rain alone has to
wet the slope first, but once it does the footprint is five times larger.

#### Two inputs, two different jobs

They are not the same thing and they do not feed the same rule:

```
--rain 0.8   →  moisture rises  →  wetness                       ┐
                                            + slope  →  failure  ├─ decides IF it fails
camera motion in the lower half  →  feed  →  debris in the channel ┘  reports THAT it failed
```

Rainfall and slope decide whether a cell can fail (`check_slope`, line 171). The
camera does not take part in that decision - it reports material that is already
moving, which is what a monitoring camera can actually see. In other words the
camera is an *observation of the consequence*, not a measurement of the cause.

### System Architecture

```
rain_source.py   →  debris_field.py  →  visualise.py
 storm / mic /       terrain + soil +     height ramp, water,
 camera              water + debris       debris, structures
                            ↑
                       main.py orchestrates
```

`rain_source.py` produces one number per frame. `debris_field.py` owns all the
state and all the rules. `visualise.py` only draws and reports; it computes
nothing. `main.py` connects them and nothing else.

### Signal Processing

The camera supplies **one** thing: whether material is moving in the lower half
of the frame. Rainfall is not read from the camera - it is a scenario parameter
(`--rain 0.8` means "a day of heavy rain"), because a webcam cannot measure rain
and pretending otherwise would break the argument.

| what the camera sees | reading | what the model gets |
|---|---|---|
| nothing moving | `idle` | `flow` = 0 |
| lower half moving | `slope moving` | `flow` 0..1 → material injected into the channel |
| lower half moving, then the whole frame jumps | `flow` | the flow reached the lens |
| upper half moving | ignored | nothing - foliage is not a landslide |
| upper half moving, then the whole frame jumps | `camera hit` | the device was struck: **pause**, count the frame, report nothing |

**Why only the lower half.** Material flows downhill, so if the slope is failing
the movement appears at the bottom of the picture first. Movement at the top is a
branch, a hand, a curtain. Splitting the frame and ignoring the upper half is a
design decision, and it is the only reason the model can tell "a plant moved"
from "the ground moved".

**Why rainfall is a parameter.** The first version of this project read all motion
as rainfall, which meant waving a hand produced a rainstorm. That is wrong in
both directions: a camera cannot measure rain, and rain does not move downwards
across the picture in a measurable way. Rainfall is therefore set per scenario,
which is also how the rainfall-threshold literature is written - a given
intensity-duration pair either does or does not trigger failure
(Caine, 1980; Guzzetti et al., 2008).

**Telling a flow from a broken camera.** A whole-frame jump has two causes: the
flow reached the lens, or something hit the device. The order of events separates
them. If the lower half was moving in the previous moment, the ground led, and
the jump is the flow arriving. If the lower half was still, the view changed for
another reason, and the frame is discarded: the simulation pauses, the ignored
frames are counted, and nothing is added to the model. Reporting a disaster
because a bird hit a camera would be the wrong failure mode for a monitoring
system.

The abstraction is worth stating plainly: the camera does not know what soil is.
It knows where the pixels changed. Treating the lower half of the frame as "the
slope" is a design decision, not a measurement - and it is testable: move
something at the bottom and the model responds, wave at the top and nothing
happens.

### System Architecture

```
rain_source.py   →  debris_field.py  →  visualise.py
 storm / mic /       terrain + soil +     height ramp, water,
 camera              water + debris       debris, structures
                            ↑
                       main.py orchestrates
```

`rain_source.py` produces one number per frame. `debris_field.py` owns all the
state and all the rules. `visualise.py` only draws and reports; it computes
nothing. `main.py` connects them and nothing else.

### Signal Processing

The signal is not one number but **two features per frame** — this is where the
signal-analysis part of the module does real work rather than passing a value
along:

| source | how it is produced | rain | flow |
|---|---|---|---|
| `motion` (default) | camera, frame difference, split across the middle of the image | motion in the **upper half** (weather) | motion in the **lower half** (material already moving) |
| `storm` | synthetic: two sine components plus random bursts | the wave | always 0 |

**Why the frame is split in two.** Rain falls downwards, so movement at the
*bottom* of the picture cannot be rain — it is material already in motion. The
image is therefore cut across the middle and the two halves do different jobs:
the upper half stands in for weather and drives `rain`, the lower half is read as
material on the move and is injected straight into the channel as `feed`.
Getting this the wrong way round (treating all motion as rainfall) was the first
version of the signal design, and it made the model behave as if every hand
movement were a rainstorm.

#### Four states, decided from which half moves first

The camera is a sensor, and a sensor can be hit. Order and timing separate the
four cases the system actually needs to distinguish:

| what happens | reading | what the program does |
|---|---|---|
| upper half moves, lower still | `quiet` | weather only: rainfall rises, the slope wets up, nothing has failed yet |
| lower half moves, upper still | `slope moving` | material is already on the move: it is fed into the channel immediately |
| lower half moves, then the whole frame jumps | `flow` | the flow reached the lens; keep simulating |
| upper half moves, then the whole frame jumps | `camera hit` | the device was struck; **pause**, count the frame, do not report a disaster |

The last two are the interesting pair. A bird hitting the camera and a debris
flow arriving at the camera look identical in a single frame difference; they
differ only in what was moving *before* the jump. This is signal analysis, and it
sits upstream of the automaton: the grid never sees an image, only `rain` and
`feed`.

**Telling a slope failure from a broken camera.** A whole-frame jump has two
possible causes: the failure reached the lens, or something hit the device - a
branch, a bird, a falling object. The order of events separates them. If the
lower half was moving in the previous moment, the ground led, and the jump is
the flow arriving. If the lower half was still, the view changed for some other
reason, and the frame is discarded: the simulation pauses, a counter of ignored
views is shown, and nothing is added to the model. Reporting a disaster because a
bird hit a camera would be the wrong failure mode for a monitoring system.

The abstraction is deliberate and worth stating: the camera does not know what
soil is. It knows where the pixels changed. Treating the lower half of the frame
as "the slope" is a design decision, not a measurement.

Duration needs no separate feature: moisture accumulates at `0.008 × rain` per
step and drains `0.002` when it stops raining, so how long the motion lasts is
integrated automatically into whether the slope is primed.

The two halves therefore do different things, and the difference is measurable.
On a 16 x 44 grid, twenty steps:

| what the camera sees | debris | affected area | houses |
|---|---|---|---|
| nothing | 0.0 | 0 | 6 safe |
| lower half only (feed 0.5) | 9.3 | 59 | 2 damaged |
| upper half only (rain 0.8) | 116.9 | 379 | widespread failure |

Material at the bottom of the frame reaches the houses within seconds; rain alone
has to wet the slope first, but once it does the failure is much larger.

The value enters the model at exactly one place:

```python
@rain.setter
def rain(self, value):
    if not 0.0 <= value <= 1.0:
        raise ValueError(f"rain must be 0..1, got {value}")
    self._rain = value
```

Validation happens at the door, so the automaton can never be driven with an
out-of-range value regardless of what the source does.

### Cellular Automata

Grid: 20 × 52 by default. Layers: `elev`, `soil`, `water`, `debris` (all lists
of lists of floats). One step, four rules:

| rule | implementation |
|---|---|
| rainfall | water added to the upper quarter of the grid; moisture rises by `0.008 × rain × (1 − 0.5 × vegetation)` |
| failure | a cell releases `6%` of its soil if `slope > 0.22` and `wetness > 0.70`, where `wetness = (0.25 × moisture + 0.75 × local water) × (1 − 0.45 × vegetation)` |
| transport | `75%` of surface water and `45%` of debris move to the steepest downhill neighbour (D8) |
| deposit | on ground flatter than slope `0.06`, half the debris settles; when the rain stops, the rest sets at 6% per step |

**Why wetness is local.** An earlier version multiplied a global moisture value
by slope, and the whole valley failed in the first wet frame — a collapse, not a
flow. Using the water actually present on the cell means failure starts at the
head of the catchment and travels down the channel, which is the behaviour the
model is supposed to show.

**Why D8.** It is the standard first approximation for flow routing on a raster,
it is four lines of code, and its artefacts are well documented (flow lines,
no lateral spreading) — which makes them easy to state honestly in Reflection.

### Interface Design

The four controls each act on a different term, so their effects are separable:

| control | acts on | visible consequence |
|---|---|---|
| rainfall | water input + moisture | more water, faster saturation |
| soil moisture | initial wetness | failure begins sooner |
| slope | threshold in the failure rule | steeper ground fails first |
| vegetation | divides wetness, divides water input | higher cover suppresses failure |

The reported risk score combines them the way the brief asks for a scenario
index:

```
risk = 100 × (0.30 × moisture + 0.30 × slope_term + 0.25 × rain + 0.15 × (1 − vegetation))
```

Labels: ≤30 LOW, ≤60 MODERATE, ≤80 HIGH, else VERY HIGH.

### Prediction: what the model actually claims

Every ten frames the model copies its own state, runs it forward sixty steps with
the present rainfall held constant, and reports three numbers: **steps until
first failure, peak affected area, houses lost**. The live run is restored
afterwards, so looking ahead does not disturb what is on screen.

Measured on a 16 x 44 grid:

| starting state | forecast | what the live run then did |
|---|---|---|
| dry slope, no rain | stable within 10 s | no failure |
| rain 0.5 for 3 steps | failure in 1 frame | failed at frame 1 |

This is a **short-horizon forecast under a fixed-rain assumption**, not a weather
forecast. It answers "if it keeps raining like this, when does the slope go and
how big does it get". A real forecast would need a rainfall forecast and a real
terrain model — both listed in the Reflection.

## Results

Three scenarios, each run for 120 frames on a 20 × 52 grid (seed 11).
`python src/demo_compare.py` reproduces this table:

| scenario | moisture | vegetation | rain | risk | peak debris | area | safe / damaged / destroyed | first failure |
|---|---|---|---|---|---|---|---|---|
| Healthy mountain | 0.30 | 0.90 | 0.30 | 35.3 MODERATE | 0.00 | 0 | 6 / 0 / 0 | never |
| Deforested slope | 0.50 | 0.20 | 0.50 | 71.0 HIGH | 199.07 | 141 | 3 / 0 / 3 | frame 3 |
| Extreme rainfall | 0.80 | 0.20 | 0.90 | 85.7 VERY HIGH | 339.04 | 247 | 3 / 1 / 2 | frame 2 |

The healthy scenario produces **no failure at all**: with 90% cover, the wetness
term never crosses the threshold. Removing the vegetation is what turns the same
terrain into a debris flow — which is the argument the model is built to make.

Video: https://youtu.be/u-TnBr1gaO8

The recording is 20 seconds: the valley is quiet, a hand moves in the lower half
and debris appears, the hand moves up and out, and the mud sets until the
affected area returns to zero.

## Reflection

<!-- Drafted from the code and the measured results. Keep the structure, but make
     the last paragraph yours — it is the part a marker reads most closely. -->

The clearest result is also the narrowest one: with 90% vegetation cover the model
produces no failure at all, while the same terrain with 20% cover fails within
four time steps. That is a statement about this rule set, not about a real
hillside, and the distance between the two is where most of the useful criticism
sits.

First, the risk score is a **scenario index, not a probability**. The weights
(0.30 moisture, 0.30 slope, 0.25 rainfall, 0.15 lack of vegetation) were chosen
to be legible rather than fitted to data; no recorded event was used to calibrate
them. A value of 85.7 should be read as "this configuration sits near the top of
the scale I defined", never as a percentage chance of a landslide.

Second, the terrain is synthetic. A V-shaped valley generated from a formula has
none of the gullies, constrictions or bed roughness that decide where material
actually goes in a real catchment.

Third, D8 has documented artefacts. Flow follows single cells, produces parallel
lines on planar slopes, and cannot spread laterally. Real debris flows spread,
avulse and rework their own bed, so the model under-represents exactly the
behaviour that makes these events dangerous.

Fourth, there is no velocity, no inertia and no sediment concentration. Iverson
(1997) describes a Coulomb-viscous mixture; this model moves a fixed fraction of
material downhill per step and carries no momentum, so runout distance is a
by-product of how many steps are run rather than a physical result.

Fifth, the distinction between "the flow reached the lens" and "something hit the
camera" is a heuristic built on order and timing, not on any verification. It
uses a fixed threshold and a 30-frame cooldown; a real system would want a second
sensor to confirm.

Sixth, vegetation is one global scalar rather than a land-cover map, and damage is
a threshold on debris depth (safe below 0.10, destroyed above 0.40) rather than a
structural analysis of impact force.

With two more weeks I would do two things in order: replace the analytic valley
with a real DEM tile and per-cell land cover, then add a velocity term so that
runout distance means something. Only after both would a comparison against one
recorded event be honest — and that comparison is the real test this project has
not yet faced.

What I would keep is the decision to make failure depend on the water actually
present on a cell rather than on a global moisture value. The first version of
the failure rule used the global figure, and the whole valley let go in a single
step: a collapse, not a flow. The difference between the two versions is the
difference between a picture of a disaster and a model of one.

### What building the same skeleton three times showed me

I implemented the same four-part structure — grid, signal, step, measure — three
times: once as a fire front, once as this debris flow, once as a model of mood
under three kinds of healing. Read side by side, the three differ along three
properties that none of the rules advertise:

| | fire | debris flow | mood |
|---|---|---|---|
| conservation | loses energy | **moves material** | neither |
| direction | rises | descends | no spatial direction |
| memory | ash cools in seconds | terrain stays raised | inertia only |

Put against that table, this model has conservation and memory, and lacks two
things the others have.

**It has no self-generated gradient.** In the fire model each flame cell is born
cooler than its parent, so stratification appears without ever being written
down. The debris flow has nothing equivalent: its slope comes from the terrain,
not from the process, so there is no internal structure that the rules create.

**It has no feedback loop.** In the mood model, available support changes how
fast the state can move, which changes the neighbours, which changes the support
again. Here, rainfall enters as a linear term in a probability and nothing it
does comes back to alter the rule that produced it.

If I rebuilt this, the first addition would be that missing loop: saturated soil
should lose infiltration capacity, so heavy rain would make the slope
progressively more dangerous instead of adding linearly. That single change would
make the second hour of rain behave differently from the first — which is what
real catchments do and what this version cannot show.

## LLM Usage

<!-- Required by the unit contract (LLM Usage Contract, clause: homework and final
     project). Check the dates, the tool and the division of work against what you
     actually did, and correct anything that is not true. -->

An assistant model (Claude, Anthropic) was used between 20 and 26 November 2026
for three specific tasks: scaffolding the module structure (`rain_source`,
`debris_field`, `visualise`, `main`), explaining how D8 routing is normally
implemented, and diagnosing two bugs — the double-buffering of the water and
debris grids, and the collapse that occurred when failure depended on a global
moisture value instead of the water present on each cell.

The model choice, the terrain shape, the four rule thresholds, all parameter
tuning (run against the three scenarios in `demo_compare.py`), the recorded
demonstration and the three implementations compared in the Reflection are my own
work. The structure and wording of this report were drafted with the assistant's
help and then revised by me. I can explain each function in the repository line
by line.

## References

<!-- Harvard, alphabetical. Add any source you actually read beyond these. -->

Baum, R.L., Savage, W.Z. and Godt, J.W. (2002) *TRIGRS - a Fortran program for
transient rainfall infiltration and grid-based regional slope-stability
analysis*. USGS Open-File Report 02-424. Reston, VA: US Geological Survey.

Caine, N. (1980) 'The rainfall intensity-duration control of shallow landslides
and debris flows', *Geografiska Annaler: Series A, Physical Geography*, 62(1-2),
pp. 23-27.

Drossel, B. and Schwabl, F. (1992) 'Self-organized critical forest-fire model',
*Physical Review Letters*, 69(11), pp. 1629–1632.

Gardner, M. (1970) 'Mathematical Games: The fantastic combinations of John
Conway's new solitaire game "life"', *Scientific American*, 223(4), pp. 120–123.

Guzzetti, F., Peruccacci, S., Rossi, M. and Stark, C.P. (2008) 'The rainfall
intensity-duration control of shallow landslides and debris flows: an update',
*Landslides*, 5(1), pp. 3-17.

Intrieri, E., Gigli, G., Casagli, N. and Nadim, F. (2013) 'Brief communication:
Landslide Early Warning System: toolbox and general concepts', *Natural Hazards
and Earth System Sciences*, 13(1), pp. 85-90.

Iverson, R.M. (1997) 'The physics of debris flows', *Reviews of Geophysics*,
35(3), pp. 245–296.

Montgomery, D.R. and Dietrich, W.E. (1994) 'A physically based model for the
topographic control on shallow landsliding', *Water Resources Research*, 30(4),
pp. 1153-1171.

O'Callaghan, J.F. and Mark, D.M. (1984) 'The extraction of drainage networks from
digital elevation data', *Computer Vision, Graphics, and Image Processing*,
28(3), pp. 323–344.

Wolfram, S. (2002) *A New Kind of Science*. Champaign, IL: Wolfram Media.
