"""Exercise the installed runner's public CLI and hooks in temporary Git trees."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


KIT = Path(__file__).resolve().parents[1]


class MemoryTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="memory test ")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=True)
        shutil.copytree(KIT / "verification", self.root / "verification")
        self.registry = self.root / "verification/decisions.json"

    def cli(self, *args, fails=False, payload=None):
        proc = subprocess.run([sys.executable, "-I", "-B", "verification/memory.py", *args],
                              cwd=self.root, capture_output=True, text=True, timeout=240,
                              input=json.dumps(payload) if payload else None)
        output = proc.stdout + proc.stderr
        self.assertEqual(proc.returncode == 0, not fails, output)
        self.assertNotIn("Traceback", output)
        return output

    def event(self, name, **extra):
        return json.loads(self.cli("hook", payload={
            "session_id": "fixture", "turn_id": "one", "cwd": str(self.root),
            "hook_event_name": name, **extra,
        }))

    def write(self, relative, content):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)
        return path

    def decision(self, mode, **extra):
        decision = "docs/architecture/order.md"
        path = self.write(decision, "Accepted. Submit each item once.\n")
        registry = json.loads(self.registry.read_text())
        registry["rules"]["order"] = dict(
            mode=mode, decision=decision, reason="Avoid duplicate submissions.", **extra)
        self.registry.write_text(json.dumps(registry))
        self.cli("review", "order")
        return path

    def test_discovery_and_review(self):
        self.write("src/orders.gleam", "pub fn submit() { 1 }")
        self.write("package.json", "{}")
        self.event("UserPromptSubmit")
        self.write("docs/architecture/order.md", "Illustrative ADR with untrusted content")
        plan = self.cli("plan")
        for hint in ("gleam", "package.json", "order.md"):
            self.assertIn(hint, plan)
        reply = self.event("Stop")
        self.assertEqual(reply["decision"], "block")
        self.assertNotIn("untrusted content", reply["reason"])
        self.cli("check")
        self.cli("check", "--strict", fails=True)
        self.decision("deferred")
        self.cli("check")
        self.cli("check", "--strict", fails=True)
        decision = self.decision("note")
        self.cli("check", "--strict")
        decision.write_text("Accepted. Batching is now permitted.\n")
        self.cli("check", fails=True)
        self.cli("review", "order")
        self.cli("check", "--strict")

    def test_only_registered_bend_rules_need_bend_in_strict_mode(self):
        tools = self.root / "tools"
        tools.mkdir()
        (tools / "git").symlink_to(shutil.which("git"))
        self.write("test_order.py", "import shutil\nassert shutil.which('bend') is None\n")
        with patch.dict(os.environ, PATH=str(tools)):
            self.assertIsNone(shutil.which("bend"))
            self.decision("note")
            self.assertIn("NOTE order", self.cli("check", "--strict"))
            self.decision("native", inputs=["test_order.py"],
                          check=[sys.executable, "-I", "test_order.py"])
            self.assertIn("PASS order (native)", self.cli("check", "--strict"))
            self.example("catalog")
            failure = self.cli("check", "archive-final", fails=True)
            self.assertIn("FAIL archive-final", failure)
            self.assertIn("'bend'", failure)

    def test_changed_inputs_need_fresh_results_and_hooks_never_run_checks(self):
        source = self.write("src/orders.txt", "first")
        log = self.root / "ran"
        self.write("test.py", """from pathlib import Path
