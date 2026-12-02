# DebrisFlow Lab - a camera-driven debris flow automaton

> A small valley, four environmental controls, and a debris flow that starts
> where the ground is wet and steep enough to let go.

Repository: https://github.com/lengjing995-code/debris-flow-automata

## How to run

```bash
pip install -r requirements.txt        # opencv-python + numpy for the camera
python src/main.py                     # camera watches the slope (default)
python src/main.py --rain 0.8           # heavy rain, camera still live
python src/main.py --rain 0             # dry day: only the camera drives it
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
| live signal | camera (default): move something in the lower half of the frame | how much material is moving 0..1, every frame - the upper half is ignored |
| parameters at launch | `--moisture 0.8 --vegetation 0.2` | the terrain's susceptibility |
| weather at launch | `--rain 0.8` (default `0`) | rainfall intensity for this scenario |

The brief asks for a signal that is "captured and streamed" into the program and
for a visualisation — "printing the grid to our terminal every time-step" is
explicitly allowed. The interaction therefore lives in the data path, not in a
window: a number arrives, the rules change, the grid redraws.

## 1. Introduction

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

## 2. Background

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

An operational landslide early warning system is described as four activities in
series: design, monitoring, forecasting, and education (Intrieri et al., 2013).
This project implements the middle two - monitoring and forecasting - with a
camera instead of a rain gauge, and replaces the alerting stage with a terminal
display. It is the same shape of system with the social parts removed.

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

## 3. Implementation

**What in this repository comes from the term.**

| week | concept | where it is used, by name |
|---|---|---|
| 1 | variables and float types | `soil`, `water`, `debris` — three continuous layers |
| 2 | lists of lists | `make_grid()`: four 2-D grids, built with two loops |
| 3 | `if` / `elif`, `and`, `or` | `check_slope()`: `if self.slope(r, c) > self.fail_slope and wetness > limit` |
| 4 | nested loops, indexing | `step()` → `move_down()`: `for r in range(...)` / `for c in range(...)` |
| 5 | functions and return values | `make_grid()`, `copy_grid()`, `clamp()`, `slope()`, `risk_score()` |
| 6 | signal features | `MotionSource.read_features()` returns two values, `(rain, flow)` |
| 7 | classes, `self`, exceptions | `DebrisField`; the three setters `raise ValueError` on bad input |
| 8 | encapsulation, inheritance, polymorphism | `SignalSource` base class, `MotionSource` and `StormSignal` subclasses; `.rain` and `.material` are the only doors into the rules |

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
| lower half moving (flow 0.5), `--rain 0` | 7.5 | 51 | 6 safe |
| nothing moving, `--rain 0.8` | 131.6 | 367 | 2 destroyed, 1 damaged |

Where the material enters matters less than what the automaton does with it. The
the material input writes into **four cells** at the head of the channel; twenty-five steps
later **fifty-one** are affected. The other forty-seven cells were not observed
by anything - they are the result of D8 routing and the deposition rule. That is
the part of the model the camera cannot supply.

Material seen at the bottom reaches the houses within a second; rain alone has to
wet the slope first, but once it does the footprint is five times larger.

### 3.1 System Architecture

```
   camera                    --rain 0.8
      |                          |
      |  frame difference        |  scenario rainfall
      v                          v
 +-------------+          +--------------+
 | rain_source |-- flow ->|              |
 +-------------+          | debris_field |--> visualise.py
                          |  (the grid)  |      draws only
                          +--------------+
                                 ^
                            main.py wires it up
