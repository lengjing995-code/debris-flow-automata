import argparse
import time

from debris_field import DebrisField
from rain_source import MotionSource, StormSignal
from visualise import bar, render


def build_source(name, gain, split):
    if name == "storm":
        return StormSignal()
    try:
        src = MotionSource(gain=gain, split=split)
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
    ap.add_argument("--rain", type=float, default=0.0)
    ap.add_argument("--gain", type=float, default=1.0)
    ap.add_argument("--split", type=float, default=0.45)
    args = ap.parse_args()

    source = build_source(args.source, args.gain, args.split)
    field = DebrisField(args.rows, args.cols,
                        moisture=args.moisture, vegetation=args.vegetation)

    frame = 0
    guess = (0, 0, {"safe": 0, "damaged": 0, "destroyed": 0})
    try:
        while args.frames == 0 or frame < args.frames:
            signal = source.read()

            if args.source == "storm":
                field.rain = signal
                field.material = 0.0
                material = 0.0
            else:
                field.rain = args.rain
                field.material = signal
                material = signal

            if frame % 10 == 0:
                guess = field.forecast(60, field.rain)

            field.step()

            head = [
                f"DEBRIS FLOW  frame {frame}  source: {source.name}"
                f"  scene: {source.scene}",
                f"rain {bar(field.rain)} {field.rain:.2f} (set)"
                f"   material {bar(material, 10)} {material:.2f} (camera)"
                f"   moisture {field.moisture:.2f}  plants {field.vegetation:.2f}",
            ]
            first, area, hurt = guess
            if first == 0:
                head.append("forecast: stable for the next 10 s")
            else:
                head.append(f"forecast: failure in {first / args.fps:.1f}s"
                            f"   area ~{area} cells"
                            f"   houses lost {hurt['destroyed']}")
            render(field, head)
            frame += 1
            time.sleep(1.0 / args.fps)
    except KeyboardInterrupt:
        print(f"\nstopped at frame {frame}")
    finally:
        source.close()


if __name__ == "__main__":
    main()
