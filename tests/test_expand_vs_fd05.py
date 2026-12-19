import sys
import unittest
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))
import expand_vs as vs


class Selection(unittest.TestCase):
    def test_fixed_sample(self):
        rows = vs.b.read_table(vs.b.LEDGER)
        subjects = vs.b.read_table(vs.L2)
        self.assertEqual(vs.sha256(vs.b.LEDGER), vs.b.FROZEN)
        self.assertEqual(vs.sha256(vs.L2), vs.FROZEN_L2)
        chosen = vs.select(rows, subjects)
        self.assertEqual(chosen, vs.select(rows[::-1], subjects[::-1]))
        for ds, n, m in [("ds003745", 43, 82), ("rf1", 50, 92)]:
            ids = [r["subject"] for r in chosen if r["dataset"] == ds]
            self.assertEqual((len(set(ids)), len(ids)), (n, m))
        with self.assertRaises(ValueError):
            vs.select(rows[:-1], subjects)

    def test_provenance(self):
        names = vs.abc.ACOMP + ["trans_x"]
        old = np.arange(42.0).reshape(6, 7)
        design = np.column_stack([np.zeros((6, 10)), old - old.mean(0)])
        raw = old.copy()
        raw[0, :6] += 1
        restored, diff = vs.historical(names, raw, old, design, True)
        np.testing.assert_array_equal(restored, old)
        self.assertEqual(len(diff), 6)
        with self.assertRaises(ValueError):
            vs.historical(names, raw, old, design, False)
        with self.assertRaises(ValueError):
            vs.historical(names, raw, old, design + 1, True)
        raw[0, -1] += 1
        with self.assertRaises(ValueError):
            vs.historical(names, raw, old, design, True)

    def test_reuse(self):
        r = dict(unit="unit", reuse=True, aliases={"B": "fd05", "C": "A"})
        dest = Path("new")
        self.assertEqual(vs.location(dest, r, "B"), vs.SOURCE / "unit/act-fd05")
        self.assertEqual(vs.location(dest, r, "C"), vs.ABC / "unit/act-A")
        r["reuse"] = False
        self.assertEqual(vs.location(dest, r, "C"), dest / "unit/act-A")
        with self.assertRaises(ValueError):
            vs.target("../outside")
