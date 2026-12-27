"""Exercise the real adapter and proof with isolated changes to temporary copies."""

import importlib.util
from itertools import product
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import call, patch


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
        self.assertIn("1092 exhaustive through length 5, 183 stratified samples", result.stdout)
        self.assertEqual(result.stdout.splitlines()[-1], "CONFORMANCE 3843")

    def test_generated_coverage(self):
        histories = runpy.run_path(str(self.root / RULE / "check.py"))["histories"]
        cases = histories()
        self.assertEqual(cases, histories())
        self.assertEqual(len(cases), len(set(cases)))
        phases = ("idle", "pending", "settled")
        alphabet = ("worker", "timeout", "ack")
        for phase in phases:
            for length in range(6):
                observed = {es for s, es in cases if s == phase and len(es) == length}
                self.assertEqual(observed, set(product(alphabet, repeat=length)))
        suffix = ("pending", ("worker",) * 64 + ("timeout", "worker"))
        self.assertIn(suffix, cases)
        samples = [(s, es) for s, es in cases if len(es) > 5 and (s, es) != suffix]
        self.assertCountEqual([(s, len(es)) for s, es in samples],
                              list(product(phases, range(6, 67))))
        self.assertTrue(all(set(es) <= set(alphabet) for _, es in samples))
        self.assertNotEqual(set(cases), set(histories(seed=42)))

    def test_exhaustive_cases_detect_short_batch_defect(self):
        self.replace("src/controller.py", "total = 0",
                     'total = int(signals == ["worker"] * 5)')
        self.reject("Python list sends from idle on ('worker', 'worker', 'worker', 'worker', 'worker') "
                    "returned 2, Bend requires 1")

    def test_samples_detect_long_batch_defect(self):
        self.replace("src/controller.py", "total = 0",
                     "total = int(isinstance(signals, list) and len(signals) == 37)")
        self.reject("Python list sends from idle")

    def test_batch_uses_step(self):
        spec = importlib.util.spec_from_file_location("controller", self.root / "src/controller.py")
        controller = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(controller)
        for form in (list, iter):
            with self.subTest(form=form.__name__):
                # Distinctive results expose a copy of the logic, even if it also calls step.
                with patch.object(controller, "step", side_effect=[
                    ("settled", 0), ("pending", 1), ("idle", 1),
                ]) as step:
                    self.assertEqual(controller.sends(form(()), "idle"), 0)
                    step.assert_not_called()
                    actual = controller.sends(form(("worker", "timeout", "ack")), "idle")
                self.assertEqual(step.call_args_list, [
                    call("worker", "idle"), call("timeout", "settled"), call("ack", "pending"),
                ], "Batch must call step once per signal and use its returned phase")
                self.assertEqual(actual, 2, "Batch must sum the counts returned by step")

    def test_list_drops_first_signal(self):
        self.replace("src/controller.py", "for signal in signals:",
                     "if isinstance(signals, list):\n        signals = signals[1:]\n    for signal in signals:")
        self.reject("Python list sends from idle on ('worker', 'timeout', 'worker') "
                    "returned 1, Bend requires 2")

    def test_iterator_drops_first_signal(self):
        self.replace("src/controller.py", "for signal in signals:",
                     "if iter(signals) is signals:\n        next(signals, None)\n    for signal in signals:")
        self.reject("Python iterator sends from idle on ('worker', 'timeout', 'worker') "
                    "returned 1, Bend requires 2")

    def test_batch_truncation(self):
        self.replace("src/controller.py", "for signal in signals:",
                     "for signal in list(signals)[:64]:")
        self.reject("returned 0, Bend requires 1")

    def test_batch_skips_ack(self):
        self.replace("src/controller.py", "for signal in signals:",
                     'for signal in signals:\n        if signal == "ack":\n            continue')
        self.reject("('timeout', 'worker', 'ack', 'timeout', 'worker') returned 2, Bend requires 1")

    def test_python_timeout_sends(self):
        self.replace("src/controller.py", 'return "idle", 0',
                     'return "idle", int(phase == "pending")')
        self.reject("Python step('timeout', 'pending') returned ('idle', 1), Bend requires ('idle', 0)")

    def test_c_timeout_sends(self):
        self.replace("src/controller.c", '{"idle", 0}', '{"idle", !idle}')
        self.reject("C step('timeout', 'pending') returned ('idle', 1), Bend requires ('idle', 0)")

    def reject_model(self, law):
        model = self.invoke("bend", "policy.bend", "--check-only", cwd=RULE)
        self.assertEqual(model.returncode, 0, model.stdout)
        proof = self.invoke("bend", "PROOF.bend", "--verdict", cwd=RULE)
        self.assertNotEqual(proof.returncode, 0, proof.stdout)
        self.assertIn(f"Location: Laws.{law}", proof.stdout)

    def test_model_timeout_sends(self):
        self.replace(RULE / "policy.bend", "case Timeout{} Pending{}:\n      Hold{Idle{}}",
                     "case Timeout{} Pending{}:\n      Send{}")
        self.reject_model("timeout_rearms")

    def test_model_ignores_history(self):
        self.replace(RULE / "policy.bend",
                     "case Con{e, tail}:\n      +a = step(e, s)\n      count(a, sends(tail, next(a)))",
                     "case Con{_, tail}:\n      sends(tail, s)")
        self.reject_model("retry_sequence")
        self.reject("Python list sends from idle on ('worker', 'timeout', 'worker') "
                    "returned 2, Bend requires 0")

    def test_empty_table(self):
        (self.root / RULE / "table.bend").write_text(
            "import Base\n\ndef main() -> List<String>:\n  []\n", encoding="utf-8")
        self.reject("Missing Bend transitions")

    def test_incomplete_table(self):
        self.replace(RULE / "table.bend", ", row(P.Ack{}, P.Settled{})", "")
        self.reject("Expected nine transitions. Python 9, Bend 8")

    def test_comparison_reads_current_bend_output(self):
        self.replace(RULE / "table.bend", "Nat.show(P.count(a, 0n))", "Nat.show(0n)")
        self.reject("Python step('worker', 'idle') returned ('pending', 1), Bend requires ('pending', 0)")


if __name__ == "__main__":
    unittest.main()