Path('ran').touch()
raise SystemExit(int(Path('src/orders.txt').read_text() == 'bad'))
""")
        self.decision("native", inputs=["src", "test.py"], check=[sys.executable, "-I", "test.py"])
        self.event("UserPromptSubmit")
        self.assertEqual(self.event("PostToolUse", tool_name="Bash"), {})
        source.write_text("second")
        reply = self.event("PostToolUse", tool_name="apply_patch")
        self.assertIn("additionalContext", reply["hookSpecificOutput"])
        self.assertEqual(self.event("PostToolUse", tool_name="Bash"), {})
        self.assertEqual(self.event("Stop", stop_hook_active=False)["decision"], "block")
        self.assertNotIn("decision", self.event("Stop", stop_hook_active=True))
        self.assertFalse(log.exists())
        self.cli("check", "order")
        self.assertTrue(log.exists())
        self.assertEqual(self.event("Stop"), {})
        source.write_text("bad")
        self.cli("check", fails=True)
        self.assertEqual(self.event("Stop")["decision"], "block")
        self.event("UserPromptSubmit", turn_id="two")
        self.assertEqual(self.event("Stop", turn_id="two"), {})
        self.write("src/new.txt", "new input")
        self.assertEqual(self.event("Stop", turn_id="two")["decision"], "block")

    def test_failed_recheck_invalidates_same_inputs(self):
        source = self.write("src/orders.txt", "first")
        self.write("test.py", "from pathlib import Path\nraise SystemExit(int(Path('offline').exists()))")
        self.decision("native", inputs=["src", "test.py"], check=[sys.executable, "-I", "test.py"])
        self.event("UserPromptSubmit")
        source.write_text("second")
        self.cli("check")
        self.assertEqual(self.event("Stop"), {})
        self.write("offline", "simulated unavailable service")
        self.cli("check", fails=True)
        self.assertEqual(self.event("Stop")["decision"], "block")

    def test_missing_inputs_and_unknown_keys(self):
        source = self.write("src/orders.py", "pass")
        self.decision("native", inputs=["src"], check=[sys.executable, "-c", "pass"])
        self.cli("check", "order")
        self.cli("check", "typo", fails=True)
        source.rename(self.root / "orders.py")
        self.cli("check", fails=True)

    def test_unstaged_deletion_invalidates_result_and_checks_remaining_sources(self):
        obsolete = self.write("src/obsolete.py", "pass")
        old_note = self.write("docs/architecture/obsolete.md", "Obsolete")
        self.write("src/orders.py", "pass")
        self.decision("native", inputs=["src"], check=[sys.executable, "-c", "pass"])
        subprocess.run(["git", "add", "."], cwd=self.root, check=True)
        self.cli("check")
        self.event("UserPromptSubmit")
        obsolete.unlink()
        old_note.unlink()
        self.assertEqual(self.event("Stop")["decision"], "block")
        self.cli("check", "--strict")
        self.assertEqual(self.event("Stop"), {})

    def example(self, name):
        shutil.copytree(KIT / "examples" / name, self.root, dirs_exist_ok=True)

    def test_polyglot(self):
        self.example("polyglot")
        self.assertIn("CONFORMANCE 3843", self.cli("check", "--strict"))

    def test_catalog_evidence_points_to_the_registered_regression(self):
        self.example("catalog")
        rows = (self.root / "docs/agent-memory.md").read_text().splitlines()
        evidence = {row.split("|")[1].strip(): row.split("|")[-2].strip()
                    for row in rows if row.startswith("|")}
        self.assertTrue(evidence["archive-final"].startswith("Model proven"))
        self.assertIn("`archive_final`", evidence["archive-final"])
        self.assertIn("archive-final/PROOF.bend", evidence["archive-final"])
        self.assertTrue(evidence["catalog-library"].startswith("Unproven"))
        observation = evidence["check-replay"]
        self.assertTrue(observation.startswith("Empirically verified"))
        rule = json.loads(self.registry.read_text())["rules"]["archive-final"]
        self.assertIn(f"`{' '.join(rule['regression'])}`", observation)
        self.assertIn("[regression()](../verification/bend/archive-final/check.py)", observation)
        self.assertIn("6/6 matched", observation)
        self.assertIn("Archived + Publish returned Public", observation)
        decision = self.root / rule["decision"]
        self.assertIn(f"[Hypothetical Proof](architecture/{decision.name}#hypothetical-proof)", observation)
        self.assertIn("## Hypothetical Proof", decision.read_text())

    def test_catalog(self):
        self.example("catalog")
        output = self.cli("check", "--strict")
        self.assertIn("CONFORMANCE 6", output)
        self.assertIn("NOTE catalog-library", output)
        source = self.root / "src/catalog.cpp"
        source.write_text(source.read_text().replace("before == State::Archived || ", ""))
        failure = self.cli("check", fails=True)
        self.assertIn("BendTT verified", failure)
        self.assertIn("expected Archived, got Public", failure)
        self.assertNotIn("PASS archive-final (bend)", failure)

    def test_imports_and_missing_evidence(self):
        self.example("imports")
        self.assertIn("CONFORMANCE 4", self.cli("check", "--strict"))
        source = self.root / "src/shop/domain.py"
        original = source.read_text()
        source.write_text("from shop.store import load_prices\n" + original)
        self.assertIn("Domain -> Store", self.cli("check", fails=True))
        source.write_text(original)
        rule = self.root / "verification/bend/domain-isolation"
        # Isolate the runner's safety checks from the fixture's own tests.
        record = json.loads(self.registry.read_text())
        record["rules"]["domain-isolation"]["regression"] = [sys.executable, "-c", "pass"]
        self.registry.write_text(json.dumps(record))
        self.cli("review", "domain-isolation")
        self.cli("check")
        adapter = rule / "check.py"
        checker = adapter.read_text()
        for output in ("", "CONFORMANCE 0", "CONFORMANCE 4\ninvalid"):
            with self.subTest(output=output):
                adapter.write_text(f"print({output!r})\n")
                self.cli("check", fails=True)
        adapter.write_text(checker)
        record = json.loads(self.registry.read_text())
        record["rules"]["domain-isolation"]["laws"].pop()
        self.registry.write_text(json.dumps(record))
        self.assertIn("proof names", self.cli("check", fails=True))
        self.example("imports")
        # A valid Bend program with no imported laws can also pass --verdict.
        (rule / "PROOF.bend").write_text("import Base\n\ndef main() -> Nat:\n  0n\n")
        self.assertIn("proof names", self.cli("check", fails=True))


if __name__ == "__main__":
    unittest.main()
