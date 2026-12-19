import sys
from pathlib import Path
import unittest
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))
from pilot_fd05 import MOTION, simplified


class Pilot(unittest.TestCase):
    def setUp(self):
        self.names = MOTION + [
            "cosine00",
            "non_steady_state_outlier00",
            "non_steady_state_outlier01",
            "framewise_displacement",
            "a_comp_cor_00",
            "motion_outlier00",
        ]
        self.x = np.random.default_rng(5).standard_normal((60, len(self.names)))
        self.x[:, 7:9] = np.eye(60)[:, :2]
        self.x[:, 9] = 0
        self.x[1:4, 9] = [0.8, 0.5, 0.5001]

    def test_deduplicate_and_preserve_all_rows(self):
        y, names, fd, flags = simplified(self.names, self.x)
        self.assertEqual(y.shape, (60, 10))
        self.assertEqual(flags.tolist(), [0, 1, 3])
        np.testing.assert_array_equal(y[:, :7], self.x[:, :7])
        np.testing.assert_array_equal(y[:, 7:], np.eye(60)[:, [0, 1, 3]])
        self.assertEqual(names[:7], MOTION + ["cosine00"])
        self.assertFalse(any("comp_cor" in c or "framewise" in c for c in names))

    def test_invalid_and_dependent(self):
        for value in (0, float("nan")):
            x = self.x.copy()
            x[:, 0] = value
            with self.assertRaises(ValueError):
                simplified(self.names, x)
        self.x[2, 8] = 1
        with self.assertRaises(ValueError):
            simplified(self.names, self.x)
