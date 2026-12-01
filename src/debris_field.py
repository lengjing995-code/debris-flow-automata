"""Debris flow as a cellular automaton.

The grid is a small valley: high walls, a channel in the middle, flat ground at
the bottom. Each cell holds four numbers: ground height, soil, water, and debris
that is moving.

One step does four things: rain falls, wet slopes fail, material moves downhill,
material settles where it gets flat.
"""

import math
import random


def make_grid(rows, cols, value=0.0):
    """A rows x cols grid of the same number, built with two loops."""
    grid = []
    for r in range(rows):
        row = []
        for c in range(cols):
            row.append(value)
        grid.append(row)
    return grid


def copy_grid(grid):
    """A separate copy, so the original is not changed by accident."""
    copy = []
    for row in grid:
        copy.append(row[:])
    return copy


class DebrisField:
    def __init__(self, rows=20, cols=52, moisture=0.45, vegetation=0.35, seed=None):
        self.rows = rows
        self.cols = cols
        self.rng = random.Random(seed) if seed is not None else random.Random()

        self.elev = make_grid(rows, cols)
        self.soil = make_grid(rows, cols)
        self.water = make_grid(rows, cols)
        self.debris = make_grid(rows, cols)

        self.moisture = moisture
        self.vegetation = vegetation
        self._rain = 0.0
        self._material = 0.0

        # numbers I tuned by running it
        self.fail_slope = 0.22
        self.fail_wetness = 0.55
        self.fail_fraction = 0.06
        self.water_flow = 0.65
        self.debris_flow = 0.45
        self.deposit_slope = 0.06

        # calibration: 1.0 of camera motion adds this much debris per step.
        # tuned by hand so that waving produces a flow you can see, not a formula
        self.supply_gain = 0.6

        self.build_terrain()
        self.houses = []
        self.add_houses()

    def build_terrain(self):
        middle = self.cols / 2.0
        for r in range(self.rows):
            for c in range(self.cols):
                wall = 3.4 * (abs(c - middle) / middle) ** 1.7
                down = 0.45 * max(0, (self.rows - 4) - r)   # flat at the bottom
                bump = 0.10 * math.sin(r * 0.8 + c * 1.3) + 0.05 * self.rng.random()
                self.elev[r][c] = wall + down + bump
                self.soil[r][c] = 0.5 + 0.5 * self.rng.random()

    def add_houses(self, count=6):
        # houses near the channel, where the flow can reach them
        count = min(count, self.rows - 3)
        if count <= 0:
            return
        for r in sorted(self.rng.sample(range(2, self.rows - 1), count)):
            c = self.cols // 2 + self.rng.choice([-2, -1, 0, 1, 2])
            self.houses.append((r, c))

    # the signal only comes in here, and it is checked first
    @property
    def rain(self):
        return self._rain

    @rain.setter
    def rain(self, value):
        if not 0.0 <= value <= 1.0:
            raise ValueError("rain must be 0..1")
        self._rain = value

    @property
    def material(self):
        """Material seen moving in the camera, entering at the head of the channel."""
        return self._material

    @material.setter
    def material(self, value):
        if not 0.0 <= value <= 1.0:
            raise ValueError("material must be 0..1")
        self._material = value

    # ---------------------------------------------------------------- rules
    def step(self):
        self.add_rain()
        self.add_observed()
        self.check_slope()
        self.move_down()
        self.drop()

    def add_rain(self):
        # rain falls on the top rows only, that is where water collects
        head = max(2, self.rows // 4)
        for r in range(head):
            for c in range(self.cols):
                self.water[r][c] += 0.15 * self._rain * (1.0 - 0.35 * self.vegetation)

        # soil dries only when it is not raining, otherwise it stays at 1.0
        soak = 0.008 * (1.0 - 0.5 * self.vegetation)
        dry = 0.002 * (1.0 - self._rain)
        wet = self.moisture + soak * self._rain - dry
        self.moisture = min(1.0, max(0.0, wet))

    def around(self, r, c):
        # the 8 neighbours inside the grid, with their distance
        out = []
        for dr in (-1, 0, 1):
            for dc in (-1, 0, 1):
                if dr == 0 and dc == 0:
                    continue
                rr = r + dr
                cc = c + dc
                if 0 <= rr < self.rows and 0 <= cc < self.cols:
                    out.append((rr, cc, math.hypot(dr, dc)))
        return out

    def surface(self, r, c):
        # what you would stand on: the ground plus whatever is piled on it
        return self.elev[r][c] + self.soil[r][c] + self.debris[r][c]

    def slope(self, r, c):
        here = self.surface(r, c)
        steepest = 0.0
        for rr, cc, dist in self.around(r, c):
            drop = (here - self.surface(rr, cc)) / dist
            if drop > steepest:
                steepest = drop
        return steepest

    def add_observed(self):
        """What the camera sees moving at the bottom of the frame is already
        material in motion, so it enters the channel directly."""
        if self._material <= 0.0:
            return
        row = max(1, self.rows // 3)
        mid = self.cols // 2
        for c in range(max(0, mid - 2), min(self.cols, mid + 2)):
            self.debris[row][c] += self.supply_gain * self._material

    def check_slope(self):
        for r in range(self.rows):
            for c in range(self.cols):
                if self.soil[r][c] <= 0.05:
                    continue

                # only cells with water on them fail, not the whole valley
                here_wet = min(self.water[r][c] / 0.40, 1.0)
                wetness = 0.25 * self.moisture + 0.75 * here_wet
                wetness = wetness * (1.0 - 0.45 * self.vegetation)

                if self.slope(r, c) > self.fail_slope and wetness > self.fail_wetness:
                    taken = self.soil[r][c] * self.fail_fraction
                    self.soil[r][c] -= taken
                    self.debris[r][c] += taken

    def lowest_neighbour(self, r, c):
        # D8: of the 8 neighbours, go to the lowest one
        best = None
        low = self.surface(r, c)
        for rr, cc, dist in self.around(r, c):
            if self.surface(rr, cc) < low:
                low = self.surface(rr, cc)
                best = (rr, cc)
        return best

    def move_down(self):
        # work on copies, so a cell never reads a neighbour already updated
        new_water = copy_grid(self.water)
        new_debris = copy_grid(self.debris)

        for r in range(self.rows):
            for c in range(self.cols):
                if self.water[r][c] < 0.01 and self.debris[r][c] < 0.01:
                    continue
                target = self.lowest_neighbour(r, c)
                if target is None:
                    continue
                rr, cc = target

                moved = self.water[r][c] * self.water_flow
                new_water[r][c] -= moved
                new_water[rr][cc] += moved

                flow = self.debris_flow
                moved = self.debris[r][c] * flow
                new_debris[r][c] -= moved
                new_debris[rr][cc] += moved

        self.water = new_water
        self.debris = new_debris

    def drop(self):
        # on flat ground half of it stays and raises the ground under it
        for r in range(self.rows):
            for c in range(self.cols):
                if self.debris[r][c] <= 0:
                    continue
                if self.slope(r, c) < self.deposit_slope:
                    stay = self.debris[r][c] * 0.5
                elif self._rain < 0.10:
                    # the rain stopped: mud that is still lying around sets
                    stay = self.debris[r][c] * 0.12
                else:
                    continue
                self.debris[r][c] -= stay
                self.soil[r][c] += stay
                self.elev[r][c] += stay * 0.25

    # -------------------------------------------------------------- numbers
    def risk_score(self):
        total = 0.0
        for r in range(1, self.rows - 1):
            for c in range(1, self.cols - 1):
                total += self.slope(r, c)
        mean_slope = total / ((self.rows - 2) * (self.cols - 2))

        slope_part = min(mean_slope / 0.8, 1.0)
        score = (0.30 * self.moisture + 0.30 * slope_part
                 + 0.25 * self._rain + 0.15 * (1.0 - self.vegetation))
        return round(score * 100, 1)

    def forecast(self, steps=60, rain=None):
        """Run the same state forward on a copy, and report what happens.

        Returns (first_failure_step, peak_area, damage). 0 means "stable within
        the horizon". The real run is put back afterwards, so calling this does
        not disturb the simulation.
        """
        if rain is None:
            rain = self._rain

        # keep a copy of everything step() touches
        water = copy_grid(self.water)
        debris = copy_grid(self.debris)
        soil = copy_grid(self.soil)
        elev = copy_grid(self.elev)
        moisture = self.moisture
        old_rain = self._rain

        self._rain = rain
        start = self.stats()["volume"]      # material that is already moving
        first = 0
        peak_area = 0
        for i in range(steps):
            self.step()
            stats = self.stats()
            if first == 0 and stats["volume"] > start + 1.0:
                first = i + 1
            if stats["affected"] > peak_area:
                peak_area = stats["affected"]
        hurt = self.damage()

        # put the real state back
        self.water = water
        self.debris = debris
        self.soil = soil
        self.elev = elev
        self.moisture = moisture
        self._rain = old_rain
        return first, peak_area, hurt

    def risk_label(self):
        score = self.risk_score()
        if score <= 30:
            return "LOW"
        if score <= 60:
            return "MODERATE"
        if score <= 80:
            return "HIGH"
        return "VERY HIGH"

    def damage(self):
        safe = damaged = destroyed = 0
        for r, c in self.houses:
            depth = self.debris[r][c]
            if depth < 0.10:
                safe += 1
            elif depth < 0.40:
                damaged += 1
            else:
                destroyed += 1
        return {"safe": safe, "damaged": damaged, "destroyed": destroyed}

    def stats(self):
        volume = 0.0
        affected = 0
        for r in range(self.rows):
            for c in range(self.cols):
                if self.debris[r][c] > 0.05:
                    affected += 1
                volume += self.debris[r][c]
        return {"volume": volume, "affected": affected, "damage": self.damage()}
