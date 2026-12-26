"""Exercise the real adapter and proof with isolated changes to temporary copies."""

from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
RULE = Path("verification/bend/retry-owner")


class RetryChecks(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for path in (Path("src"), RULE):
            shutil.copytree(ROOT / path, self.root / path)

    def replace(self, relative, before, after):
        path = self.root / relative
        source = path.read_text(encoding="utf-8")
        self.assertEqual(source.count(before), 1, f"Update mutation in {relative}")
        path.write_text(source.replace(before, after), encoding="utf-8")

    def invoke(self, *args, cwd="."):
        return subprocess.run(args, cwd=self.root / cwd, text=True, timeout=180,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT)

    def adapter(self):
        return self.invoke(sys.executable, "-I", "-B", RULE / "check.py")

    def reject(self, message):
        result = self.adapter()
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertIn(message, result.stdout)
        self.assertNotIn("CONFORMANCE ", result.stdout)

    def test_complete_match(self):
        proof = self.invoke("bend", "PROOF.bend", "--verdict", cwd=RULE)
        self.assertEqual(proof.returncode, 0, proof.stdout)
        self.assertIn("ALL PROOFS CHECK", proof.stdout)
        result = self.adapter()
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertEqual(result.stdout.splitlines()[-1], "CONFORMANCE 18")

    def test_python_timeout_sends(self):
        self.replace("src/controller.py", 'return "idle", 0',
                     'return "idle", int(phase == "pending")')
        self.reject("Python step('timeout', 'pending') returned ('idle', 1), Bend requires ('idle', 0)")

    def test_c_timeout_sends(self):
        self.replace("src/controller.c", '{"idle", 0}', '{"idle", !idle}')
        self.reject("C step('timeout', 'pending') returned ('idle', 1), Bend requires ('idle', 0)")

    def test_model_timeout_sends(self):
        self.replace(RULE / "policy.bend", "case Timeout{} Pending{}:\n      Hold{Idle{}}",
                     "case Timeout{} Pending{}:\n      Send{}")
        model = self.invoke("bend", "policy.bend", "--check-only", cwd=RULE)
        self.assertEqual(model.returncode, 0, model.stdout)
        proof = self.invoke("bend", "PROOF.bend", "--verdict", cwd=RULE)
        self.assertNotEqual(proof.returncode, 0, proof.stdout)
        self.assertIn("Location: Laws.timeout_rearms", proof.stdout)

    def test_empty_table(self):
        (self.root / RULE / "table.bend").write_text(
            "import Base\n\ndef main() -> List<String>:\n  []\n", encoding="utf-8")
        self.reject("Missing Bend transitions")

    def test_incomplete_table(self):
        self.replace(RULE / "table.bend", ", row(P.Ack{}, P.Settled{})", "")
        self.reject("Expected nine transitions. Python 9, Bend 8")

    def test_comparison_reads_current_bend_output(self):
        self.replace(RULE / "table.bend", "Nat.show(Laws.count(a, 0n))", "Nat.show(0n)")
        self.reject("Python step('worker', 'idle') returned ('pending', 1), Bend requires ('pending', 0)")


if __name__ == "__main__":
    unittest.main()
