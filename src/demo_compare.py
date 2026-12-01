"""Run the three scenarios without drawing anything, and print the numbers.

    python src/demo_compare.py
"""

import argparse

from debris_field import DebrisField

CASES = [
    ("healthy", 0.30, 0.90, 0.30),
    ("deforested", 0.50, 0.20, 0.50),
    ("extreme", 0.80, 0.20, 0.90),
]


def run(moisture, vegetation, rain, frames):
    field = DebrisField(20, 52, moisture=moisture, vegetation=vegetation, seed=11)
    first = None
    peak = 0.0
    for i in range(frames):
        field.rain = rain
        field.step()
        stats = field.stats()
        if stats["volume"] > peak:
            peak = stats["volume"]
        if first is None and stats["volume"] > 0.01:
            first = i + 1
    return field, peak, first


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", type=int, default=120)
    args = ap.parse_args()

    print(f"{'scenario':<11}{'moist':>6}{'veg':>6}{'rain':>6}{'risk':>7}"
          f"  {'label':<10}{'peak':>9}{'area':>6}{'safe':>6}{'hurt':>6}{'lost':>6}")
    print("-" * 84)

    for name, moisture, vegetation, rain in CASES:
        field, peak, first = run(moisture, vegetation, rain, args.frames)
        hurt = field.damage()
        when = f"frame {first}" if first else "never"
        print(f"{name:<11}{moisture:>6.2f}{vegetation:>6.2f}{rain:>6.2f}"
              f"{field.risk_score():>7.1f}  {field.risk_label():<10}"
              f"{peak:>9.2f}{field.stats()['affected']:>6}"
              f"{hurt['safe']:>6}{hurt['damaged']:>6}{hurt['destroyed']:>6}"
              f"   first fail {when}")


if __name__ == "__main__":
    main()
