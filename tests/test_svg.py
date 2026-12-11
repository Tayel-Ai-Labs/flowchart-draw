"""Exporter tests. Run: python3 -m unittest discover tests"""
import json
import subprocess
import sys
import unittest
import xml.dom.minidom
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from flowchart_svg import edge_points, render  # noqa: E402

CHARTS = sorted((ROOT / "charts").glob("*.json"))


class Export(unittest.TestCase):
    def test_every_chart_is_valid_svg(self):
        self.assertTrue(CHARTS)
        for c in CHARTS:
            chart = json.loads(c.read_text(encoding="utf-8"))
            svg = render(chart)
            doc = xml.dom.minidom.parseString(svg)
            self.assertEqual(doc.documentElement.tagName, "svg", c.name)
            self.assertNotIn("<script", svg, "must work where scripts are stripped (GitHub)")
            # one drawn line + one arrowhead per edge, one outline per node
            self.assertEqual(svg.count('class="line"'), len(chart["edges"]), c.name)
            self.assertEqual(svg.count('class="head fade"'), len(chart["edges"]), c.name)
            self.assertEqual(svg.count('class="outline"'), len(chart["nodes"]), c.name)

    def test_routes_are_right_angles(self):
        a = {"x": 0, "y": 0, "w": 100, "h": 40}
        below = {"x": 200, "y": 300, "w": 100, "h": 40}   # mostly down -> bottom to top
        beside = {"x": 300, "y": 100, "w": 100, "h": 40}  # mostly across -> right to left
        for b, first, last in ((below, (0, 20), (200, 280)), (beside, (50, 0), (250, 100))):
            pts = edge_points(a, b, {})
            for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
                self.assertTrue(x1 == x2 or y1 == y2, pts)
            self.assertEqual(pts[0], first)
            self.assertEqual(pts[-1], last)

    def test_unknown_node_fails_loudly(self):
        bad = ROOT / "tests" / "_bad.json"
        bad.write_text(json.dumps({"nodes": [{"id": "a", "label": "A", "x": 0, "y": 0, "w": 50, "h": 30}],
                                   "edges": [{"from": "a", "to": "nope"}]}))
        try:
            p = subprocess.run([sys.executable, str(ROOT / "flowchart_svg.py"), str(bad)], capture_output=True, text=True)
        finally:
            bad.unlink()
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("nope", p.stderr)


if __name__ == "__main__":
    unittest.main()
