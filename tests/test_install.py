"""Check installation and optional Codex discovery in disposable Git checkouts."""

import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile
from threading import Timer
import unittest


KIT = Path(__file__).resolve().parents[1]


class InstallTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="project memory ")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "checkout"
        self.root.mkdir()
        self.command("git", "init", "-q")
        self.guide = self.root / "AGENTS.md"
        self.table = self.root / "docs/agent-memory.md"
        self.hooks = self.root / ".codex/hooks.json"
        self.registry = self.root / "verification/decisions.json"
        self.skill = self.root / ".agents/skills/bend2-proofs"

    def command(self, *args, succeeds=True, env=None):
        result = subprocess.run(args, cwd=self.root, capture_output=True,
                                text=True, timeout=30, env=env)
        self.assertEqual(result.returncode == 0, succeeds, result.stdout + result.stderr)
        return result.stdout if succeeds else result.stderr

    def install(self, *args, succeeds=True, directory="."):
        return self.command(sys.executable, "-I", str(KIT / "install.py"), directory, *args,
                            succeeds=succeeds)

    def test_upgrade_from_markdown_keeps_existing_work(self):
        self.guide.write_bytes(b"# Project\r\n")
        self.install("--memory-only")
        self.assertFalse(self.registry.parent.exists())
        self.assertFalse(self.hooks.parent.exists())
        self.assertFalse(self.skill.exists())
        for term in ("Unproven", "Empirically verified", "Model proven", "Hypothetical Proof"):
            self.assertIn(term, self.guide.read_text())
            self.assertIn(term, self.table.read_text())
        self.table.write_text(self.table.read_text() + "| our | durable | decision | here |\n")
        prior = self.guide.read_bytes()
        self.assertTrue(prior.startswith(b"# Project\r\n"))
        self.install(directory="docs")
        self.assertTrue(self.guide.read_bytes().startswith(prior))
        self.assertEqual(self.guide.read_text().count("## Project memory"), 1)
        self.assertEqual(self.guide.read_text().count("PASS key (bend)"), 1)
        self.assertEqual(self.guide.read_text().count("## Architecture checks"), 1)
        self.assertTrue(self.table.read_text().endswith("| our | durable | decision | here |\n"))
        for name in ("decisions.json", "project-memory.md", "memory.py"):
            actual = (self.registry.parent / name).read_text(encoding="utf-8")
            self.assertEqual(actual, (KIT / "verification" / name).read_text(encoding="utf-8"))
        self.assertFalse((self.registry.parent / "bend").exists())
        self.assertTrue(self.hooks.exists())
        self.assertTrue((self.skill / "SKILL.md").is_file())

    def test_bend_skill_is_self_contained_and_excluded_from_language_hints(self):
        self.install("--no-hooks")
        source = KIT / "bend2-proofs"
        expected = {p.relative_to(source) for p in source.rglob("*")
                    if p.is_file() and p.suffix in (".md", ".py", ".yaml", ".bend")}
        self.assertEqual(expected, {p.relative_to(self.skill) for p in self.skill.rglob("*") if p.is_file()})
        for path in expected:
            self.assertEqual((source / path).read_text(encoding="utf-8"),
                             (self.skill / path).read_text(encoding="utf-8"))
        self.assertIn("already installed", self.install("--no-hooks"))
        runner = [sys.executable, "-I", "verification/memory.py"]
        self.assertIn("File hints: none", self.command(*runner, "plan"))
        (self.root / "real.bend").write_text("import Base\n")
        self.assertIn("File hints: .bend(1)\n", self.command(*runner, "plan"))
        self.assertIn("No rules registered", self.command(*runner, "check", "--strict"))

    def test_installed_retry_model_matches_the_checked_polyglot_example(self):
        self.install("--no-hooks")
        example = KIT / "examples/polyglot/verification/bend/retry-owner"
        for name in ("policy.bend", "LAWS.bend", "PROOF.bend"):
            with self.subTest(name=name):
                self.assertEqual((self.skill / "references/retry" / name).read_text(),
                                 (example / name).read_text())

    def test_existing_skill_and_symlink_conflicts_precede_writes(self):
        self.skill.mkdir(parents=True)
        entry = self.skill / "SKILL.md"
        entry.write_text("Our own skill")
        self.assertIn("SKILL.md differs", self.install(succeeds=False))
        self.assertEqual(entry.read_text(), "Our own skill")
        self.assertFalse(self.guide.exists())
        self.assertFalse(self.registry.parent.exists())
        entry.unlink()
        (self.skill / "references").symlink_to(self.root.parent, target_is_directory=True)
        self.assertIn("symlink", self.install(succeeds=False))
        self.assertFalse(entry.exists())
        self.assertFalse(self.guide.exists())

    def test_upgrade_only_replaces_known_hook_entries(self):
        installer = runpy.run_path(str(KIT / "install.py"))
        self.install()
        hooks = self.hooks.read_text()
        current = installer["hook_command"]()
        old = installer["hook_command"](installer["PREVIOUS_RUNNER"])
        previous = hooks.replace(json.dumps(current), json.dumps(old))
        self.assertNotEqual(previous, hooks)
        custom = previous.replace('"timeout": 20', '"timeout": 30', 1)
        self.hooks.write_text(custom)
        self.assertIn("differs", self.install(succeeds=False))
        self.assertEqual(self.hooks.read_text(), custom)
        self.hooks.write_text(previous)
        self.install("--no-hooks")
        self.assertEqual(self.hooks.read_text(), previous)
        self.install()
        self.assertEqual(self.hooks.read_text(), hooks)
        self.assertIn("already installed", self.install())

    def test_evidence_upgrade_keeps_existing_rows_and_replaces_old_guidance_once(self):
        previous = runpy.run_path(str(KIT / "install.py"))
        old_guide = (KIT / "instructions.md").read_text() + "\n" + previous["LEGACY_EVIDENCE_HINT"] + "\n"
        self.guide.write_bytes(old_guide.replace("\n", "\r\n").encode())
        self.table.parent.mkdir()
        rows = "| old | our decision | keep | Unproven · [test](../test.py) |\r\n".encode()
        self.table.write_bytes(b"# Project memory\r\n\r\n" + previous["LEGACY_TABLE_HINT"].encode()
                               + b"\r\n\r\n| Key | Applies when | Definition or action | Evidence |\r\n"
                               + b"| --- | --- | --- | --- |\r\n" + rows)
        self.install("--memory-only")
        self.assertIn("already installed", self.install("--memory-only"))
        for path in (self.guide, self.table):
            self.assertEqual(path.read_text().count("Empirically verified"), 1)
            self.assertNotIn(previous["LEGACY_EVIDENCE_HINT"], path.read_text())
            self.assertNotIn(previous["LEGACY_TABLE_HINT"], path.read_text())
            self.assertNotIn(b"\n", path.read_bytes().replace(b"\r\n", b""))
        self.assertTrue(self.table.read_bytes().endswith(rows))

    def test_override_and_no_hooks(self):
        self.guide.write_text("Keep this\n")
        override = self.root / "AGENTS.override.md"
        override.write_text("Local instructions")
        self.install("--no-hooks")
        self.assertEqual(self.guide.read_text(), "Keep this\n")
        self.assertTrue(override.read_text().startswith("Local instructions\n\n## Project memory"))
        self.assertTrue(self.registry.exists())
        self.assertFalse(self.hooks.parent.exists())

    def test_add_cuda_guide_to_existing_full_install(self):
        self.install()
        old = "\n\n".join((KIT / name).read_text().strip()
                           for name in ("instructions.md", "proof-instructions.md"))
        self.guide.write_text(old + "\n")
        cuda = self.root / "verification/cuda.md"
        cuda.unlink()
        previous = {path: path.read_bytes() for path in (self.registry, self.table, self.hooks)}
        self.install()
        self.assertIn("already installed", self.install())
        self.assertTrue(self.guide.read_text().startswith(old))
        self.assertEqual(self.guide.read_text().count("PASS key (bend)"), 1)
        self.assertEqual(self.guide.read_text().count("verification/cuda.md"), 1)
        self.assertIn("compute-sanitizer --tool memcheck", cuda.read_text())
        self.assertEqual(previous, {path: path.read_bytes() for path in previous})
        cuda.write_text("Custom project guidance")
        self.assertIn("differs", self.install(succeeds=False))
        self.assertEqual(cuda.read_text(), "Custom project guidance")

    def test_custom_project_guide_preserved_on_upgrade(self):
        self.install()
        project = self.registry.parent / "project-memory.md"
        project.write_text("Custom evidence policy")
        old = (KIT / "instructions.md").read_text()
        self.guide.write_text(old)
        self.assertIn("project-memory.md differs", self.install(succeeds=False))
        self.assertEqual(project.read_text(), "Custom evidence policy")
        self.assertEqual(self.guide.read_text(), old)

    def test_installed_command_from_subdirectory_and_runner_change(self):
        self.install()
        events = json.loads(self.hooks.read_text())["hooks"]

        def send(event):
            command = events[event][-1]["hooks"][0]["command"]
            payload = json.dumps({"session_id": "example", "hook_event_name": event})
            return subprocess.run(["sh", "-c", command], cwd=self.root / "docs",
                                  input=payload, capture_output=True, text=True, timeout=20)

        self.assertEqual(json.loads(send("UserPromptSubmit").stdout), {})
        (self.root / "docs/architecture").mkdir()
        (self.root / "docs/architecture/example.md").write_text("Accepted")
        self.assertEqual(json.loads(send("Stop").stdout)["decision"], "block")
        (self.root / "verification/memory.py").write_text("print('runner executed')")
        result = send("Stop")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Review changed", result.stderr)
        self.assertEqual(result.stdout, "")

    def test_preserve_registry_and_merge_hooks_once(self):
        self.registry.parent.mkdir()
        self.registry.write_text('{"version":1, "rules":{"ours":{"mode":"note"}}, "custom": 123}')
        previous = self.registry.read_bytes()
        self.hooks.parent.mkdir()
        original = {"hooks": [{"type": "command", "command": "true"}]}
        self.hooks.write_text(json.dumps({"hooks": {"Stop": [original], "PreToolUse": [original]}}))
        self.install()
        self.assertIn("already installed", self.install())
        self.assertEqual(self.registry.read_bytes(), previous)
        events = json.loads(self.hooks.read_text())["hooks"]
        self.assertEqual(events["PreToolUse"], [original])
        self.assertEqual(events["Stop"][0], original)
        self.assertEqual(len(events["Stop"]), 2)
        self.assertEqual(len(events["UserPromptSubmit"]), 1)
        self.assertEqual(len(events["PostToolUse"]), 1)

    def test_conflicts_precede_any_write(self):
        self.hooks.parent.mkdir()
        for bad in ("{", '{"hooks":[]}', '{"hooks":{},"hooks":{}}'):
            self.hooks.write_text(bad)
            self.install(succeeds=False)
            self.assertFalse(self.guide.exists())
            self.assertFalse(self.table.parent.exists())
            self.assertFalse(self.registry.parent.exists())
            self.assertEqual(self.hooks.read_text(), bad)
        self.hooks.write_text("{}")
        self.registry.parent.mkdir()
        runner = self.registry.parent / "memory.py"
        runner.write_text("our own runner")
        self.assertIn("differs", self.install(succeeds=False))
        self.assertEqual(runner.read_text(), "our own runner")
        self.assertEqual(self.hooks.read_text(), "{}")
        self.assertFalse(self.guide.exists())

    def test_symlink_refused(self):
        outside = self.root.parent / "elsewhere"
        outside.mkdir()
        self.hooks.parent.symlink_to(outside, target_is_directory=True)
        self.assertIn("symlink", self.install(succeeds=False))
        self.assertFalse(any(outside.iterdir()))
        self.assertFalse(self.guide.exists())

    def test_instruction_budget(self):
        self.guide.write_text("x" * 32768)
        self.assertIn("budget", self.install(succeeds=False))
        self.assertEqual(self.guide.stat().st_size, 32768)
        self.assertFalse(self.table.exists())

    @unittest.skipUnless(shutil.which("codex"), "Codex CLI discovery is optional")
    def test_codex_reads_instructions_and_discovers_untrusted_hooks(self):
        self.install()
        home = self.root.parent / "codex-home"
        home.mkdir()
        (home / "config.toml").write_text(
            f'[projects.{json.dumps(str(self.root))}]\ntrust_level = "trusted"\n')
        env = {**os.environ, "HOME": str(home), "CODEX_HOME": str(home)}
        prompt = self.command("codex", "debug", "prompt-input", "Update the project", env=env)
        self.assertIn("verification/memory.py plan", prompt)
        self.assertIn("docs/agent-memory.md", prompt)
        self.assertIn("Unproven", prompt)
        self.assertIn("Empirically verified", prompt)
        self.assertIn("Hypothetical Proof", prompt)
        self.assertIn("Model proven", prompt)
        self.assertIn("NVIDIA Compute Sanitizer", prompt)
        self.assertIn("verification/cuda.md", prompt)
        with subprocess.Popen(["codex", "app-server", "--stdio"], cwd=self.root, env=env,
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL, text=True) as server:
            def request(method, params, number=None):
                msg = {"method": method, "params": params}
                if number is not None:
                    msg["id"] = number
                print(json.dumps(msg), file=server.stdin, flush=True)
                if number is not None:
                    for line in server.stdout:
                        reply = json.loads(line)
                        if reply.get("id") == number:
                            return reply["result"]
                    self.fail("Codex app-server exited before its reply")

            timeout = Timer(30, server.kill)
            timeout.start()
            try:
                request("initialize", {"clientInfo": {"name": "example", "version": "1.0"},
                                       "capabilities": {"experimentalApi": True}}, 0)
                request("initialized", {})
                listing, = request("skills/list", {"cwds": [str(self.root / "docs")]}, 2)["data"]
                self.assertFalse(listing["errors"])
                skill, = [item for item in listing["skills"] if item["name"] == "bend2-proofs"
                          and item["scope"] == "repo"]
                self.assertTrue(skill["enabled"])
                self.assertEqual(Path(skill["path"]), self.skill / "SKILL.md")
                entry, = request("hooks/list", {"cwds": [str(self.root)]}, 1)["data"]
                self.assertFalse(entry["errors"])
                project = [h for h in entry["hooks"] if h["source"] == "project"]
                self.assertEqual({h["eventName"] for h in project},
                                 {"userPromptSubmit", "postToolUse", "stop"})
                self.assertTrue(all(h["trustStatus"] == "untrusted" for h in project))
            finally:
                timeout.cancel()
                server.terminate()


if __name__ == "__main__":
    unittest.main()
