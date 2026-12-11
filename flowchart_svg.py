#!/usr/bin/env python3
"""Turn a chart JSON into a self-drawing SVG that needs no JavaScript.

  python3 flowchart_svg.py charts/masry-visibility.json -o examples/masry-visibility.svg

GitHub READMEs strip scripts but still play CSS and SMIL animation inside an
SVG image, so this file draws the same way flowchart.js does: nodes pop in,
outlines and connectors draw like a pen, arrowheads land when a line arrives,
then dots travel along every edge. Light and dark mode follow the viewer.

The draw trick without measuring anything: pathLength="1" makes every path one
unit long, so stroke-dasharray:1 + stroke-dashoffset:1 -> 0 draws any shape.
Standard library only.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from xml.sax.saxutils import escape

OPPOSITE = {"bottom": "top", "top": "bottom", "right": "left", "left": "right"}


def shape_path(n: dict) -> str:
    x, y, w, h = n["x"], n["y"], n["w"], n["h"]
    l, r, t, b = x - w / 2, x + w / 2, y - h / 2, y + h / 2
    if n.get("shape") == "diamond":
        return f"M {x} {t} L {r} {y} L {x} {b} L {l} {y} Z"
    rad = h / 2 if n.get("shape") == "pill" else 10
    return (f"M {l + rad} {t} H {r - rad} A {rad} {rad} 0 0 1 {r} {t + rad} V {b - rad} "
            f"A {rad} {rad} 0 0 1 {r - rad} {b} H {l + rad} A {rad} {rad} 0 0 1 {l} {b - rad} "
            f"V {t + rad} A {rad} {rad} 0 0 1 {l + rad} {t} Z")


def port(n: dict, side: str) -> tuple[float, float]:
    return {"bottom": (n["x"], n["y"] + n["h"] / 2), "top": (n["x"], n["y"] - n["h"] / 2),
            "left": (n["x"] - n["w"] / 2, n["y"]), "right": (n["x"] + n["w"] / 2, n["y"])}[side]


def edge_points(a: dict, b: dict, e: dict) -> list[tuple[float, float]]:
    """Right-angle route as a list of corner points (same routing as flowchart.js)."""
    dx, dy = b["x"] - a["x"], b["y"] - a["y"]
    frm = e.get("from_side") or (("bottom" if dy > 0 else "top") if abs(dy) > abs(dx) else ("right" if dx > 0 else "left"))
    to = e.get("to_side") or OPPOSITE[frm]
    (x1, y1), (x2, y2) = port(a, frm), port(b, to)
    if frm in ("bottom", "top"):
        if to in ("top", "bottom"):
            my = (y1 + y2) / 2
            return [(x1, y1), (x2, y2)] if x1 == x2 else [(x1, y1), (x1, my), (x2, my), (x2, y2)]
        return [(x1, y1), (x1, y2), (x2, y2)]
    if to in ("left", "right"):
        mx = (x1 + x2) / 2
        return [(x1, y1), (x2, y2)] if y1 == y2 else [(x1, y1), (mx, y1), (mx, y2), (x2, y2)]
    return [(x1, y1), (x2, y1), (x2, y2)]


def points_to_d(pts) -> str:
    return "M " + " L ".join(f"{x:g} {y:g}" for x, y in pts)


def midpoint(pts):
    segs = list(zip(pts, pts[1:]))
    total = sum(math.dist(p, q) for p, q in segs)
    half = total / 2
    for p, q in segs:
        d = math.dist(p, q)
        if half <= d:
            f = half / d if d else 0
            return p[0] + (q[0] - p[0]) * f, p[1] + (q[1] - p[1]) * f
        half -= d
    return pts[-1]


def arrowhead(pts, size=7.0) -> str:
    (x1, y1), (x2, y2) = pts[-2], pts[-1]
    ang = math.atan2(y2 - y1, x2 - x1)
    left = (x2 - size * math.cos(ang - 0.45), y2 - size * math.sin(ang - 0.45))
    right = (x2 - size * math.cos(ang + 0.45), y2 - size * math.sin(ang + 0.45))
    return f"M {x2:g} {y2:g} L {left[0]:.1f} {left[1]:.1f} L {right[0]:.1f} {right[1]:.1f} Z"


STYLE = """
  :root { --bg:#ffffff; --ink:#111111; --muted:#666666; --node:#ffffff; --accent:#2563eb;
          --decision:#fff7e6; --decision-line:#d97706; }
  @media (prefers-color-scheme: dark) {
    :root { --bg:#0d1117; --ink:#e6edf3; --muted:#8b949e; --node:#161b22; --accent:#58a6ff;
            --decision:#2a1f0a; --decision-line:#f59e0b; } }
  .bg { fill: var(--bg); }
  text { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", system-ui, "Noto Sans Arabic", sans-serif; }
  .fill { fill: var(--node); }
  .outline, .line { fill: none; stroke: var(--ink); stroke-width: 1.6; stroke-linejoin: round;
                    stroke-dasharray: 1; stroke-dashoffset: 1; animation: draw var(--d) cubic-bezier(.65,0,.35,1) forwards; }
  .diamond .fill { fill: var(--decision); }
  .diamond .outline { stroke: var(--decision-line); }
  .pill .fill { fill: var(--ink); }
  .pill .label { fill: var(--bg); }
  .label { fill: var(--ink); font-size: 13px; font-weight: 600; }
  .sub { fill: var(--muted); font-size: 11px; font-weight: 400; }
  .head { fill: var(--ink); }
  .elabel { fill: var(--muted); font-size: 12px; font-style: italic; }
  .dot { fill: var(--accent); }
  .node { opacity: 0; transform-box: fill-box; transform-origin: center; transform: scale(.85);
          animation: pop .45s cubic-bezier(.34,1.56,.64,1) forwards; }
  .fade { opacity: 0; animation: fade .3s ease forwards; }
  @keyframes draw { to { stroke-dashoffset: 0; } }
  @keyframes pop { to { opacity: 1; transform: scale(1); } }
  @keyframes fade { to { opacity: 1; } }
  @media (prefers-reduced-motion: reduce) {
    .node, .fade { opacity: 1; transform: none; animation: none; }
    .outline, .line { stroke-dashoffset: 0; animation: none; }
    .dot { display: none; } }
"""


def render(chart: dict, step: float = 0.45) -> str:
    nodes = {n["id"]: n for n in chart["nodes"]}
    edges = chart["edges"]
    pad = chart.get("padding", 16)
    xs = [n["x"] - n["w"] / 2 for n in nodes.values()] + [n["x"] + n["w"] / 2 for n in nodes.values()]
    ys = [n["y"] - n["h"] / 2 for n in nodes.values()] + [n["y"] + n["h"] / 2 for n in nodes.values()]
    vx, vy = min(xs) - pad - 30, min(ys) - pad
    vw, vh = max(xs) - min(xs) + 2 * pad + 60, max(ys) - min(ys) + 2 * pad

    # Timeline: the same order flowchart.js uses (node, its edge, next node).
    t, node_at, edge_at, seen = 0.0, {}, [], set()

    def show(nid):
        nonlocal t
        if nid in seen:
            return
        seen.add(nid)
        node_at[nid] = t
        t += step * 0.6

    show(edges[0]["from"] if edges else chart["nodes"][0]["id"])
    for e in edges:
        show(e["from"])
        edge_at.append(t)
        t += step
        show(e["to"])
    for nid in nodes:
        show(nid)
    end = t

    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vx:g} {vy:g} {vw:g} {vh:g}" '
           f'width="{vw:g}" height="{vh:g}" role="img" aria-label="{escape(chart.get("title", "Flowchart"))}">',
           f"<title>{escape(chart.get('title', 'Flowchart'))}</title>",
           f"<style>{STYLE}</style>",
           f'<rect class="bg" x="{vx:g}" y="{vy:g}" width="{vw:g}" height="{vh:g}" rx="12"/>']
    # edges under nodes
    for i, (e, at) in enumerate(zip(edges, edge_at)):
        pts = edge_points(nodes[e["from"]], nodes[e["to"]], e)
        d = points_to_d(pts)
        out.append(f'<path class="line" d="{d}" pathLength="1" style="--d:{step:.2f}s;animation-delay:{at:.2f}s"/>')
        out.append(f'<path class="head fade" d="{arrowhead(pts)}" style="animation-delay:{at + step:.2f}s"/>')
        if e.get("label"):
            mx, my = midpoint(pts)
            out.append(f'<text class="elabel fade" x="{mx + 8:g}" y="{my - 6:g}" '
                       f'style="animation-delay:{at + step:.2f}s">{escape(e["label"])}</text>')
        # after everything is drawn, a dot travels the edge, forever
        out.append(f'<circle class="dot" r="3.5" opacity="0"><animateMotion path="{d}" dur="1.6s" '
                   f'begin="{end + (i % 4) * 0.35:.2f}s" repeatCount="indefinite"/>'
                   f'<animate attributeName="opacity" values="0;1;1;0" keyTimes="0;.1;.9;1" dur="1.6s" '
                   f'begin="{end + (i % 4) * 0.35:.2f}s" repeatCount="indefinite"/></circle>')
    for nid, n in nodes.items():
        at = node_at[nid]
        cls = n.get("shape", "box")
        sp = shape_path(n)
        lines = n["label"].split("\n")
        out.append(f'<g class="node {cls}" style="animation-delay:{at:.2f}s">')
        out.append(f'<path class="fill" d="{sp}"/>')
        out.append(f'<path class="outline" d="{sp}" pathLength="1" style="--d:{step * 0.9:.2f}s;animation-delay:{at:.2f}s"/>')
        first_y = n["y"] - (len(lines) - 1) * 8
        for i, line in enumerate(lines):
            klass = "label" if i == 0 else "label sub"
            out.append(f'<text class="{klass}" x="{n["x"]:g}" y="{first_y + i * 16:g}" text-anchor="middle" '
                       f'dominant-baseline="central">{escape(line)}</text>')
        out.append("</g>")
    out.append("</svg>")
    return "\n".join(out) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("chart", help="chart JSON file")
    ap.add_argument("-o", "--out", help="output .svg (default: stdout)")
    ap.add_argument("--step", type=float, default=0.45, help="seconds per drawing step")
    a = ap.parse_args()
    chart = json.loads(Path(a.chart).read_text(encoding="utf-8"))
    ids = {n["id"] for n in chart["nodes"]}
    for e in chart["edges"]:
        for k in ("from", "to"):
            if e[k] not in ids:
                sys.exit(f"error: edge {e} points to unknown node {e[k]!r}")
    svg = render(chart, a.step)
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(svg, encoding="utf-8")
        print(a.out)
    else:
        sys.stdout.write(svg)


if __name__ == "__main__":
    main()
