"""Install or extend project memory in a Git checkout. Review the diff before trusting hooks."""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess


HERE = Path(__file__).resolve().parent
# Bundle the skill's resources explicitly. Never copy local caches or scratch files.
BEND_SKILL_FILES = (
    "SKILL.md", "agents/openai.yaml", "scripts/check_examples.py",
    *(f"references/{example}/{name}.bend"
      for example in ("layers", "retry", "tickets")
      for name in ("policy", "LAWS", "PROOF", "demo")),
)
CUDA_HINT = ("When writing or changing CUDA kernels, consider NVIDIA Compute Sanitizer on a focused "
             "GPU test. See `verification/cuda.md` for tool selection.")
LEGACY_CUDA_HINT = (
    "When writing or changing CUDA kernels, consider NVIDIA Compute Sanitizer on a focused "
    "GPU test. See `verification/cuda.md` for tool selection and the Conda `cuda` environment."
)
LEGACY_EVIDENCE_HINT = (
    "Record accepted decisions and reusable engineering lessons even without a Bend proof. "
    "Start each new or revised Evidence cell with `Unproven` and cite the decision, test or observation. "
    "Use `Model proven` only for a claim covered by a named Bend law after a fresh `PASS key (bend)` for that rule. "
    "Link the proof and implementation check. Keep broader advice separate. Restore `Unproven` if evidence "
    "goes stale or checks fail, and report the gap. Definitions need no label."
)
LEGACY_TABLE_HINT = (
    "Start decision and lesson evidence with `Unproven` by default. "
    "`Model proven` covers only the named Bend law. Cite other evidence either way."
)
# Upgrade only unedited copies of previously distributed files and matching hooks.
PREVIOUS_RUNNER = "e1ce0fa161fc689a09645f810597252fb34140802f57a38d1953f479a1a9ef87"
PREVIOUS_FILES = {
    "verification/memory.py": {PREVIOUS_RUNNER},
    ".agents/skills/bend2-proofs/SKILL.md": {
        "aa05125b579597e539992aca01ace9996cd657fe44cadf942cfff2d766aea1b5",
        "9e4c2b9643ce37abd08ea949d9a84e569a082d384a05060ec02b0a466621d04e",
        "3509c779013d556d5998b2f2d08512a85aeda8d5d49f5bfb8bed8069d9d0b765",
        "adeeefd8f86c801e1a07e76c9342cc291e1a1aeb7d83fa016d05a23ebc65a378",
        "9467d736c0a6ae0a8301b5b6b53afdf66bbf656a2e063acedf2ed8556dd97df8",
    },
    ".agents/skills/bend2-proofs/scripts/check_examples.py": {
        "046953e2f83be4ca026c22d04d95c887f706aca9cda0d11c7bae571259c146c4",
    },
    ".agents/skills/bend2-proofs/references/retry/policy.bend": {
        "9b2322617a0edec8c07c2a791325e47de7e17bcf99d881c7af7e5af4faf7bf9b",
    },
    ".agents/skills/bend2-proofs/references/retry/LAWS.bend": {
        "b5f8f8667a17ad1d353628b78ca98a90e39d1cd7a32e9c211d9fb391ff19b3ba",
    },
    ".agents/skills/bend2-proofs/references/retry/PROOF.bend": {
        "8b945bf31d5fa347225ca86b83a6ac8fd3eb1a8acb17cb3fd04d63e9b62675d2",
    },
    ".agents/skills/bend2-proofs/references/retry/demo.bend": {
        "4f0990d79a079891a4ffe784d473f52b32ebfd7a4a2ae2c1b511c510d90247f5",
    },
    "verification/project-memory.md": {
        "99725cd9b00d7c23dd0efa9368dfb2f59d25b339b15d142f298ee4a215f340d5",
        "e700358e7cbb4e7946d3b2cad299dcf353dab050b2f37531f2ead4197a8ccaf3",
        "8546d2ff339a77646ec6669f31ac97aa7cdec4cdca15f886820e6de36e731c7f",
        "228cf1a5ecf3f6d07878ce744ec06b33e491936591b85131aa6613dd1fb4f306",
        "4c604167384a7fbc5119152b3e5103ce2ceced0aefdd423fead57f55246d58ad",
        "c53b2c396a912f94e0501b4ccac55c5c67c97ccdff8a8b002bf869f28038b022",
        "9bc330c2486aede45f09c17ca8c553051bf0fb4137a1f8c06946069371a7634b",
        "64a1fd1ececf2140eeac294ababf62420eeb16753eed6a93897c3e6f1075d0bf",
    },
    "verification/cuda.md": {
        "aa6ed7d58588c6c2e9419d9703975ac9335bef686945c138b4e2552e9a31cde4",
        "114498041b47a69e64b20d492395ee78504ddbb8f8bb6f83a8bdf7b3b9cbaf47",
    },
}


