import runpy
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
proxy = runpy.run_path(str(ROOT / "code/cifti/older-ribbon-proxy"))
eligible = proxy["eligible"]


class Review(unittest.TestCase):
    def test_eligibility(self):
        db = proxy["resolve"](proxy["KEEP"], 20261217)
        for index in (1, 2):
            selected = eligible(db, index)
            self.assertEqual(len(selected), 3-index)
            self.assertTrue(all(x["retained"] and x["selection"] for x in selected))
            with self.assertRaises(ValueError):
                eligible(db + [selected[0]], index)
            invalid = [dict(r, retained="0") if r == selected[0] else r for r in db]
            with self.assertRaises(ValueError):
                eligible(invalid, index)
        with self.assertRaises(ValueError):
            eligible(db, 3)
