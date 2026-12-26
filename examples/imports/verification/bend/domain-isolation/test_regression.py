"""Exercise both sides of the import boundary in disposable project copies."""

from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


RULE = Path("verification/bend/domain-isolation")
ROOT = Path(__file__).resolve().parents[3]


class ImportChecks(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="import test ")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        for path in (Path("src"), RULE):
            shutil.copytree(ROOT / path, self.root / path)
        self.package = self.root / "src/shop"
        self.domain = self.package / "domain.py"

    def command(self, *args, cwd=None, fails=False):
        proc = subprocess.run(args, cwd=cwd or self.root, capture_output=True,
                              text=True, timeout=200)
        output = proc.stdout + proc.stderr
        self.assertEqual(proc.returncode == 0, not fails, output)
        if fails:
            self.assertNotIn("CONFORMANCE ", proc.stdout)
        return output.strip()

    def check(self, fails=False):
        return self.command(sys.executable, "-I", "-B", RULE / "check.py", fails=fails)

    def test_python_only_regression(self):
        self.assertEqual(self.check(), "CONFORMANCE 4")
        self.domain.write_text("from shop.store import load_prices\n" + self.domain.read_text())
        verdict = self.command("bend", "PROOF.bend", "--verdict", cwd=self.root / RULE)
        self.assertIn("ALL PROOFS CHECK", verdict)
        error = self.check(fails=True)
        self.assertIn("Domain -> Store", error)
        self.assertIn("src/shop/domain.py:1", error)

    def test_nested_relative_import(self):
        sub = self.package / "domain"
        sub.mkdir()
        self.domain.rename(sub / "__init__.py")
        (sub / "__init__.py").write_text("from ..core import cents\n")
        self.assertEqual(self.check(), "CONFORMANCE 4")
        (sub / "tax.py").write_text("def tax():\n    from .. import service as s\n")
        self.assertIn("Domain -> Service", self.check(fails=True))

    def test_extracting_nothing_fails(self):
        for file in self.package.glob("*.py"):
            file.write_text("")
        self.assertIn("No cross-layer imports", self.check(fails=True))

    def test_unknown_layer_and_parse_error(self):
        extra = self.package / "unclassified.py"
        extra.write_text("pass\n")
        self.assertIn("Unmapped source", self.check(fails=True))
        extra.unlink()
        self.domain.write_text("import (\n")
        self.assertIn("parse error", self.check(fails=True))

    def test_policy_opens_indirect_route(self):
        rule = self.root / RULE
        policy = rule / "policy.bend"
        policy.write_text(policy.read_text().replace("    case Domain{} Core{}:",
            "    case Domain{} Service{}:\n      True{}\n    case Domain{} Core{}:"))
        self.command("bend", "policy.bend", "--check-only", cwd=rule)
        error = self.command("bend", "PROOF.bend", "--verdict", cwd=rule, fails=True)
        self.assertIn("domain_cannot_reach_storage", error)


if __name__ == "__main__":
    unittest.main()
