"""Inherited permissions for newly published results and FEAT receipts."""
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

CODE = Path(__file__).resolve().parents[1] / "code"


class TestProjectFiles(unittest.TestCase):
    def test_publish_and_receipt(self):
        for mask in (0, 0o022, 0o027):
            with self.subTest(mask=mask), tempfile.TemporaryDirectory() as base:
                d = Path(base)
                with tempfile.NamedTemporaryFile(dir=d, delete=False) as f:
                    src = Path(f.name)
                    f.write(b"tiny\tprobe\r\n")
                script = """
from pathlib import Path
import sys
from project_files import publish_text
from generate_fsl_confounds import atomic_text
from generate_l1_evs import atomic_write
src = Path(sys.argv[1])
d = src.parent / 'output'
publish_text(d / "qc.tsv", source=src)
atomic_text(d / "confounds.tsv", "data")
atomic_write(d / "ev.txt", "data")
try:
    publish_text(d / "ev.txt", source=d / "missing")
except FileNotFoundError:
    assert (d / "ev.txt").read_text() == "data"
else:
    raise AssertionError("missing source accepted")
"""
                subprocess.run([sys.executable, "-B", "-c", script, str(src)],
                               umask=mask, cwd=CODE, check=True)
                out = d / "output"
                self.assertEqual((out / "qc.tsv").read_bytes(), src.read_bytes())
                self.assertEqual(stat.S_IMODE(src.stat().st_mode), 0o600)
                self.assertEqual(stat.S_IMODE(out.stat().st_mode), 0o777 & ~mask)
                cmd = [sys.executable, "-B", "model_provenance.py"]
                args = ["--path", str(src), "--level", "l1", "--type", "act"]
                for action in ("write", "check"):
                    subprocess.run([*cmd, action, *args], cwd=CODE, umask=mask, check=True)
                self.assertEqual(len(list(out.iterdir())), 3)
                for path in (src, *out.iterdir()):
                    self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o666 & ~mask)