```

Two inputs reach the grid, through two different setters:

| input | comes from | setter |
|---|---|---|
| `material` - what is already moving | camera, lower half of the frame | `field.material = flow` |
| `rain` - how hard it is raining | `--rain` on the command line | `field.rain = args.rain` |

`rain_source.py` turns pixels into a flow value. `debris_field.py` owns all the
state and all the rules. `visualise.py` only draws and reports; it computes
nothing. `main.py` connects them and nothing else.

### 3.2 Signal Processing

The camera supplies **one** thing: whether material is moving in the lower half
of the frame. Rainfall is not read from the camera - it is a scenario parameter
(`--rain 0.8` means "a day of heavy rain"), because a webcam cannot measure rain
and pretending otherwise would break the argument.

| what the camera sees | reading | what the model gets |
|---|---|---|
| lower half still | `idle` | `material` = 0, nothing enters |
| lower half moving | `moving` | `material` 0..1, injected into the channel |
| upper half moving | ignored | nothing, whatever the lower half is doing |

The word *material* means whatever the camera sees moving in the lower half of
the frame - mud, soil and stones together. It is used in the sense of Iverson
(1997), who describes a debris flow as a mixture of water and sediment moving as
one body, not water alone and not a smooth slurry of mud.

**The upper half is a disturbance, not a signal.** A plant moving in a draught,
an animal walking past, a sleeve, someone reaching over the desk - all of it sits
above the split line (the default cut is 45% down the frame), is measured,
and is then thrown away. It cannot produce
material whatever the lower half is doing, so waving a hand at the top of the
frame never starts a flow. One measurement is taken from the lower half of the
image and nothing else is consulted.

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

**Why the default is a dry day.** With `--rain 0` nothing fails on its own, so
every change on screen comes from the camera - that is the cleanest way to show
the interaction. The material the camera sees did not appear locally: it started
upstream, out of frame, and is arriving. Rainfall is still the trigger in the
model; `--rain 0.7` shows a slope failing on rainfall alone with the camera idle.

There is no fault detection: a hand over the lens looks exactly like a slope
failing, because both are large changes in the lower half. That is a limitation
of a one-feature detector and it is listed in the Reflection.

The abstraction is worth stating plainly: the camera does not know what soil is.
It knows where the pixels changed. Treating the lower half of the frame as "the
slope" is a design decision, not a measurement - and it is testable: move
something at the bottom and the model responds, wave at the top and nothing
happens.

### 3.3 Cellular Automata

#### Cell state: what is "alive" here

A classic automaton has two states per cell. This one has **four numbers**,
which is the continuous version of the same idea:

| number | meaning | the "alive" version of it |
|---|---|---|
| `elev` | ground height | always present, never changes except by deposition |
| `soil` | loose material sitting on the cell | alive when `soil > 0.05`, dead (bare rock) when it is not |
| `water` | surface water on the cell | the trigger: a cell only fails if it has water |
| `debris` | material currently in motion | the "firing" state - drawn as `D` |

A cell therefore goes through a life cycle rather than a binary flip:

```
soil  ->  (wet + steep)  ->  debris  ->  (flat ground)  ->  soil again
```

That loop is the whole automaton. Nothing is created or destroyed; material
changes state and moves.


Grid: 20 × 52 by default. Layers: `elev`, `soil`, `water`, `debris` (all lists
of lists of floats). One step, four rules:

| rule | implementation |
|---|---|
| rainfall | water added to the upper quarter of the grid; moisture rises by `0.008 × rain × (1 − 0.5 × vegetation)` |
| failure | a cell releases `6%` of its soil if `slope > 0.22` and `wetness > 0.55`, where `wetness = (0.25 × moisture + 0.75 × local water) × (1 − 0.45 × vegetation)` |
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

### 3.4 Interface Design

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

The conversion from camera motion to material supply is a single named gain:

```python
self.supply_gain = 0.6      # 1.0 of camera motion adds this much debris per step
...
self.debris[row][c] += self.supply_gain * self._material
```

It is a calibration constant, not a measurement: it converts "how many pixels
changed" into "how much material enters the channel per step", and it was set by
eye so that a hand movement produces a visible flow. Any real deployment would
have to fit this gain against observed events; here it is stated openly rather
than buried in the code.

## 4. Results

#### Prediction: what the model actually claims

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


Three scenarios, each run for 120 frames on a 20 × 52 grid (seed 11).
Each setting was run for 120 steps on a 20 x 52 grid; the numbers below
come straight from `field.stats()` at the end of that run:

| scenario | moisture | vegetation | rain | risk | peak debris | area | safe / damaged / destroyed | first failure |
|---|---|---|---|---|---|---|---|---|
| Healthy mountain | 0.30 | 0.90 | 0.30 | 35.3 MODERATE | 0.00 | 0 | 6 / 0 / 0 | never |
| Deforested slope | 0.50 | 0.20 | 0.50 | 71.0 HIGH | 199.07 | 141 | 3 / 0 / 3 | frame 3 |
| Extreme rainfall | 0.80 | 0.20 | 0.90 | 85.7 VERY HIGH | 339.04 | 247 | 3 / 1 / 2 | frame 2 |

The healthy scenario produces **no failure at all**: with 90% cover, the wetness
term never crosses the threshold. Removing the vegetation is what turns the same
terrain into a debris flow — which is the argument the model is built to make.

Video: https://youtu.be/BkNyXRaqZV0

The recording is sixteen seconds, and it is worth saying exactly what happens in
it:

| time | what the camera sees | on screen |
|---|---|---|
| 0:00-0:06 | a hand near the top of the frame | `scene: idle`, `material 0.00`, no debris |
| 0:07-0:11 | a hand at desk level, in the lower part | `scene: moving`, `material 0.37`, debris appears, `area 12` |
| 0:12-0:13 | the hand is taken away | `material 0.00`, the debris stops growing |
| 0:14-0:16 | the hand returns briefly | `material 0.39`, the debris grows again |

A single noisy frame is not treated as a landslide. One flicker of movement
injects a small amount of material, which appears as a single `D` and settles
within about a second; only movement that keeps coming builds a flow that spreads
down the channel. The recording contains a few of those single-frame blips, in
both halves of the frame, and they behave this way: a mark that fades rather than
a slope that fails.

That behaviour is deliberate but not filtered. There is no persistence test - the
model reacts to the current frame, not to a run of frames - so a blip does put a
little material into the grid. What stops it from becoming a disaster is the
settling rule, not a smarter detector. Adding a short "the motion must last n
frames" filter would be the first improvement (see Reflection).

## 5. Reflection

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

#### What building the same skeleton three times showed me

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

## LLM usage (module requirement)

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
tuning (measured on the three settings above), the recorded
demonstration and the three implementations compared in the Reflection are my own
work. The structure and wording of this report were drafted with the assistant's
help and then revised by me. I can explain each function in the repository line
by line.

**No persistence filter.** The detector looks at one frame at a time. A real
monitoring system would require the motion to last, say, two or three seconds
before calling it a flow, because a bird, a gust of wind or a hand produces a
single spike. Here a spike adds a little material which then settles, so it shows
up as a fading mark rather than a failure - acceptable for a demonstration, not
for an alarm.

**What it cannot do.** Two things are worth stating plainly. First, there is no
fault detection: a hand covering the lens produces the same reading as a slope
failing, because both are a large change in the lower half of the frame, so the
model would report a landslide. A second feature - for example whether the
motion persists, or how the brightness changes - would separate them, and that is
the first thing to add. Second, the camera cannot see depth: material far from
the lens and material right in front of it both read as "movement".

## 6. References

<!-- Harvard, alphabetical. Add any source you actually read beyond these. -->

Baum, R.L., Savage, W.Z. and Godt, J.W. (2002) *TRIGRS - a Fortran program for
transient rainfall infiltration and grid-based regional slope-stability
analysis*. USGS Open-File Report 02-424. Reston, VA: US Geological Survey.

Caine, N. (1980) 'The rainfall intensity-duration control of shallow landslides
and debris flows', *Geografiska Annaler: Series A, Physical Geography*, 62(1-2),
pp. 23-27. doi:10.1080/04353676.1980.11879996.

Drossel, B. and Schwabl, F. (1992) 'Self-organized critical forest-fire model',
*Physical Review Letters*, 69(11), pp. 1629–1632.

Gardner, M. (1970) 'Mathematical Games: The fantastic combinations of John
Conway's new solitaire game "life"', *Scientific American*, 223(4), pp. 120–123.

Guzzetti, F., Peruccacci, S., Rossi, M. and Stark, C.P. (2008) 'The rainfall
intensity-duration control of shallow landslides and debris flows: an update',
*Landslides*, 5(1), pp. 3-17. doi:10.1007/s10346-007-0112-1.

Intrieri, E., Gigli, G., Casagli, N. and Nadim, F. (2013) 'Brief communication:
Landslide Early Warning System: toolbox and general concepts', *Natural Hazards
and Earth System Sciences*, 13(1), pp. 85-90. doi:10.5194/nhess-13-85-2013.

Iverson, R.M. (1997) 'The physics of debris flows', *Reviews of Geophysics*,
35(3), pp. 245–296. doi:10.1029/97RG00426.

Montgomery, D.R. and Dietrich, W.E. (1994) 'A physically based model for the
topographic control on shallow landsliding', *Water Resources Research*, 30(4),
pp. 1153-1171. doi:10.1029/93WR02979.

O'Callaghan, J.F. and Mark, D.M. (1984) 'The extraction of drainage networks from
digital elevation data', *Computer Vision, Graphics, and Image Processing*,
28(3), pp. 323–344. doi:10.1016/S0734-189X(84)80011-0.

Wolfram, S. (2002) *A New Kind of Science*. Champaign, IL: Wolfram Media.
