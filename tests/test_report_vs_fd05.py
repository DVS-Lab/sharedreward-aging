import sys
import unittest
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))
import report_vs as vs


class Pairs(unittest.TestCase):
    def test_participant_weights(self):
        records = []
        for p, run, val in [
            ("a", 2, 10),
            ("b", 1, 6),
            ("a", 1, 0),
            ("c", 1, 2),
            ("c", 2, 4),
        ]:
            records.append(
                (
                    dict(subject=p, run=run),
                    {
                        k: dict(
                            cope=val + inc,
                            z=val - inc,
                            df=33,
                            se=np.array([2, 3]) * (inc + 1),
                        )
                        for k, inc in [("current", 0), ("fd05", 1), ("A", 2)]
                    },
                )
            )
        models, pairs = vs.summaries(records, "ds003745", "all")
        self.assertAlmostEqual(models[0]["mean_cope"], 14 / 3)
        self.assertEqual(models[0]["positive_both"], 1)
        self.assertEqual(pairs[0]["median_voxel_se_ratio"], 2)
        self.assertEqual(pairs[0]["delta_cope"], 1)
        self.assertEqual(pairs[0]["delta_z"], -1)
        order = vs.paired_runs(records, "ds003745")[0]
        self.assertEqual(
            (order["n"], order["run1"], order["run2"], order["delta"]), (2, 1, 7, 6)
        )
