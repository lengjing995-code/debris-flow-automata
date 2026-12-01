import math
import random
import time


def clamp(value, low, high):
    if value < low:
        return low
    if value > high:
        return high
    return value


class SignalSource:
    name = "base"
    event = "none"
    scene = "none"

    def read_features(self):
        raise NotImplementedError

    def close(self):
        pass


class StormSignal(SignalSource):
    name = "storm"

    def __init__(self, period_s=24.0):
        self.period_s = period_s
        self.start = time.time()
        self.drift = 0.2
        self.burst = 0.0
        self.scene = "synthetic"

    def read_features(self):
        t = time.time() - self.start
        build = 0.5 + 0.45 * math.sin(2 * math.pi * t / self.period_s - 1.2)
        wobble = 0.12 * math.sin(2 * math.pi * t * 2.3)
        self.drift = clamp(self.drift + random.uniform(-0.01, 0.01), 0.05, 0.6)
        if random.random() < 0.01:
            self.burst = random.uniform(0.2, 0.5)
        self.burst = self.burst * 0.93
        rain = clamp(build * 0.7 + self.drift * 0.2 + wobble + self.burst, 0.0, 1.0)
        return rain, 0.0


class MotionSource(SignalSource):
    name = "camera"

    def __init__(self, index=0, gain=8.0, shock=0.12, split=0.6):
        import cv2

        self.cv2 = cv2
        self.cap = cv2.VideoCapture(index)
        if not self.cap.isOpened():
            raise RuntimeError(f"camera {index} did not open")
        self.gain = gain
        self.shock = shock
        self.split = split
        self.prev = None
        self.recent = []
        self.cool = 0

    def look(self):
        ok, frame = self.cap.read()
        if not ok:
            return 0.0, 0.0
        grey = self.cv2.cvtColor(frame, self.cv2.COLOR_BGR2GRAY)
        grey = self.cv2.GaussianBlur(grey, (7, 7), 0)
        if self.prev is None:
            self.prev = grey
            return 0.0, 0.0
        diff = self.cv2.absdiff(self.prev, grey)
        self.prev = grey
        half = int(grey.shape[0] * self.split)
        return float(diff[half:, :].mean()) / 255.0, float(diff.mean()) / 255.0

    def probe(self):
        for _ in range(8):
            self.look()

    def read_features(self):
        bottom, whole = self.look()
        material = min(bottom / 0.02 * self.gain, 1.0)
        if material < 0.15:
            material = 0.0

        self.recent.append(bottom)
        if len(self.recent) > 24:
            self.recent.pop(0)
        was_moving = False
        for value in self.recent[-12:]:
            if value > 0.005:
                was_moving = True

        self.event = "none"
        if self.cool > 0:
            self.cool -= 1
        elif whole > self.shock:
            self.scene = "flow" if was_moving else "camera hit"
            self.event = "ground" if was_moving else "blocked"
            self.cool = 30
        elif bottom > 0.005:
            self.scene = "slope moving"
        else:
            self.scene = "idle"
        return 0.0, material

    def close(self):
        self.cap.release()
