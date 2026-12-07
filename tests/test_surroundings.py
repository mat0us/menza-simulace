"""Okolí budovy X odvozené z dat ČÚZK (viz/surroundings.py): geometrie, ořez, determinismus a provenance."""
import hashlib
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "viz"))

import build  # noqa: E402  (viz/build.py; neimportuje balíček menza)
import surroundings as sur  # noqa: E402


class GeometryHelpers(unittest.TestCase):
    def test_clip_rect_keeps_inside_and_cuts_outside(self):
        rect = (0, 10, 0, 10)
        inside = [[1, 1], [4, 1], [4, 4], [1, 4]]
        self.assertEqual(sur._clip_rect(inside, rect), inside)
        clipped = sur._clip_rect([[5, 5], [15, 5], [15, 8], [5, 8]], rect)
        self.assertAlmostEqual(sur._area(clipped), 5*3)
        self.assertTrue(all(0 <= x <= 10 and 0 <= z <= 10 for x, z in clipped))
        self.assertEqual(sur._clip_rect([[20, 20], [30, 20], [30, 30]], rect), [])

    def test_simplify_drops_collinear_points_only(self):
        ring = [[0, 0], [5, 0], [10, 0], [10, 10], [5, 10], [0, 10]]
        simple = sur._simplify(ring, .1)
        self.assertEqual(len(simple), 4)
        self.assertAlmostEqual(sur._area(simple), 100)


class DerivedSurroundings(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.outline = build.architecture()["outline"]
        cls.frame = build.local_frame()[1:]
        cls.result = sur.surroundings(cls.frame, build.GROUND_RECT, cls.outline)

    def test_is_deterministic(self):
        again = sur.surroundings(self.frame, build.GROUND_RECT, self.outline)
        self.assertEqual(json.dumps(again, sort_keys=True), json.dumps(self.result, sort_keys=True))

    def test_buildings_and_trees_are_plausible_and_inside_rect(self):
        x0, x1, z0, z1 = build.GROUND_RECT
        self.assertGreaterEqual(len(self.result["buildings"]), 3)
        self.assertGreaterEqual(len(self.result["trees"]), 5)
        for b in self.result["buildings"]:
            self.assertTrue(2.5 <= b["h"] < 60)
            self.assertTrue(all(x0-.01 <= x <= x1+.01 and z0-.01 <= z <= z1+.01 for x, z in b["poly"]))
        for t in self.result["trees"]:
            self.assertTrue(x0 <= t["x"] <= x1 and z0 <= t["z"] <= z1)
            self.assertTrue(sur.TREE_RADIUS[0] <= t["r"] <= sur.TREE_RADIUS[1] and t["h"] >= sur.MIN_TREE_HEIGHT)

    def test_building_x_has_its_own_model(self):
        """Budova X (její ZABAGED půdorys) se nesmí vykreslit podruhé jako kvádr kolem vlastního modelu."""
        for b in self.result["buildings"]:
            inside = sum(sur.Outline(b["poly"]).contains_point(p) for p in self.outline)
            self.assertLessEqual(inside, len(self.outline)/2)

    def test_provenance_and_licence_are_recorded(self):
        meta = json.loads((ROOT / "data/podklady/okoli_x.json").read_text(encoding="utf-8"))
        self.assertIn("ČÚZK", meta["attribution"])
        self.assertIn("CC BY 4.0", meta["licence"])
        self.assertTrue(meta["retrieved"] and meta["requests"] and meta["sha256"])
        self.assertIn("ČÚZK", self.result["attribution"])
        for name, digest in meta["sha256"].items():
            self.assertEqual(hashlib.sha256((ROOT / "data/podklady" / name).read_bytes()).hexdigest(), digest, name)


if __name__ == "__main__":
    unittest.main()
