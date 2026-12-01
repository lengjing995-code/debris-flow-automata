import math
import random


def make_grid(rows, cols, value=0.0):
    grid = []
    for r in range(rows):
        row = []
        for c in range(cols):
            row.append(value)
        grid.append(row)
    return grid


def copy_grid(grid):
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

        self.fail_slope = 0.22
        self.fail_wetness = 0.55
        self.fail_fraction = 0.06
        self.water_flow = 0.65
        self.debris_flow = 0.45
        self.deposit_slope = 0.06
        # 1.0 of camera material adds this much debris per step, tuned by eye
        self.supply_gain = 0.6

        self.build_terrain()
        self.houses = []
        self.add_houses()

    def build_terrain(self):
        middle = self.cols / 2.0
        for r in range(self.rows):
            for c in range(self.cols):
                wall = 3.4 * (abs(c - middle) / middle) ** 1.7
                down = 0.45 * max(0, (self.rows - 4) - r)
                bump = 0.10 * math.sin(r * 0.8 + c * 1.3) + 0.05 * self.rng.random()
                self.elev[r][c] = wall + down + bump
                self.soil[r][c] = 0.5 + 0.5 * self.rng.random()

    def add_houses(self, count=6):
        count = min(count, self.rows - 3)
        if count <= 0:
            return
        for r in sorted(self.rng.sample(range(2, self.rows - 1), count)):
            c = self.cols // 2 + self.rng.choice([-2, -1, 0, 1, 2])
            self.houses.append((r, c))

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
        # what the camera sees moving: mud, soil and stones together
        return self._material

    @material.setter
    def material(self, value):
        if not 0.0 <= value <= 1.0:
            raise ValueError("material must be 0..1")
        self._material = value

    def step(self):
        self.add_rain()
        self.add_observed()
        self.check_slope()
        self.move_down()
        self.drop()

    def add_rain(self):
        head = max(2, self.rows // 4)
        for r in range(head):
            for c in range(self.cols):
                self.water[r][c] += 0.15 * self._rain * (1.0 - 0.35 * self.vegetation)
        soak = 0.008 * (1.0 - 0.5 * self.vegetation)
        wet = self.moisture + soak * self._rain - 0.002 * (1.0 - self._rain)
        self.moisture = min(1.0, max(0.0, wet))

    def add_observed(self):
        if self._material <= 0.0:
            return
        row = max(1, self.rows // 3)
        mid = self.cols // 2
        for c in range(max(0, mid - 2), min(self.cols, mid + 2)):
            self.debris[row][c] += self.supply_gain * self._material

    def around(self, r, c):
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
        return self.elev[r][c] + self.soil[r][c] + self.debris[r][c]

    def slope(self, r, c):
        here = self.surface(r, c)
        steepest = 0.0
        for rr, cc, dist in self.around(r, c):
            drop = (here - self.surface(rr, cc)) / dist
            if drop > steepest:
                steepest = drop
        return steepest

    def check_slope(self):
        for r in range(self.rows):
            for c in range(self.cols):
                if self.soil[r][c] <= 0.05:
                    continue
                here_wet = min(self.water[r][c] / 0.40, 1.0)
                wetness = 0.25 * self.moisture + 0.75 * here_wet
                wetness = wetness * (1.0 - 0.45 * self.vegetation)
                if self.slope(r, c) > self.fail_slope and wetness > self.fail_wetness:
                    taken = self.soil[r][c] * self.fail_fraction
                    self.soil[r][c] -= taken
                    self.debris[r][c] += taken

    def lowest_neighbour(self, r, c):
        best = None
        low = self.surface(r, c)
        for rr, cc, dist in self.around(r, c):
            if self.surface(rr, cc) < low:
                low = self.surface(rr, cc)
                best = (rr, cc)
        return best

    def move_down(self):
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
                moved = self.debris[r][c] * self.debris_flow
                new_debris[r][c] -= moved
                new_debris[rr][cc] += moved
        self.water = new_water
        self.debris = new_debris

    def drop(self):
        for r in range(self.rows):
            for c in range(self.cols):
                if self.debris[r][c] <= 0:
                    continue
                if self.slope(r, c) < self.deposit_slope:
                    stay = self.debris[r][c] * 0.5
                elif self._rain < 0.10:
                    stay = self.debris[r][c] * 0.12
                else:
                    continue
                self.debris[r][c] -= stay
                self.soil[r][c] += stay
                self.elev[r][c] += stay * 0.25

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

    def risk_label(self):
        score = self.risk_score()
        if score <= 30:
            return "LOW"
        if score <= 60:
            return "MODERATE"
        if score <= 80:
            return "HIGH"
        return "VERY HIGH"

    def stats(self):
        volume = 0.0
        affected = 0
        for r in range(self.rows):
            for c in range(self.cols):
                if self.debris[r][c] > 0.05:
                    affected += 1
                volume += self.debris[r][c]
        safe = damaged = destroyed = 0
        for r, c in self.houses:
            depth = self.debris[r][c]
            if depth < 0.10:
                safe += 1
            elif depth < 0.40:
                damaged += 1
            else:
                destroyed += 1
        hurt = {"safe": safe, "damaged": damaged, "destroyed": destroyed}
        return {"volume": volume, "affected": affected, "damage": hurt}

    def forecast(self, steps=60, rain=None):
        if rain is None:
            rain = self._rain
        keep = (copy_grid(self.water), copy_grid(self.debris),
                copy_grid(self.soil), copy_grid(self.elev), self.moisture)
        start = self.stats()["volume"]
        old = self._rain
        self._rain = rain
        first = peak = 0
        for i in range(steps):
            self.step()
            now = self.stats()
            if first == 0 and now["volume"] > start + 1.0:
                first = i + 1
            if now["affected"] > peak:
                peak = now["affected"]
        hurt = now["damage"]
        self.water, self.debris, self.soil, self.elev, self.moisture = keep
        self._rain = old
        return first, peak, hurt
