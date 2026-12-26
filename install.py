"""Install or extend project memory in a Git checkout. Review the diff before trusting hooks."""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess


HERE = Path(__file__).resolve().parent
CUDA_HINT = ("When writing or changing CUDA kernels, consider NVIDIA Compute Sanitizer on a focused "
             "GPU test. See `verification/cuda.md` for tool selection.")
LEGACY_CUDA_HINT = (
    "When writing or changing CUDA kernels, consider NVIDIA Compute Sanitizer on a focused "
    "GPU test. See `verification/cuda.md` for tool selection and the Conda `cuda` environment."
)
# Upgrade only unedited copies of previously distributed CUDA guides.
PREVIOUS_CUDA_GUIDES = {
    "aa6ed7d58588c6c2e9419d9703975ac9335bef686945c138b4e2552e9a31cde4",
    "114498041b47a69e64b20d492395ee78504ddbb8f8bb6f83a8bdf7b3b9cbaf47",
}


def hook_command():
    # Codex trusts the command string. Bind it to the reviewed runner as well.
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


def merge_hooks(previous):
    data = json.loads(previous, object_pairs_hook=unique_keys) if previous is not None else {}
    if not isinstance(data, dict) or not isinstance(data.setdefault("hooks", {}), dict):
        raise ValueError("Expected a hooks object in .codex/hooks.json")
    changed = False
    for event in ("UserPromptSubmit", "PostToolUse", "Stop"):
        entries = data["hooks"].setdefault(event, [])
        if not isinstance(entries, list):
            raise ValueError(f"Expected an array for {event} in .codex/hooks.json")
        entry = {"hooks": [{"type": "command", "command": hook_command(), "timeout": 20}]}
        if event == "PostToolUse":
            entry["matcher"] = "^(apply_patch|Bash)$"
        if entry in entries:
            continue
        if "verification/memory.py" in json.dumps(entries):
            raise ValueError(f"Existing project memory hook for {event} differs. Merge manually.")
        entries.append(entry)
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
    if read(table) is None:
        changes[table] = template("table.md")
    elif not installed:
        raise ValueError(f"Existing {table} left untouched. Review and merge manually.")

    blocks = [] if installed else [base]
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
        for name, content in files.items():
            current = read(name)
            if current is not None:
                current = current.replace("\r\n", "\n")
            if current is None or (installed and name == "verification/cuda.md"
                                   and hashlib.sha256(current.encode()).hexdigest() in PREVIOUS_CUDA_GUIDES):
                changes[name] = content
            elif current != content:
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
            hooks = ".codex/hooks.json"
            current = read(hooks)
            merged = merge_hooks(current)
            if merged != current:
                changes[hooks] = merged

    if blocks:
        separator = "" if not previous else ("\n" if previous.endswith("\n") else "\n\n")
        updated = previous + separator + "\n\n".join(blocks) + "\n"
        if len(updated.encode()) > 32768:
            raise ValueError("This would exceed Codex's default instruction budget. Shorten the guide first.")
        changes[guide] = updated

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
