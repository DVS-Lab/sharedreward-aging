import sys
from pathlib import Path
import unittest
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))
from compare_fd05 import paired_metrics, replay_error, residual_motion


class Comparison(unittest.TestCase):
    def test_excludes_both_sides_of_spike(self):
        rng = np.random.default_rng(44)
        res = rng.normal(size=(20, 60))
        fd = np.abs(rng.normal(size=60))
        original = residual_motion(res, fd, [0, 30])
        res[:, 30] += 3000
        fd[30:32] += 50
        self.assertEqual(original, residual_motion(res, fd, [0, 30]))
        self.assertEqual(original["adjacent_pairs"], 56)

    def test_ratio_is_standard_error_not_variance(self):
        a = np.arange(1.0, 20.0)
        out = paired_metrics(a, a + 2, a * 0 + 4, a * 0 + 9)
        self.assertEqual(out["se_ratio"], 1.5)
        self.assertEqual(out["abs_shift_se"], 1.0)
        self.assertAlmostEqual(out["spatial_r"], 1)
        with self.assertRaises(ValueError):
            paired_metrics(a, a, 0 * a, a)
        with self.assertRaises(ValueError):
            replay_error(a, a + 1)
        self.assertEqual(replay_error(a, a), 0)
