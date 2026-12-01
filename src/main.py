import argparse
import time

from debris_field import DebrisField
from rain_source import MotionSource, StormSignal
from visualise import bar, enable_ansi, render


CASES = [("healthy", 0.30, 0.90, 0.30),
         ("deforested", 0.50, 0.20, 0.50),
         ("extreme", 0.80, 0.20, 0.90)]


def compare(frames):
    print(f"{'scenario':<11}{'risk':>6}  {'label':<10}{'peak':>9}{'area':>6}"
          f"{'safe':>6}{'hurt':>6}{'lost':>6}")
    for name, moisture, vegetation, rain in CASES:
        field = DebrisField(20, 52, moisture=moisture,
                            vegetation=vegetation, seed=11)
        peak = 0.0
        for i in range(frames):
            field.rain = rain
            field.step()
            if field.stats()["volume"] > peak:
                peak = field.stats()["volume"]
        hurt = field.damage()
        print(f"{name:<11}{field.risk_score():>6.1f}  {field.risk_label():<10}"
              f"{peak:>9.2f}{field.stats()['affected']:>6}"
              f"{hurt['safe']:>6}{hurt['damaged']:>6}{hurt['destroyed']:>6}")


def build_source(name, gain, preview, split):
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
    ap.add_argument("--rain", type=float, default=0.0)
    ap.add_argument("--gain", type=float, default=1.0)
    ap.add_argument("--split", type=float, default=0.6)
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--compare", action="store_true")
    args = ap.parse_args()

    if args.compare:
        compare(args.frames or 120)
        return

    enable_ansi()
    source = build_source(args.source, args.gain, args.preview, args.split)
    field = DebrisField(args.rows, args.cols,
                        moisture=args.moisture, vegetation=args.vegetation)

    frame = 0
    blocked = 0
    guess = (0, 0, {"safe": 0, "damaged": 0, "destroyed": 0})
    try:
        while args.frames == 0 or frame < args.frames:
            rain_from_source, material = source.read_features()

            if args.source == "storm":
                field.rain = rain_from_source
                field.material = 0.0
            else:
                field.rain = args.rain
                field.material = material

            if frame % 10 == 0:
                guess = field.forecast(60, field.rain)

            if source.event == "blocked":
                blocked += 1
            else:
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
