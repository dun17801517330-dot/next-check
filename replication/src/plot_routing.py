"""Render the README interval plot from the frozen estimates, using stdlib only."""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "replication" / "data" / "v03" / "robust.json"
OUTPUT = ROOT / "docs" / "routing.svg"


def render():
    estimates = json.loads(DATA.read_text(encoding="utf-8"))
    rows = [
        ("Initial error rate", "All 57 subjects", estimates["all"]["error"]),
        ("Initial error rate", "Excluding high-school math", estimates["without_hs_math"]["error"]),
        ("Disagreement rate", "All 57 subjects", estimates["all"]["change"]),
    ]
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="920" height="344" viewBox="0 0 920 344" role="img" aria-labelledby="title desc">',
        '<title id="title">Accuracy gain from routing by historical net gain</title>',
        '<desc id="desc">Percentage point differences and 95% bootstrap intervals. '
        'The last two intervals include zero.</desc>',
        '<rect width="920" height="344" rx="12" fill="#f7f9fc"/>',
        '<g font-family="Arial, sans-serif" fill="#163349">',
        '<text x="28" y="40" font-size="23" font-weight="bold">Routing by historical net gain</text>',
        '<text x="28" y="65" font-size="15" fill="#456070">Accuracy difference in percentage points · 95% bootstrap intervals</text>',
        '<text x="28" y="101" font-size="13" font-weight="bold" fill="#456070">COMPARISON RULE</text>',
        '<text x="890" y="101" text-anchor="end" font-size="13" font-weight="bold" fill="#456070">ESTIMATE [95% INTERVAL]</text>',
    ]

    def x(value):
        if not -0.5 <= value <= 2:
            raise ValueError("Estimate outside the frozen plot range")
        return f"{340 + value * 152:.2f}"

    def number(value):
        return f"{value:+.2f}".replace("-", "−")

    for mark in (-0.5, 0, 0.5, 1, 1.5, 2):
        stroke = "#617e91" if mark == 0 else "#dce4ea"
        label = str(mark).replace("-", "−")
        parts.append(f'<path d="M{x(mark)} 115 V300" stroke="{stroke}"/>')
        parts.append(f'<text x="{x(mark)}" y="322" text-anchor="middle" font-size="14">{label}</text>')

    for i, (rule, scope, record) in enumerate(rows):
        y = 142 + i * 64
        center = record["gap"]
        low, high = record["interval"]
        color = "#006f69" if i == 0 else "#345e91"
        parts.extend([
            f'<text x="28" y="{y-2}" font-size="17" font-weight="bold">{rule}</text>',
            f'<text x="28" y="{y+17}" font-size="14" fill="#456070">{scope}</text>',
            f'<path d="M{x(low)} {y} H{x(high)} M{x(low)} {y-6} v12 M{x(high)} {y-6} v12" stroke-width="2.5" stroke="{color}"/>',
            f'<circle cx="{x(center)}" cy="{y}" r="6.5" fill="{color}"/>',
            f'<text x="890" y="{y+6}" text-anchor="end" font-family="monospace" font-size="15">'
            f'{number(center)} [{number(low)}, {number(high)}]</text>',
        ])
    return "\n".join(parts + ["</g>", "</svg>", ""])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    if parser.parse_args().check:
        if OUTPUT.read_text(encoding="utf-8") != render():
            raise SystemExit("Regenerate the routing figure with plot_routing.py")
    else:
        OUTPUT.write_text(render(), encoding="utf-8", newline="\n")