def hook_command(expected=None):
    # Codex trusts the command string. Bind it to the reviewed runner as well.
    if expected is None:
        runner = (HERE / "verification/memory.py").read_text(encoding="utf-8")
        expected = hashlib.sha256(runner.encode()).hexdigest()
    return (
        'root=$(git rev-parse --show-toplevel) && cd "$root" && '
        "python3 -I -B -c 'import hashlib, sys; "
        f'hashlib.sha256(sys.stdin.buffer.read().replace(b"\\r\\n", b"\\n")).hexdigest() == "{expected}" '
        'or sys.exit("Review changed project memory runner before running hooks")'
        "' < verification/memory.py && python3 -I -B verification/memory.py hook"
    )


def unique_keys(pairs):
    data = dict(pairs)
    if len(data) != len(pairs):
        raise ValueError("Duplicate JSON keys. Resolve them before installing.")
    return data


def hook_entry(event, command):
    entry = {"hooks": [{"type": "command", "command": command, "timeout": 20}]}
    if event == "PostToolUse":
        entry["matcher"] = "^(apply_patch|Bash)$"
    return entry


def merge_hooks(previous, *, installed):
    data = json.loads(previous, object_pairs_hook=unique_keys) if previous is not None else {}
    if not isinstance(data, dict) or not isinstance(data.setdefault("hooks", {}), dict):
        raise ValueError("Expected a hooks object in .codex/hooks.json")
    changed = False
    command = hook_command()
    for event in ("UserPromptSubmit", "PostToolUse", "Stop"):
        entries = data["hooks"].setdefault(event, [])
        if not isinstance(entries, list):
            raise ValueError(f"Expected an array for {event} in .codex/hooks.json")
        entry = hook_entry(event, command)
        existing = [item for item in entries if "verification/memory.py" in json.dumps(item)]
        if not existing:
            entries.append(entry)
        elif existing == [entry]:
            continue
        elif installed and existing == [hook_entry(event, hook_command(PREVIOUS_RUNNER))]:
            entries[entries.index(existing[0])] = entry
        else:
            raise ValueError(f"Existing project memory hook for {event} differs. Merge manually.")
        changed = True
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n" if changed else previous


