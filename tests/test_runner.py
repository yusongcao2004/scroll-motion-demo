import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
CHECKER = ROOT / "tools/check_motion.py"


class CommandTests(unittest.TestCase):
    def test_bad_css_inputs(self):
        with tempfile.TemporaryDirectory() as folder:
            empty = Path(folder) / "empty.css"
            empty.touch()
            invalid = Path(folder) / "bad encoding.css"
            invalid.write_bytes(b"\xff")
            for path in (empty, invalid, Path(folder) / "missing", Path(folder)):
                with self.subTest(path=path):
                    result = subprocess.run(
                        [sys.executable, CHECKER, path, ROOT / "reduced-motion.css"],
                        cwd=folder, capture_output=True, text=True,
                    )
                    self.assertEqual(result.returncode, 1)
                    self.assertTrue(result.stderr.startswith("FAIL: "))
            result = subprocess.run([sys.executable, CHECKER, empty], capture_output=True)
            self.assertEqual(result.returncode, 2)

    def test_runner_finds_broken_css_from_another_directory(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            copy = base / "demo # ' 例\n"
            (copy / "tools").mkdir(parents=True)
            (copy / "tests").mkdir()
            shutil.copy2(ROOT / "tests/run.sh", copy / "tests")
            shutil.copyfile(CHECKER, copy / "tools/check_motion.py")
            shutil.copyfile(ROOT / "motion.css", copy / "motion.css")
            shutil.copyfile(ROOT / "tests/fixtures/incomplete.css", copy / "reduced-motion.css")
            scratch = base / "scratch"
            scratch.mkdir()
            alias = base / "temp link"
            alias.symlink_to(scratch, target_is_directory=True)
            result = subprocess.run(
                [copy / "tests/run.sh"], cwd=base,
                env=dict(os.environ, PYTHON=sys.executable, TMPDIR=str(alias)),
                capture_output=True, text=True,
            )
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertEqual(result.stderr.strip(), "FAIL: .tiles has no reduced-motion rule")
            self.assertIn("SUMMARY: FAIL", result.stdout)
            self.assertEqual(list(scratch.iterdir()), [])
