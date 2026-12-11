<div align="center">

# flowchart-draw

**Flowcharts that draw themselves. In your README, with no JavaScript.**

[![License: MIT](https://img.shields.io/badge/license-MIT-black.svg)](LICENSE)
[![Tests](https://img.shields.io/badge/tests-3%2F3-black.svg)](tests)
[![Dependencies](https://img.shields.io/badge/dependencies-none-black.svg)](#use-it)
[![Works on GitHub](https://img.shields.io/badge/README-animated%20SVG-black.svg)](#in-a-readme-no-javascript)

<img src="examples/masry-visibility.svg" alt="Animated flowchart: boxes pop in, lines draw themselves, arrows land, then dots flow along the edges" width="620">

<sub>This image is a plain SVG file. Reload the page to watch it draw again.</sub>

</div>

---

## What it does

You describe the chart as JSON: boxes with positions, and which box connects
to which. flowchart-draw animates it like a pen:

1. **Boxes pop in** with a small bounce.
2. **Borders and lines draw themselves** from start to end.
3. **Arrowheads land** only when a line arrives.
4. **Dots flow** along every line once the chart is complete.

Light and dark mode follow the viewer. Under `prefers-reduced-motion`, the
finished chart shows with no motion.

## Two ways to use it

| | In a README | On a website |
|---|---|---|
| File | `flowchart_svg.py` → one `.svg` | `flowchart.js` |
| Runs on | GitHub, GitLab, docs sites: anywhere an `<img>` works | Any page |
| JavaScript | **None.** CSS + SMIL inside the SVG | Yes, starts when scrolled into view, has Replay |
| Needs | Python 3.10+, standard library | Nothing |

### In a README (no JavaScript)

```bash
python3 flowchart_svg.py charts/masry-visibility.json -o docs/how-it-works.svg
```

```html
<img src="docs/how-it-works.svg" alt="what the chart shows" width="620">
```

### On a website

```html
<svg id="chart"></svg>
<script src="flowchart.js"></script>
<script>drawFlowchart(document.getElementById("chart"), chart, { step: 450 });</script>
```

Run the demo: `python3 -m http.server 4340`, then open `localhost:4340` (live)
or `localhost:4340/gallery.html` (the SVG exports as images).

## The chart format

```json
{
  "title": "What the chart shows",
  "nodes": [
    { "id": "ask",   "label": "Ask Claude\nsecond line is smaller", "x": 320, "y": 140, "w": 220, "h": 56 },
    { "id": "match", "label": "Name found?", "x": 320, "y": 260, "w": 190, "h": 96, "shape": "diamond" }
  ],
  "edges": [
    { "from": "ask", "to": "match" },
    { "from": "match", "to": "judge", "label": "yes", "from_side": "left", "to_side": "top" }
  ]
}
```

- `shape`: `box` (default), `pill` (start / end), `diamond` (decision).
- Lines are right-angled. `from_side` / `to_side` (`top`, `bottom`, `left`, `right`) are optional; without them the line leaves toward the other box.
- Edges draw in the order you list them.

## How the drawing works

The whole effect is four CSS ideas:

| Effect | How |
|---|---|
| A line draws itself | Give it a dash as long as the line, push the dash out of view, animate it back: `stroke-dasharray: L; stroke-dashoffset: L → 0`. The SVG export sets `pathLength="1"` so L is always 1 and nothing needs measuring; the JS version measures with `getTotalLength()` |
| A box pops in | `opacity: 0; transform: scale(.85)` → `1`, with an overshoot curve `cubic-bezier(.34,1.56,.64,1)` |
| Things happen in order | Each element gets its own `animation-delay` (SVG) or waits with `async`/`await` (JS): box, its line, next box |
| Dots flow | SMIL `<animateMotion>` on the same path as the line (SVG), CSS `offset-path` (JS) |

## Examples

| Chart | Where it's used |
|---|---|
| [masry-visibility.json](charts/masry-visibility.json) | [masry-visibility](https://github.com/Tayel-Ai-Labs/masry-visibility#how-it-works) README |
| [masry-skills-eval.json](charts/masry-skills-eval.json) | [masry-skills](https://github.com/Tayel-Ai-Labs/masry-skills#proven-not-claimed) README |

## Known limits

- **You place the boxes yourself** (x, y). There is no auto-layout.
- **Lines are right-angled** and can cross boxes if you route them badly. Use `from_side` / `to_side`.
- **The README animation plays once per page load**, then the dots keep flowing.
- Labels are not measured: keep them short or widen the box.

---

<div align="center">

Built in Egypt by **[Tayel AI Labs](https://github.com/Tayel-Ai-Labs)**.
MIT licensed. Use it, fork it, ship it.

</div>
