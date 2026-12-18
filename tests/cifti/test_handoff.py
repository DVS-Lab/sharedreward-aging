import csv
import io
from pathlib import Path
import runpy
import subprocess
import sys
import unittest

import numpy as np

ROOT = Path(__file__).resolve().parents[2]


class Handoff(unittest.TestCase):
    def test_group_index(self):
        result = subprocess.check_output([sys.executable, "-B", str(ROOT/"code/index_volumetric.py")])
        self.assertEqual(result, (ROOT/"docs/COOPER_RESULTS_INDEX.tsv").read_bytes())
        rows = list(csv.DictReader(io.StringIO(result.decode()),delimiter="\t"))
        self.assertEqual(len(rows),50)
        self.assertEqual(len({r["model"] for r in rows}),19)
        self.assertEqual(len({r["zstat"] for r in rows}),50)
        self.assertTrue(all(r["zstat"].endswith("/zstat"+r["group_stat"]+".nii.gz") for r in rows))

    def test_nuisance_mismatch(self):
        verify = runpy.run_path(str(ROOT/"code/cifti/technical-pilot"))["compare"]
        self.assertEqual(verify([[1,2]],[[1,2]]),0)
        for bad in ([[1,3]],[[2,1]],[[1,2],[1,2]],[[1,np.nan]]):
            with self.assertRaises(ValueError):
                verify([[1,2]],bad)
