import unittest
from pathlib import Path
import sys
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))
from sensitivity_fd05 import design_ratio


class Sensitivity(unittest.TestCase):
    def test_ratio_direction_and_scale(self):
        a = (np.eye(2), np.eye(2))
        b = (2 * np.eye(2), np.eye(2))
        self.assertAlmostEqual(design_ratio(a, b), 0.5)
        self.assertAlmostEqual(design_ratio(b, a), 2.0)

    def test_empty_nuisance_column_allowed_but_not_missing_task(self):
        a = (np.eye(2), np.eye(2))
        b = (
            np.column_stack([np.eye(2), np.zeros(2)]),
            np.column_stack([np.eye(2), np.zeros(2)]),
        )
        self.assertAlmostEqual(design_ratio(a, b), 1.0)
        with self.assertRaises(ValueError):
            design_ratio(a, (np.ones((2, 2)), np.eye(2)))
