import math
import random
import time


class SignalSource:
    name = "base"
    scene = "none"

    def read(self):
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

    def read(self):
        t = time.time() - self.start
        build = 0.5 + 0.45 * math.sin(2 * math.pi * t / self.period_s - 1.2)
        wobble = 0.12 * math.sin(2 * math.pi * t * 2.3)
        self.drift = max(0.05, min(0.6, self.drift + random.uniform(-0.01, 0.01)))
        if random.random() < 0.01:
            self.burst = random.uniform(0.2, 0.5)
        self.burst = self.burst * 0.93
        raw = build * 0.7 + self.drift * 0.2 + wobble + self.burst
        return max(0.0, min(1.0, raw))


class MotionSource(SignalSource):
    name = "camera"

    def __init__(self, index=0, gain=8.0, split=0.45):
        import cv2

        self.cv2 = cv2
        self.cap = cv2.VideoCapture(index)
        if not self.cap.isOpened():
            raise RuntimeError(f"camera {index} did not open")
        self.gain = gain
        self.split = split
        self.prev = None
        self.scene = "idle"

    def read(self):
        ok, frame = self.cap.read()
        if not ok:
            return 0.0
        grey = self.cv2.cvtColor(frame, self.cv2.COLOR_BGR2GRAY)
        grey = self.cv2.GaussianBlur(grey, (7, 7), 0)
        if self.prev is None:
            self.prev = grey
            return 0.0

        diff = self.cv2.absdiff(self.prev, grey)
        self.prev = grey

        # only the lower part counts: the top is a plant, a hand, the ceiling
        half = int(grey.shape[0] * self.split)
        motion = float(diff[half:, :].mean()) / 255.0
        material = min(motion / 0.02 * self.gain, 1.0)
        if material < 0.15:
            material = 0.0
        self.scene = "moving" if material > 0 else "idle"
        return material

    def probe(self):
        for _ in range(8):
            self.read()

    def close(self):
        self.cap.release()
