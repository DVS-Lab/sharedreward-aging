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

    def test_summary_scope_and_values(self):
        review = runpy.run_path(str(ROOT / "code/cifti/review-pilot"))
        db = proxy["resolve"](proxy["KEEP"], 20261217)
        for count, n in enumerate([7, 9, 10]):
            runs = review["select"](db, count)
            self.assertEqual(len(runs), n)
            self.assertEqual(sum(r["dataset"] == "rf1" for r in runs), 7)
        with self.assertRaises(ValueError):
            review["select"](db + [runs[0]], 2)
        row = dict(region="vmPFC", unit="test", units="mm2", n=10, size=22, signal=.99,
                   mask_fraction=.84, fov=1., no_mask_signal=.04, partial=.4)
        self.assertEqual(review["read_region"]([row], "test"), row)
        for bad in ([], [row, row], [dict(row, signal=float('nan'))],
                    [dict(row, unit="wrong")], [dict(row, fov=.2)]):
            with self.assertRaises(ValueError):
                review["read_region"](bad, "test")

    def test_native_area(self):
        import numpy as np
        areas = runpy.run_path(str(ROOT / "code/cifti/review-pilot"))["areas_for_run"]
        v = areas(np.array([3., 5., 8.]), np.array([True, False, True]),
                  np.array([True, True, False]), np.array([1., 0., .5]))
        np.testing.assert_allclose(v, [16, 11, 8, 5, 7])

    def test_weighted_median(self):
        import numpy as np
        median = runpy.run_path(str(ROOT / "code/cifti/review-tsnr"))["median"]
        self.assertEqual(median(np.array([30., 10., 20.]), np.array([4., 1., 1.])), 30.)
        with self.assertRaises(ValueError):
            median(np.array([1., 3.]), np.array([1., -1.]))

    def test_baseline_summary(self):
        import numpy as np
        tool = runpy.run_path(str(ROOT / "code/cifti/review-baseline"))
        data = [dict(subject=s, dataset="fixture", structure="CORTEX_LEFT", axis="mesh",
                     gate="signal", n_edges=100, fwhm_mm=v)
                for s, v in zip("aabc", [3, 4, 6, None])]
        row, = tool["summarize"](data)
        self.assertEqual((row["runs"], row["estimable"], row["people"]), (4, 3, 2))
        self.assertEqual((row["run_median"], row["participant_median"]), (4, 4.75))
        valid = np.arange(42) < 40
        edges = np.array([[i,i+1] for i in range(41)])
        result, = tool["axis_estimates"](np.zeros((5,42)), valid, {"x": (edges, np.ones(41))})
        self.assertEqual(result, ("x", 39, None))
