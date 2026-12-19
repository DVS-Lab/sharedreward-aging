import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))
from roi_fd05 import collapse, PRIMARY


class Roi(unittest.TestCase):
    def test_matched_voxels(self):
        rows = [
            dict(
                dataset=ds,
                kind=k,
                roi=roi,
                stratum=s,
                run=r,
                cope=i,
                nvox=100 + s,
                se_ratio=0.95 if r == 1 else 1.05,
            )
            for ds in ("ds003745", "rf1")
            for k, roi in (("act", "VS"), ("act", "vmPFC"), ("ppi_seed-vs", "vmPFC"))
            for s in range(6)
            for r in (1, 2)
            for i in PRIMARY
        ]
        stats = collapse(rows)
        self.assertEqual(len(stats), 6)
        self.assertTrue(
            all(
                r["lower_se_runs"] == 6 and r["median_voxel_se_ratio"] == 1
                for r in stats
            )
        )
        with self.assertRaises(ValueError):
            collapse(rows[:-1])
        with self.assertRaises(ValueError):
            collapse(rows + [rows[0]])
