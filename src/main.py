"""Rain and camera motion drive a debris flow.

    python src/main.py                 camera watches the lower half
    python src/main.py --source storm  no camera needed
    python src/main.py --frames 300    stop after 300 frames
"""

import argparse
import time

from debris_field import DebrisField
from rain_source import MotionSource, StormSignal
from visualise import bar, enable_ansi, render


def build_source(name, gain, preview=False, split=0.6):
    if name == "storm":
        return StormSignal()
    try:
        src = MotionSource(gain=gain, preview=preview, split=split)
        src.probe()
        print("[camera: move something in the lower half - that is the slope]")
        time.sleep(1.0)
        return src
    except Exception as error:
        print(f"[camera failed: {error}] using the made up storm instead")
        return StormSignal()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", default="motion", choices=["motion", "storm"])
    ap.add_argument("--frames", type=int, default=0)
    ap.add_argument("--rows", type=int, default=20)
    ap.add_argument("--cols", type=int, default=52)
    ap.add_argument("--fps", type=float, default=6.0)
    ap.add_argument("--moisture", type=float, default=0.45)
    ap.add_argument("--vegetation", type=float, default=0.35)
    ap.add_argument("--gain", type=float, default=1.0)
    ap.add_argument("--split", type=float, default=0.6,
                    help="where the frame is cut: 0.6 = the bottom 40%% is the slope")
    ap.add_argument("--rain", type=float, default=0.0,
                    help="background rainfall 0..1 (the weather of this scenario)")
    ap.add_argument("--preview", action="store_true", help="show the camera window")
    args = ap.parse_args()

    enable_ansi()
    source = build_source(args.source, args.gain, args.preview, args.split)
    field = DebrisField(args.rows, args.cols,
                        moisture=args.moisture, vegetation=args.vegetation)

    frame = 0
    blocked = 0
    guess = (0, 0, {"safe": 0, "damaged": 0, "destroyed": 0})
    try:
        while args.frames == 0 or frame < args.frames:
            rain_from_source, flow = source.read_features()

            # this is the only way the signal gets into the model:
            # the camera supplies what it sees moving, rainfall is the scenario
            if args.source == "storm":
                field.rain = rain_from_source
                field.material = 0.0
            else:
                field.rain = args.rain
                field.material = flow
            rain = field.rain

            # every 10 frames, look ahead on a copy and report the outlook
            if frame % 10 == 0:
                guess = field.forecast(60, rain)

            if source.event == "blocked":
                blocked += 1        # something hit the camera, do not simulate
            else:
                field.step()

            head = [
                f"DEBRIS FLOW  frame {frame}  source: {source.name}"
                f"  scene: {source.scene}",
                f"rain {bar(rain)} {rain:.2f} (set)   material {bar(flow, 10)} {flow:.2f} (camera)"
                f"  moisture {field.moisture:.2f}  plants {field.vegetation:.2f}",
            ]
            # every 10 frames, look ahead on a copy and report the outlook
            if frame % 10 == 0:
                guess = field.forecast(60, rain)

            first, area, hurt = guess
            if first == 0:
                head.append("forecast: stable for the next 10 s")
            elif area == 0:
                head.append(f"forecast: first movement in {first / args.fps:.1f}s"
                            f"   houses lost {hurt['destroyed']}")
            else:
                head.append(f"forecast: failure in {first / args.fps:.1f}s"
                            f"   area ~{area} cells   houses lost {hurt['destroyed']}")

            if source.event == "blocked":
                head.append(f"!! CAMERA HIT - not a landslide, {blocked} frames skipped")
            elif source.event == "ground":
                head.append("!! FLOW REACHED THE LENS - ground moved first")

            if args.preview and source.ascii_lines:
                head.append("camera view:")
                head.extend(source.ascii_lines)

            render(field, head)

            frame += 1
            time.sleep(1.0 / args.fps)
    except KeyboardInterrupt:
        print(f"\nstopped at frame {frame}")
    finally:
        source.close()


if __name__ == "__main__":
    main()
