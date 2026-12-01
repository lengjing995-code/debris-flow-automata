"""Draw the valley in the terminal.

    H  house      D  moving debris      ~  surface water
    . : - = + * # % @   ground height, low to high
"""

import os
import sys

RESET = "\033[0m"
DIM = "\033[2m"
RED = "\033[91m"
CYAN = "\033[96m"
AMBER = "\033[33m"
WHITE = "\033[97m"
RAMP = " .:-=+*#%@"


def enable_ansi():
    if os.name == "nt":
        os.system("")


def clear():
    sys.stdout.write("\033[H\033[0J")
    sys.stdout.flush()


def bar(value, width=20):
    full = int(round(value * width))
    return "[" + "|" * full + " " * (width - full) + "]"


def render(field, header):
    # find the lowest and highest point first, so the shades use the full range
    low = high = None
    for r in range(field.rows):
        for c in range(field.cols):
            h = field.surface(r, c)
            if low is None or h < low:
                low = h
            if high is None or h > high:
                high = h
    span = max(high - low, 0.001)

    lines = list(header)
    lines.append("+" + "-" * field.cols + "+")

    for r in range(field.rows):
        row = []
        for c in range(field.cols):
            if (r, c) in field.houses:
                row.append(WHITE + "H" + RESET)
            elif field.debris[r][c] > 0.05:
                row.append(RED + "D" + RESET)
            elif field.water[r][c] > 0.35:
                row.append(CYAN + "~" + RESET)
            else:
                i = int((field.surface(r, c) - low) / span * 9.99)
                row.append(DIM + RAMP[i] + RESET)
        lines.append("|" + "".join(row) + "|")

    lines.append("+" + "-" * field.cols + "+")

    stats = field.stats()
    hurt = stats["damage"]
    score = field.risk_score()
    colour = AMBER if score > 60 else DIM
    lines.append(f"{DIM}risk{RESET} {colour}{score:5.1f} {field.risk_label():<9}{RESET}"
                 f"{DIM}debris {stats['volume']:6.2f}   area {stats['affected']:3d}"
                 f"   houses safe {hurt['safe']} / hurt {hurt['damaged']}"
                 f" / lost {hurt['destroyed']}{RESET}")
    lines.append(DIM + "H house   D debris   ~ water" + RESET)

    clear()
    sys.stdout.write("\n".join(lines) + "\n")
    sys.stdout.flush()
