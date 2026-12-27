"""Repository-local architecture decisions, live checks and advisory Codex hooks."""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import NamedTemporaryFile

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = "verification/decisions.json"
CACHE = ROOT / ".project-memory-cache"
DEFAULT_DIRS = ["docs/architecture", "docs/adr", "adr"]
ERRORS = (ValueError, OSError, subprocess.SubprocessError)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def file_hash(path):
    state = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(256 * 1024), b""):
            state.update(block)
    return state.digest()


def unique(items):
    result = {}
    for key, value in items:
        require(key not in result, f"Duplicate JSON key {key!r}")
        result[key] = value
    return result


def local(name):
    require(isinstance(name, str) and name and "\\" not in name, f"Invalid path {name!r}")
    path = Path(name)
    require(not path.is_absolute() and ".." not in path.parts and path.parts
            and path.parts[0] not in (".git", CACHE.name), f"Use repository paths only: {name!r}")
    here = ROOT
    for part in path.parts:
        here /= part
        require(not here.is_symlink(), f"Unexpected symlink at {here}")
    return here


def load():
    data = json.loads(local(REGISTRY).read_text(encoding="utf-8"), object_pairs_hook=unique)
    require(isinstance(data, dict) and data.get("version") == 1
            and isinstance(data.get("rules"), dict), f"Invalid {REGISTRY}")
    dirs = data.get("decision_dirs", DEFAULT_DIRS)
    require(isinstance(dirs, list), "decision_dirs must be a list")
    for name in dirs:
        local(name)
    for key, rule in data["rules"].items():
        require(re.fullmatch("[a-z][a-z0-9-]{0,63}", key) and isinstance(rule, dict),
                f"Invalid rule {key!r}")
        mode = rule.get("mode")
        require(mode in ("bend", "native", "note", "deferred"), f"{key}: invalid mode")
        local(rule.get("decision"))
        fields = ["reason"]
        arrays = []
        if mode in ("bend", "native"):
            arrays.extend(["inputs", "check"])
        if mode == "bend":
            fields.append("coverage")
            arrays.extend(["laws", "regression"])
        for field in fields:
            require(isinstance(rule.get(field), str) and rule[field].strip(), f"{key}: need {field}")
        for field in arrays:
            value = rule.get(field)
            require(isinstance(value, list) and value and all(isinstance(s, str) and s.strip() for s in value),
                    f"{key}: need a nonempty list of strings for {field}")
    return data


def listed(*options):
    result = subprocess.run(["git", "--no-optional-locks", "-c", "core.fsmonitor=false",
                             "ls-files", "-z", *options],
                            cwd=ROOT, capture_output=True, timeout=10, check=True)
    return {os.fsdecode(name) for name in result.stdout.split(b"\0")
            if name and not name.startswith(b".project-memory-cache/")}


def files():
    # An unstaged deletion still appears in the index. Check the current tree.
    return listed("--cached", "--others", "--exclude-standard") - listed("--deleted")


def atomic(path, value):
    with NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, delete=False) as out:
        json.dump(value, out, indent=2, ensure_ascii=False)
        out.write("\n")
    os.replace(out.name, path)


def cache(name):
    require(not CACHE.is_symlink(), "Unexpected cache symlink")
    CACHE.mkdir(mode=0o700, exist_ok=True)
    ignore = CACHE / ".gitignore"
    if not ignore.exists():
        with ignore.open("x") as stream:
            stream.write("*\n")
    path = CACHE / name
    require(not path.is_symlink(), "Unexpected state symlink")
    return path


def decision_hash(rule):
    text = local(rule["decision"]).read_text(encoding="utf-8")
    require(text.strip(), f"Empty decision {rule['decision']}")
    return digest(text.encode())


def backlog(data, names):
    prefixes = tuple(Path(d).as_posix().lower() + "/" for d in data.get("decision_dirs", DEFAULT_DIRS))
    found = {name for name in names if name.lower().startswith(prefixes)
             and Path(name).suffix.lower() in (".md", ".mdx", ".adoc", ".rst")
             and Path(name).stem.lower() not in ("readme", "index", "template")}
    return found - {r["decision"] for r in data["rules"].values()}


