import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))
from evaluate_fd05 import (
    comparisons,
    summary,
    KINDS,
    PRIMARY,
    publish_report,
    tab,
    read,
    sha256,
)


class Groups(unittest.TestCase):
    def test_receipt_and_recovery(self):
        for recovery in (False, True):
            with TemporaryDirectory() as tmp:
                root = Path(tmp).resolve()
                (root / "plan.json").write_text("{}")
                d = root / "comparison"
                seal = d / "complete.json"
                data = {"runs.tsv": [dict(a=1), dict(a=2)]}
                if recovery:
                    d.mkdir()
                    tab(d / "runs.tsv", list(reversed(data["runs.tsv"])))
                    before = sha256(d / "runs.tsv")
                    with self.assertRaises(ValueError):
                        publish_report(
                            root, {"runs.tsv": [dict(a=1), dict(a=1)]}, {}, True
                        )
                    self.assertFalse(seal.exists())
                publish_report(root, data, {}, recovery)
                self.assertEqual(
                    read(seal)["reports"]["runs.tsv"], sha256(d / "runs.tsv")
                )
                if recovery:
                    self.assertEqual(before, sha256(d / "runs.tsv"))
                with self.assertRaises(ValueError):
                    publish_report(root, data, {}, True)

    def test_conditional_comparisons(self):
        self.assertEqual(
            comparisons("ds003745"),
            [("fd05", "current"), ("A", "current"), ("A", "fd05")],
        )
        self.assertEqual(len(set(comparisons("rf1"))), 9)
        self.assertIn(("C", "B"), comparisons("rf1"))
        self.assertIn(("C", "A"), comparisons("rf1"))

    def test_summaries(self):
        runs, cc, pp = [], [], []
        for ds in ["ds003745", "rf1"]:
            for kind in KINDS:
                for a, b in comparisons(ds):
                    for person in ["wide", "1", "2", "3", "4", "5"]:
                        d = dict(
                            dataset=ds, kind=kind, arm=a, reference=b, stratum=person
                        )
                        ratio = 2 if person == "wide" else 0.9
                        runs.extend(
                            [
                                dict(
                                    **d,
                                    columns=17,
                                    df=150,
                                    df_delta=1,
                                    se_ratio=ratio,
                                    sigma2_ratio=1,
                                    dvars_ratio=1,
                                    rho=0.1,
                                    rho_delta=0,
                                    spatial_r=0.8,
                                    abs_shift_se=0.1,
                                    VS=1 if kind == "act" else "",
                                    vmPFC=1
                                )
                            ]
                            * 2
                        )
                        for i in PRIMARY:
                            cc.extend([dict(**d, cope=i, se_ratio=ratio)] * 2)
                            pp.append(dict(**d, cope=i, arm_r=0.11, ref_r=0.12))
        groups = summary(runs, cc, pp)
        self.assertEqual(len(groups), 24)
        self.assertEqual(groups[-1]["VS"], "")
        self.assertEqual(groups[0]["lower_se_runs"], 10)
        self.assertEqual(groups[0]["wide_se"], 2)
        self.assertEqual(groups[0]["without_wide_se"], 0.9)
        with self.assertRaises(ValueError):
            summary(runs[1:], cc, pp)