def install(root, *, memory_only, no_hooks):
    # Collect changes first so conflicts in later files leave the checkout intact.
    changes = {}

    def read(name):
        path = root
        for part in Path(name).parts:
            path = path / part
            if path.is_symlink():
                raise ValueError(f"Review this symlink manually before installing: {path}")
            if path != root / name and path.exists() and not path.is_dir():
                raise ValueError(f"Expected a directory at {path}")
        if path.exists():
            if not path.is_file():
                raise ValueError(f"Expected a regular file at {path}")
            return path.read_bytes().decode("utf-8")
        return None

    def template(name):
        return (HERE / name).read_text(encoding="utf-8")

    guide = "AGENTS.md"
    previous = read(guide) or ""
    override = read("AGENTS.override.md")
    if override is not None:
        if not override.strip():
            raise ValueError("Resolve the empty AGENTS.override.md before installing.")
        guide, previous = "AGENTS.override.md", override

    base = template("instructions.md").strip()
    installed = base in previous.replace("\r\n", "\n")
    if not installed and ("## project memory" in previous.lower() or "docs/agent-memory.md" in previous):
        raise ValueError(f"Project memory guidance already exists in {guide}. Merge manually.")
    table = "docs/agent-memory.md"
    current_table = read(table)
    if current_table is None:
        changes[table] = template("table.md")
    elif not installed:
        raise ValueError(f"Existing {table} left untouched. Review and merge manually.")
    elif LEGACY_TABLE_HINT in current_table.splitlines()[:4]:
        hint = next(line for line in template("table.md").splitlines() if line.startswith("Label decision"))
        changes[table] = current_table.replace(LEGACY_TABLE_HINT, hint, 1)

    blocks = [] if installed else [base]
    evidence = template("evidence-instructions.md").strip()
    if evidence not in previous.replace("\r\n", "\n"):
        if installed and previous.count(LEGACY_EVIDENCE_HINT) == 1 and LEGACY_EVIDENCE_HINT in previous.splitlines():
            newline = "\r\n" if "\r\n" in previous else "\n"
            previous = previous.replace(LEGACY_EVIDENCE_HINT, evidence.replace("\n", newline), 1)
            changes[guide] = previous
        elif "PASS key (bend)" in previous or "`Empirically verified`" in previous:
            raise ValueError(f"Existing evidence guidance in {guide} differs. Merge manually.")
        else:
            blocks.append(evidence)
    if not memory_only:
        extra = template("proof-instructions.md").strip()
        if extra not in previous.replace("\r\n", "\n"):
            if "verification/memory.py" in previous or extra.splitlines()[0] in previous:
                raise ValueError(f"Existing proof guidance in {guide} differs. Merge manually.")
            blocks.append(extra)
        if installed and previous.count(LEGACY_CUDA_HINT) == 1 and LEGACY_CUDA_HINT in previous.splitlines():
            previous = previous.replace(LEGACY_CUDA_HINT, CUDA_HINT, 1)
            changes[guide] = previous
        if CUDA_HINT not in previous:
            if "verification/cuda.md" in previous:
                raise ValueError(f"Existing CUDA guidance in {guide} differs. Merge manually.")
            blocks.append(CUDA_HINT)
        # Reuse the skill body for projects whose contributors lack the personal skill.
        _, separator, cuda = template("cuda-sanitizer/SKILL.md").partition("\n---\n")
        if not separator or not cuda.strip():
            raise ValueError("Missing CUDA guidance in cuda-sanitizer/SKILL.md")
        files = {
            "verification/memory.py": template("verification/memory.py"),
            "verification/project-memory.md": template("verification/project-memory.md"),
            "verification/cuda.md": cuda.lstrip(),
        }
        for resource in BEND_SKILL_FILES:
            name = f"bend2-proofs/{resource}"
            files[f".agents/skills/{name}"] = template(name)
        hooks = ".codex/hooks.json"
        for name, content in files.items():
            current = read(name)
            if current is not None:
                current = current.replace("\r\n", "\n")
            previous_versions = PREVIOUS_FILES.get(name, ())
            if current == content:
                continue
            if current is None:
                changes[name] = content
            elif installed and hashlib.sha256(current.encode()).hexdigest() in previous_versions:
                if name == "verification/memory.py" and no_hooks and (root / hooks).exists():
                    print("Keeping the previous runner with existing hooks. Rerun without --no-hooks to upgrade both.")
                    continue
                changes[name] = content
            else:
                raise ValueError(f"Existing {name} differs. Review and merge manually.")
        registry = "verification/decisions.json"
        current = read(registry)
        if current is None:
            changes[registry] = template(registry)
        else:
            data = json.loads(current, object_pairs_hook=unique_keys)
            if not (isinstance(data, dict) and data.get("version") == 1
                    and isinstance(data.get("rules"), dict)):
                raise ValueError(f"Unknown format in {registry}. Review and merge manually.")
        if not no_hooks:
            current = read(hooks)
            merged = merge_hooks(current, installed=installed)
            if merged != current:
                changes[hooks] = merged

    if blocks:
        separator = "" if not previous else ("\n" if previous.endswith("\n") else "\n\n")
        updated = previous + separator + "\n\n".join(blocks) + "\n"
        changes[guide] = updated
    if guide in changes and len(changes[guide].encode()) > 32768:
        raise ValueError("This would exceed Codex's default instruction budget. Shorten the guide first.")

    for name, content in changes.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content.encode("utf-8"))
        print(f"Updated {path}")
    if not changes:
        print("Project memory already installed.")
    else:
        print("Review the changes and start a fresh Codex session in this project.")
    if not memory_only and not no_hooks:
        print("Review verification/memory.py and the project commands in /hooks before trusting them.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path, help="Git repository or a directory inside it")
    parser.add_argument("--memory-only", action="store_true", help="Install only the Markdown memory workflow")
    parser.add_argument("--no-hooks", action="store_true", help="Leave project hook settings untouched")
    args = parser.parse_args()
    result = subprocess.run(
        ["git", "-C", str(args.checkout.resolve()), "rev-parse", "--show-toplevel"],
        capture_output=True, text=True,
    )
    if result.returncode:
        parser.error("Choose an existing Git working tree.")
    try:
        install(Path(result.stdout.rstrip("\n")).resolve(),
                memory_only=args.memory_only, no_hooks=args.no_hooks)
    except (OSError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
