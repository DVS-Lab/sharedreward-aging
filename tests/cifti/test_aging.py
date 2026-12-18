import sys
import tempfile
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RF = ROOT.parent / "rf1-sra-sharedreward"
sys.path[:0] = [str(RF / "code/cifti"), str(ROOT / "code/cifti"), str(ROOT / "code")]
from inventory import parity, participants, plan, preflight
from cohort import resolve, KEEP, index, counts
from smoke import order, smoke
from guards import location, lock
import numpy as np


class Aging(unittest.TestCase):
    def setUp(self):
        self.cfg = json.loads((ROOT / "code/cifti/example.json").read_text())
        self.db = resolve(KEEP, 20261217)

    def test_cohort_and_eligibility(self):
        c = counts(self.db)
        self.assertEqual([c["rf1"]["expected"], c["ds003745"]["expected"]], [668, 100])
        self.assertEqual([c["rf1"]["retained"], c["ds003745"]["retained"]], [581, 82])
        pilot = [r for r in self.db if r["selection"]]
        self.assertEqual(len(pilot), 10)
        self.assertEqual(len({x["subject"] for x in pilot}), 6)
        self.assertTrue(all(x["retained"] and x["task_ready"] for x in pilot))
        self.assertEqual(sum(x["subject"] == "10668" and x["retained"] for x in self.db), 2)
        self.assertTrue(
            all("srndna-datapaper" in x["source_events"] for x in self.db if x["subject"] == "144")
        )
        with self.assertRaises(ValueError):
            index([pilot[0], pilot[0]])
        with self.assertRaises(ValueError):
            index([dict(pilot[0], session="02")])

    def test_contrasts(self):
        a = parity()
        self.assertEqual(len(a["fulltrial"]), 28)
        self.assertEqual(len(a["phase"]), 34)
        self.assertEqual(a["fulltrial"][26][0], a["phase"][30][0])
        self.assertNotEqual(a["phase"][26][0], a["fulltrial"][26][0])

    def test_proposed_preprocessing(self):
        subjects = participants(self.db)
        self.assertEqual(len(subjects), 2)
        cmd = plan(subjects[0], self.cfg, ROOT / "derivatives/cifti-pilot/test")
        self.assertNotIn("--fs-no-reconall", cmd)
        self.assertEqual(cmd[cmd.index("--cifti-output") + 1], "91k")
        self.assertEqual(cmd[cmd.index("--task-id") + 1], "sharedreward")
        self.assertEqual(sum(x.endswith(":rw") for x in cmd), 1)
        self.assertTrue(any("/bids:ro" in x for x in cmd))
        with self.assertRaises(ValueError):
            preflight(subjects[0], self.db, dict(self.cfg, nprocs=500), {})

    def test_order_and_null(self):
        with self.assertRaises(ValueError):
            order(["a", "b"], ["b", "a"], np.ones((2, 1)))
        with self.assertRaises(ValueError):
            order(["a", "b"], ["a", "b"], np.ones((2, 2)))
        base = location(ROOT, dict(self.cfg, version="test"))
        with lock(base), tempfile.TemporaryDirectory(dir=base) as tmp:
            d = Path(tmp)
            smoke(d)
            summary = json.loads((d / "sign-flips.json").read_text())
            for name in ("left", "right", "volume"):
                self.assertEqual(summary[name + "-null"]["mass"], 0)
                self.assertEqual(summary[name + "-positive"]["across_three"], 3 / 256)
