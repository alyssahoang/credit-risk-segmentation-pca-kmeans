"""Draw the README charts (light and dark SVG) from outputs/*.csv.

    python make_charts.py        (run check_segments.py first)
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent
THEMES = {
    "light": dict(bg="#ffffff", ink="#191919", soft="#666666", a="#257de0", b="#f47230", mute="#b8bec6"),
    "dark": dict(bg="#0d1117", ink="#efefef", soft="#9c9c9c", a="#338ced", b="#e76624", mute="#565d66"),
}
FONT = "-apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"
read = lambda n: pd.read_csv(ROOT / "outputs" / f"{n}.csv")


def txt(x, y, s, t, size=15, color="ink", anchor="start", weight=400):
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}" font-weight="{weight}" stroke="{t["bg"]}" stroke-width="4" paint-order="stroke" fill="{t[color]}">{s}</text>'


def head(t, H, title, sub):
    return [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 {H}" width="960" height="{H}" font-family="{FONT}" role="img"><title>{title}</title>',
            f'<rect width="960" height="{H}" fill="{t["bg"]}"/>', txt(24, 38, title, t, 22, weight=600), txt(24, 62, sub, t, 15, "soft")]


def segments(t):
    d, avg = read("segments"), (read("segments").late * read("segments").share).sum()
    L, T, row, sc = 300, 112, 48, lambda v: 300 + v / 0.16 * 540
    o = head(t, T + row * len(d) + 18, "The four segments have almost the same late-payment rate", "Share of accounts at least once 30 or more days late. The line is the 95% range")
    o += [f'<line x1="{sc(avg):.1f}" y1="{T - 12}" x2="{sc(avg):.1f}" y2="{T + row * len(d) - 4}" stroke="{t["mute"]}" stroke-dasharray="4 4"/>', txt(sc(avg), T - 18, f"average {avg:.1%}", t, 13, "soft", "middle")]
    for i, r in enumerate(d.itertuples()):
        y = T + i * row + 20
        o += [txt(L - 14, y + 5, r.segment, t, 15, "ink", "end"), f'<line x1="{sc(r.late_low):.1f}" y1="{y}" x2="{sc(r.late_high):.1f}" y2="{y}" stroke="{t["a"]}" stroke-width="3" stroke-linecap="round"/>',
              f'<circle cx="{sc(r.late):.1f}" cy="{y}" r="7" fill="{t["a"]}" stroke="{t["bg"]}" stroke-width="2"/>', txt(sc(r.late_high) + 14, y + 5, f"{r.late:.1%}", t, 15, weight=600)]
    o.append(f'<line x1="{L}" y1="{T - 6}" x2="{L}" y2="{T + row * len(d)}" stroke="{t["mute"]}"/></svg>')
    return "\n".join(o) + "\n"


def months(t):
    d = read("late_by_months")
    L, T, row = 150, 92, 44
    o = head(t, T + row * len(d) + 14, "The longer an account is watched, the more often it has been late", "Share of accounts at least once 30 or more days late, by months in the data. Number of accounts in brackets")
    for i, r in enumerate(d.itertuples()):
        y, e = T + i * row + 11, L + r.late / 0.2 * 600
        o += [txt(L - 14, y + 16, r.months_observed, t, 15, "ink", "end"), f'<path d="M{L},{y} H{e - 4:.1f} Q{e:.1f},{y} {e:.1f},{y + 4} V{y + 18} Q{e:.1f},{y + 22} {e - 4:.1f},{y + 22} H{L} Z" fill="{t["b"] if i in (0, len(d) - 1) else t["mute"]}"/>',
              txt(e + 10, y + 16, f"{r.late:.0%} ({r.accounts:,})", t, 15, weight=600 if i in (0, len(d) - 1) else 400)]
    o.append(f'<line x1="{L}" y1="{T}" x2="{L}" y2="{T + row * len(d)}" stroke="{t["mute"]}"/></svg>')
    return "\n".join(o) + "\n"


for name, theme in THEMES.items():
    for k, f in (("segments", segments), ("late-by-months", months)):
        (ROOT / "assets" / f"{k}-{name}.svg").write_text(f(theme), encoding="utf8", newline="\n")
