"""Run the CUDA model and adapter validation everywhere. Opt in to live GPUs."""
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

KIT = Path(__file__).resolve().parents[1]
CUDA = KIT / "examples/cuda"
RULE = CUDA / "verification/bend/grid-stride"


class HistogramTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="cuda test ")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_model_and_broken_owner(self):
        for name in ("policy.bend", "LAWS.bend", "PROOF.bend"):
            shutil.copyfile(RULE / name, self.root / name)

        def bend(file, flag):
            return subprocess.run(["bend", file, flag], cwd=self.root, text=True,
                                  stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=90)

        good = bend("PROOF.bend", "--verdict")
        self.assertEqual(good.returncode, 0, good.stdout)
        self.assertIn("ALL PROOFS CHECK", good.stdout)
        path = self.root / "policy.bend"
        policy = path.read_text()
        self.assertEqual(policy.count("walk(i, last, 0n)"), 1)
        path.write_text(policy.replace("walk(i, last, 0n)", "walk(i, last, 1n)"))
        bad = bend("policy.bend", "--check-only")
        self.assertEqual(bad.returncode, 0, bad.stdout)
        failed = bend("PROOF.bend", "--verdict")
        self.assertNotEqual(failed.returncode, 0)
        self.assertIn("Location: Laws.in_grid", failed.stdout)

    def test_expected_rows_and_incomplete_observations(self):
        adapter = runpy.run_path(str(RULE / "check.py"))
        requests = list(adapter["cases"]())
        owners = adapter["reference"](self.root)
        self.assertEqual(len(set(requests)), 50)
        self.assertEqual(set(owners), {1, 32, 64, 93, 192})
        for width, row in owners.items():
            self.assertEqual(row, [i % width for i in range(513)])
        compare = adapter["compare"]
        for missing in ("", "2 32 1 1"):
            with self.assertRaises(ValueError):
                compare(missing, [(2, 32, 1)], owners)
        # Correct bins alone cannot reveal an ownership swap.
        with self.assertRaisesRegex(adapter["Mismatch"], r"owner\[0\] expected 0, got 1"):
            compare("2 32 1 1 0 1 4294967295 1 0", [(2, 32, 1)], owners)

    def installed_check(self, env):
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=True)
        subprocess.run([sys.executable, "-I", KIT / "install.py", ".", "--no-hooks"],
                       cwd=self.root, check=True, stdout=subprocess.PIPE)
        shutil.copytree(CUDA, self.root, dirs_exist_ok=True)
        return subprocess.run(
            [sys.executable, "-I", "verification/memory.py", "check", "--strict"],
            cwd=self.root, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, timeout=300)

    def test_missing_compiler_never_counts_as_conformance(self):
        result = self.installed_check({**os.environ, "CUDACXX": str(self.root / "missing-nvcc")})
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("missing-nvcc", result.stdout)
        self.assertNotIn("CONFORMANCE", result.stdout)

    def test_compute_sanitizer_discovery(self):
        find = runpy.run_path(str(RULE / "check.py"))["find_sanitizer"]
        compiler = self.root / "cuda/bin/nvcc"
        compiler.parent.mkdir(parents=True)
        compiler.touch(mode=0o755)
        with patch.dict(os.environ, PATH=str(self.root), CUDACXX=str(compiler)):
            with self.assertRaisesRegex(FileNotFoundError, "compute-sanitizer"):
                find()
            sibling = compiler.with_name("compute-sanitizer")
            sibling.touch(mode=0o755)
            self.assertEqual(find(), sibling)
            on_path = self.root / "compute-sanitizer"
            on_path.touch(mode=0o755)
            self.assertEqual(find(), on_path)

    @unittest.skipUnless(os.environ.get("RUN_CUDA_TESTS") == "1", "Set RUN_CUDA_TESTS=1 for hardware")
    def test_installed_gpu_comparison_and_regressions(self):
        result = self.installed_check(os.environ.copy())
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("CONFORMANCE 100", result.stdout)
        self.assertIn("PASS grid-stride", result.stdout)


if __name__ == "__main__":
    unittest.main()