def plan(data, names, show_all):
    excluded = ("verification/", ".codex/", ".agents/skills/", "docs/")
    sources = [Path(n) for n in sorted(names) if not n.startswith(excluded)]
    extensions = Counter(p.suffix.lower() for p in sources if p.suffix.lower() not in
                         ("", ".md", ".rst", ".txt", ".adoc"))
    print("File hints:", " ".join(f"{k}({n})" for k, n in extensions.most_common(16)) or "none")
    manifests = [str(p) for p in sources if p.name in (
        "Cargo.toml", "go.mod", "package.json", "deno.json", "pyproject.toml", "pom.xml", "build.gradle",
        "build.gradle.kts", "Makefile", "Gemfile", "composer.json", "mix.exs", "pubspec.yaml", "build.zig",
        "Package.swift", "dune-project", "gleam.toml", "CMakeLists.txt") or p.suffix in (".csproj", ".sln", ".fsproj")]
    print("Build hints:", ", ".join(manifests[:12]) or "inspect project tools")
    rows = []
    for key, rule in data["rules"].items():
        try:
            status = "" if rule.get("reviewed") == decision_hash(rule) else " REVIEW"
        except ERRORS:
            status = " MISSING OR EMPTY"
        scope = ", ".join(rule["inputs"][:3]) if rule["mode"] in ("native", "bend") else ""
        label = f"{key} [{rule['mode']}{status}] {rule['decision']}"
        rows.append((not status, label + (" -> " + scope if scope else "")))
    pending = sorted(backlog(data, names))
    for group in ([row for _, row in sorted(rows)], ["UNCLASSIFIED " + n for n in pending]):
        for line in group if show_all else group[:20]:
            print(line)
        if len(group) > 20 and not show_all:
            print(f"{len(group) - 20} more. Use plan --all for the full list.")
    print("Review affected decisions and new constraints using verification/project-memory.md.")


def fingerprint(key, rule, names):
    paths = {"verification/memory.py", rule["decision"]}
    inputs = list(rule["inputs"])
    if rule["mode"] == "bend":
        inputs.append("verification/bend/" + key)
    for entry in inputs:
        path = local(entry)
        prefix = path.relative_to(ROOT).as_posix()
        selected = {p for p in names if p.startswith(prefix + "/")} if path.is_dir() else {prefix} & names
        require(selected, f"{key}: missing, empty or ignored input {entry}")
        paths.update(selected)
    state = hashlib.sha256(json.dumps(rule, sort_keys=True).encode())
    for name in sorted(paths):
        path = local(name)
        require(path.is_file(), f"{key}: missing or unsupported input {name}")
        state.update(os.fsencode(name) + b"\0")
        state.update(file_hash(path))
    return state.hexdigest()


def run(argv, cwd=ROOT):
    result = subprocess.run(argv, cwd=cwd, capture_output=True, text=True, errors="replace", timeout=300,
                            env={**os.environ, "BEND_NO_TELEMETRY": "1"})
    if result.returncode:
        raise ValueError(f"{argv[0]} exited {result.returncode}\n{result.stdout[-4000:]}\n{result.stderr[-4000:]}")
    return result.stdout.strip()


def prove(key, rule):
    directory = local("verification/bend/" + key)
    laws = local(f"verification/bend/{key}/LAWS.bend").read_text(encoding="utf-8")
    proof = local(f"verification/bend/{key}/PROOF.bend").read_text(encoding="utf-8")
    declared = re.findall(r"^law[ \t]+(\w+)[ \t]*:", laws, re.M)
    proved = re.findall(r"^def[ \t]+Laws\.(\w+)[ \t]*\(", proof, re.M)
    require(re.search(r"^import \./LAWS\.bend as Laws[ \t]*$", proof, re.M)
            and sorted(rule["laws"]) == sorted(declared) == sorted(proved),
            f"{key}: registry, law declarations, import and proof names must agree")
    result = run(["bend", "PROOF.bend", "--verdict"], directory)
    require("ALL PROOFS CHECK" in result, f"{key}: no BendTT verdict\n{result[-2000:]}")
    print(f"{key}: BendTT verified {len(declared)} laws")


def verify(key, rule):
    stamp = cache("passed-" + key)
    atomic(stamp, None)
    before = fingerprint(key, rule, files())
    if rule["mode"] == "bend":
        prove(key, rule)
    output = run(rule["check"])
    if rule["mode"] == "bend":
        match = re.fullmatch(r"CONFORMANCE ([1-9][0-9]*)", output.split("\n")[-1])
        require(match, f"{key}: adapter must end with CONFORMANCE and a positive comparison count")
        print(f"{key}: {match[0]}. Scope: {rule['coverage']}")
        run(rule["regression"])
    require(load()["rules"].get(key) == rule and before == fingerprint(key, rule, files()),
            f"{key}: inputs changed during checks. Rerun.")
    atomic(stamp, before)
    print(f"PASS {key} ({rule['mode']})")


def check(data, names, keys, strict):
    failures = 0
    if not keys or strict:
        for name in sorted(backlog(data, names)):
            print("UNCLASSIFIED", name)
            failures += int(strict)
        for folder in sorted((ROOT / "verification/bend").glob("*")):
            if folder.is_dir() and data["rules"].get(folder.name, {}).get("mode") != "bend":
                print("UNREGISTERED Bend directory", folder)
                failures += 1
    for key in keys or data["rules"]:
        rule = data["rules"][key]
        try:
            require(decision_hash(rule) == rule.get("reviewed"), f"Review decision {rule['decision']}")
            if rule["mode"] in ("note", "deferred"):
                print(rule["mode"].upper(), key, rule["reason"])
                failures += int(strict and rule["mode"] == "deferred")
            else:
                verify(key, rule)
        except ERRORS as exc:
            print(f"FAIL {key}: {exc}", file=sys.stderr)
            failures += 1
    if not data["rules"]:
        print("No rules registered. No implementation checks ran.")
    return int(failures > 0)


