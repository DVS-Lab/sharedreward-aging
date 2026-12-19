import sys
import unittest
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))
from ablate_fd05 import ACOMP, variants, base


class Ablate(unittest.TestCase):
    def setUp(self):
        self.names = (
            ACOMP
            + base.MOTION
            + ["framewise_displacement", "cosine00", "non_steady_state_outlier00"]
        )
        rng = np.random.default_rng(42)
        self.old = rng.normal(size=(60, len(self.names) + 4))
        self.raw = self.old[:, : len(self.names)]
        self.raw[:, -1] = np.eye(60)[:, 0]
        self.raw[:, 12] = 0
        self.raw[:3, 12] = [0.9, 0.5, 0.5001]

    def test_additions_and_no_continuous_fd(self):
        x, flags, aliases, m = variants(self.names, self.raw, self.old, "rf1")
        self.assertEqual(flags, [0, 2])
        self.assertEqual(x.shape, (60, 9))
        self.assertEqual(aliases, dict(A="A", B="B", C="C"))
        for arm, cols in {
            "A": [self.raw[:, :6]],
            "B": [self.old[:, -4:]],
            "C": [self.raw[:, :6], self.old[:, -4:]],
        }.items():
            np.testing.assert_array_equal(m[arm][0], np.column_stack([x, *cols]))
            self.assertNotIn("framewise_displacement", m[arm][1])

    def test_no_tedana(self):
        for ds in ("rf1", "ds003745"):
            _, _, aliases, m = variants(self.names, self.raw, self.raw, ds)
            self.assertEqual(aliases, dict(A="A", B="fd05", C="A"))
            self.assertEqual(list(m), ["A"])
        with self.assertRaises(ValueError):
            variants(self.names, self.raw, self.old, "ds003745")

    def test_drift_and_duplicates(self):
        with self.assertRaises(ValueError):
            variants(self.names, self.raw, self.old + 1, "rf1")
        self.old[:, -1] = self.raw[:, 0]
        with self.assertRaises(ValueError):
            variants(self.names, self.raw, self.old, "rf1")
