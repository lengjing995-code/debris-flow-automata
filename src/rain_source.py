"""Where the signal comes from.

Two sources, same interface: read_features() returns (rain, gust).

    MotionSource  camera, looks at the lower half of the frame
    StormSignal   no camera, a made up storm

Both also have `event`, so the program can tell "the slope really moved" from
"something hit the camera".
"""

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
    """Base class. Every source looks the same from outside."""

    name = "base"
    event = "none"
    scene = "none"
    ascii_lines = []

    def read_features(self):
        raise NotImplementedError

    def close(self):
        pass


class StormSignal(SignalSource):
    """A made up storm, for when there is no camera."""

    name = "made up storm"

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
    """Movement in the lower half of the picture stands in for a failing slope.

    The image is cut in two. Movement at the bottom counts as the ground
    shifting. Movement at the top (a plant, a hand) is measured but ignored.
    """

    name = "camera"

    RAMP = "@%#*+=-:. "

    def __init__(self, index=0, gain=8.0, shock=0.12, preview=False, split=0.6):
        import cv2

        self.cv2 = cv2
        self.cap = cv2.VideoCapture(index)
        if not self.cap.isOpened():
            raise RuntimeError(f"camera {index} did not open")

        self.gain = gain
        self.shock = shock
        self.prev = None
        self.preview = preview
        self.split = split      # where the frame is cut: 0.6 = bottom 40% is the slope
        self.warned = False
        self.ascii_lines = []
        self.recent = []          # recent ground motion
        self.recent_up = []       # recent upper-half motion
        self.scene = "idle"       # what the four states say
        self.cool = 0

    def look(self):
        # how much changed at the bottom, at the top, and in the whole frame
        ok, frame = self.cap.read()
        if not ok:
            return 0.0, 0.0, 0.0

        grey = self.cv2.cvtColor(frame, self.cv2.COLOR_BGR2GRAY)
        grey = self.cv2.GaussianBlur(grey, (7, 7), 0)
        if self.prev is None:
            self.prev = grey
            return 0.0, 0.0, 0.0

        diff = self.cv2.absdiff(self.prev, grey)
        self.prev = grey

        half = int(grey.shape[0] * self.split)
        bottom = float(diff[half:, :].mean()) / 255.0
        top = float(diff[:half, :].mean()) / 255.0
        whole = float(diff.mean()) / 255.0

        if self.preview:
            # show what the camera sees, with the line the model uses
            shot = frame.copy()
            self.cv2.line(shot, (0, half), (shot.shape[1], half), (0, 255, 0), 2)
            self.cv2.putText(shot, "below this line = the slope", (10, half + 25),
                             self.cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
            self.ascii_lines = self.to_ascii(grey, self.split)

        return bottom, top, whole

    def to_ascii(self, grey, split, width=40, height=8):
        """Draw what the camera sees as characters, so no window is needed."""
        small = self.cv2.resize(grey, (width, height))
        small = self.cv2.normalize(small, None, 0, 255, self.cv2.NORM_MINMAX)
        lines = []
        for i, row in enumerate(small):
            text = ""
            for value in row:
                index = int(int(value) / 256 * len(self.RAMP))
                text += self.RAMP[min(index, len(self.RAMP) - 1)]
            lines.append(text)
        # mark the line the model uses as the boundary
        cut = int(height * split) - 1
        if cut < 0:
            cut = 0
        lines.insert(cut, "-" * width + "  <- slope below this line")

        # if every character came out the same, the lens is probably covered
        marks = set("".join(lines[i] for i in (0, 1, height)))
        if len(marks) <= 2:
            lines.insert(0, "(camera image is flat - check the lens or the light)")
        return lines

    def probe(self):
        # read a few frames first, so the first picture is not taken as motion
        for _ in range(8):
            self.look()

    def read_features(self):
        bottom, top, whole = self.look()

        # only the lower half matters: that is material on the move.
        # the upper half is foliage, hands, ceilings - noise, so leave it out.
        flow = min(bottom / 0.02 * self.gain, 1.0)
        if flow < 0.15:
            flow = 0.0        # camera noise, exposure drift, a person sitting down
        rain = 0.0

        # look at the past BEFORE this frame, so this frame cannot vote for itself
        down_before = False
        for value in self.recent[-12:]:
            if value > 0.005:
                down_before = True
        up_before = False
        for value in self.recent_up[-12:]:
            if value > 0.005:
                up_before = True

        self.recent.append(bottom)
        self.recent_up.append(top)
        if len(self.recent) > 24:
            self.recent.pop(0)
            self.recent_up.pop(0)

        self.event = "none"
        if self.cool > 0:
            self.cool -= 1

        if whole > self.shock:
            # the whole picture jumped: which half led?
            if self.cool == 0:
                if down_before:
                    self.scene = "flow"        # ground moved first, then everything
                    self.event = "ground"
                else:
                    self.scene = "camera_hit"  # top moved first: the device was hit
                    self.event = "blocked"
                self.cool = 30
        elif bottom > 0.005 and top < 0.005:
            self.scene = "slope moving"        # the warning sign, ground only
        elif top > 0.005 and bottom < 0.005:
            self.scene = "quiet"               # foliage moving, ground still
        elif bottom > 0.005 and top > 0.005:
            self.scene = "both moving"
        else:
            self.scene = "idle"

        return rain, flow

    def close(self):
        self.cap.release()
        try:
            self.cv2.destroyAllWindows()
        except Exception:
            pass