def snapshot():
    data, names = load(), files()
    pending = {name: file_hash(local(name)).hex() for name in backlog(data, names)}
    rules, gaps = {}, []
    for key, rule in data["rules"].items():
        try:
            require(rule.get("reviewed") == decision_hash(rule), "Stale decision")
            if rule["mode"] in ("native", "bend"):
                rules[key] = fingerprint(key, rule, names)
                stamp = cache("passed-" + key)
                if not stamp.exists() or json.loads(stamp.read_text()) != rules[key]:
                    gaps.append(key)
            elif rule["mode"] == "deferred":
                rules[key] = "deferred"
                gaps.append(key)
            else:
                rules[key] = "note"
        except ERRORS:
            rules[key] = "invalid"
            gaps.append(key)
    return {"pending": pending, "rules": rules}, gaps


def worktree():
    # At most one edit reminder per turn. Skip content hashing until Stop.
    state = hashlib.sha256()
    for name in sorted(files()):
        try:
            info = (ROOT / name).lstat()
            metadata = (info.st_mtime_ns, info.st_size)
        except FileNotFoundError:
            metadata = None
        state.update(os.fsencode(name) + b"\0" + str(metadata).encode())
    return state.hexdigest()


def retry(event):
    if event.get("stop_hook_active"):
        return {"systemMessage": "Project memory verification remains incomplete. Automatic retry stopped."}
    return {"decision": "block", "reason": (
        "A changed architecture rule, decision or check needs review. Follow verification/project-memory.md "
        "and run python3 -I verification/memory.py plan, then check the affected rules in the normal sandbox. "
        "Respect the task, accepted policy and permissions. Report any unresolved gap or intentional failure."
    )}


def hook(event):
    kind = event["hook_event_name"]
    path = cache("session-" + digest(event["session_id"].encode()))
    if kind == "UserPromptSubmit":
        try:
            before, _ = snapshot()
        except ERRORS:
            before = None
        atomic(path, {"before": before, "tree": worktree()})
        return {}
    if not path.exists():
        return {"systemMessage": "Project memory baseline unavailable. Check affected rules before finishing."}
    state = json.loads(path.read_text())
    if kind == "PostToolUse" and "tree" in state and state["tree"] != worktree():
        del state["tree"]
        atomic(path, state)
        return {"hookSpecificOutput": {"hookEventName": kind, "additionalContext": (
            "Project files changed. Review durable constraints per verification/project-memory.md, "
            "then run python3 -I verification/memory.py check for affected rules in the normal sandbox."
        )}}
    if kind == "Stop":
        try:
            now, gaps = snapshot()
        except ERRORS:
            return retry(event)
        before = state["before"]
        if before is None:
            return retry(event) if gaps or now["pending"] else {}
        changed = any(before["pending"].get(k) != v for k, v in now["pending"].items())
        removed = before["rules"].keys() - now["rules"].keys()
        downgraded = any(v in ("note", "deferred") and before["rules"].get(k) not in
                         (None, "note", "deferred") for k, v in now["rules"].items())
        if changed or removed or downgraded or any(
                before["rules"].get(k) != now["rules"][k] for k in gaps):
            return retry(event)
    return {}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    planning = sub.add_parser("plan", help="Show language hints, decisions and review gaps")
    planning.add_argument("--all", action="store_true", help="List every decision")
    sub.add_parser("hook", help="Read a Codex hook event on stdin")
    sub.add_parser("review", help="Record a reviewed decision revision").add_argument("keys", nargs="+")
    checks = sub.add_parser("check", help="Run live checks, defaulting to every rule")
    checks.add_argument("keys", nargs="*")
    checks.add_argument("--strict", action="store_true", help="Require a full review and no deferred rules")
    args = parser.parse_args()
    if args.action == "hook":
        try:
            response = hook(json.load(sys.stdin))
        except ERRORS + (TypeError, KeyError, AttributeError):
            response = {"systemMessage": "Project memory hook unavailable. Run the project checks manually."}
        print(json.dumps(response))
        return 0
    data = load()
    if args.action == "plan":
        plan(data, files(), args.all)
        return 0
    for key in args.keys:
        require(key in data["rules"], f"Unknown rule {key}")
    if args.action == "review":
        for key in args.keys:
            rule = data["rules"][key]
            rule["reviewed"] = decision_hash(rule)
        atomic(local(REGISTRY), data)
        print("Recorded decision revisions for", ", ".join(args.keys))
        return 0
    require(not (args.strict and args.keys), "Use --strict without keys to check the full project")
    return check(data, files(), args.keys, args.strict)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except ERRORS as error:
        sys.exit(f"Project memory: {error}")
