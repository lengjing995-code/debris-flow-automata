import os
import sys

RESET = "\033[0m"
DIM = "\033[2m"
RED = "\033[91m"
CYAN = "\033[96m"
WHITE = "\033[97m"
RAMP = " .:-=+*#%@"


def enable_ansi():
    if os.name == "nt":
        os.system("")


def bar(value, width=20):
    full = int(round(value * width))
    return "[" + "|" * full + " " * (width - full) + "]"


def render(field, header):
    low = min(field.surface(r, c) for r in range(field.rows) for c in range(field.cols))
    high = max(field.surface(r, c) for r in range(field.rows) for c in range(field.cols))
    span = max(high - low, 0.001)
    lines = list(header) + ["+" + "-" * field.cols + "+"]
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
    lines.append(f"{DIM}risk {field.risk_score():5.1f} {field.risk_label():<9}"
                 f"debris {stats['volume']:6.2f}  area {stats['affected']:3d}"
                 f"  houses {hurt['safe']}/{hurt['damaged']}/{hurt['destroyed']}{RESET}")
    lines.append(DIM + "H house   D debris   ~ water" + RESET)
    sys.stdout.write("\033[H\033[0J" + "\n".join(lines) + "\n")
    sys.stdout.flush()
