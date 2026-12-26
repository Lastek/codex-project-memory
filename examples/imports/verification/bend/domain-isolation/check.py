"""Check static Python imports against the proven Bend import policy."""

import ast
from collections import defaultdict
from importlib.util import resolve_name
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile


SPEC = Path(__file__).resolve().parent
ROOT = SPEC.parents[2]
SOURCE = ROOT / "src" / "shop"
PACKAGE = SOURCE.name
# This maps source names to Bend constructors. Only policy.bend decides permissions.
LAYERS = {"api": "Api", "service": "Service", "domain": "Domain",
          "core": "Core", "store": "Store"}
SPEC_FILES = ("policy.bend", "LAWS.bend", "PROOF.bend")


class Failure(Exception):
    def __init__(self, message, detail=""):
        super().__init__(message)
        self.detail = detail


def source_files():
    if SOURCE.is_symlink() or SOURCE.parent.is_symlink():
        raise Failure("Use a real source directory.")
    if not SOURCE.is_dir():
        raise Failure("Missing source directory.")
    for directory, folders, files in os.walk(SOURCE, onerror=raise_io):
        for name in folders + files:
            path = Path(directory) / name
            if path.is_symlink():
                raise Failure("Symlink inside the source tree.", str(path))
        for name in files:
            if name.endswith(".py"):
                yield Path(directory) / name


def raise_io(error):
    raise error


def modules(node, package, where):
    if isinstance(node, ast.Import):
        yield from (item.name for item in node.names)
    elif isinstance(node, ast.ImportFrom):
        try:
            base = resolve_name("." * node.level + (node.module or ""), package)
        except ImportError as error:
            raise Failure("Unresolvable relative import.", where) from error
        for item in node.names:
            yield base + "." + item.name


def collect(paths):
    edges = defaultdict(list)
    seen = set()
    for file in paths:
        parts = file.relative_to(SOURCE).with_suffix("").parts
        location = file.relative_to(ROOT).as_posix()
        try:
            tree = ast.parse(file.read_bytes(), filename=location)
        except (SyntaxError, ValueError) as error:
            raise Failure("Python parse error.", str(error)) from error
        if parts == ("__init__",):
            if any(not (isinstance(x, ast.Expr) and isinstance(x.value, ast.Constant)
                        and isinstance(x.value.value, str)) for x in tree.body):
                raise Failure("The package root must be empty or contain only a docstring.", location)
            continue
        if parts[0] not in LAYERS:
            raise Failure("Unmapped source layer.", location)
        src = LAYERS[parts[0]]
        seen.add(parts[0])
        package = ".".join((PACKAGE,) + parts[:-1])
        for node in ast.walk(tree):
            if not isinstance(node, (ast.Import, ast.ImportFrom)):
                continue
            where = f"{location}:{node.lineno}"
            for name in modules(node, package, where):
                if name in (PACKAGE, "src." + PACKAGE) or name.startswith("src." + PACKAGE + "."):
                    raise Failure("Use a specific module under the configured package.", where)
                if not name.startswith(PACKAGE + "."):
                    continue
                target = name.split(".")[1]
                if target not in LAYERS:
                    raise Failure("Unmapped package import.", f"{where} imports {name}")
                dst = LAYERS[target]
                if src != dst:
                    edges[src, dst].append(where)
    missing = set(LAYERS).difference(seen)
    if missing:
        raise Failure("Missing expected source layers.", ", ".join(sorted(missing)))
    if not edges:
        raise Failure("No cross-layer imports observed.")
    return edges


def obligations(edges):
    # Only fixed constructor names enter generated Bend. Filenames and source
    # text remain in the Python diagnostic map, outside the generated program.
    lines = ["import Base", "import ./policy.bend as P", "import ./LAWS.bend as Laws",
             "import ./PROOF.bend as Proof", "",
             "def boundary(via: List<P.Layer>) -> {Laws.path(via, P.Domain{}, P.Store{}) == False{} : Bool}:",
             "  Laws.domain_cannot_reach_storage(via)", ""]
    for src, dst in sorted(edges):
        lines.extend([f"def edge_{src}_{dst}() -> {{P.allows(P.{src}{{}}, P.{dst}{{}}) == True{{}} : Bool}}:",
                      "  {==}", ""])
    return "\n".join(lines)


def verify():
    edges = collect(sorted(source_files()))
    with tempfile.TemporaryDirectory(prefix="layer-check-") as tmp:
        work = Path(tmp)
        for name in SPEC_FILES:
            (work / name).write_bytes((SPEC / name).read_bytes())
        (work / "Imports.bend").write_text(obligations(edges), encoding="utf-8")
        proc = subprocess.run(["bend", "Imports.bend", "--verdict"], cwd=work, text=True,
                              capture_output=True, timeout=180,
                              env={**os.environ, "BEND_NO_TELEMETRY": "1"})
    output = proc.stdout + proc.stderr
    if proc.returncode or "ALL PROOFS CHECK" not in output:
        match = re.search(r"Location: edge_([A-Za-z]+)_([A-Za-z]+)\b", output)
        if match and match.groups() in edges:
            pair = match.groups()
            raise Failure(f"Unproven import {pair[0]} -> {pair[1]}.", "\n".join(edges[pair]))
        raise Failure("Bend could not establish the import policy and its proofs.", output)
    return len(edges)


if __name__ == "__main__":
    try:
        print(f"CONFORMANCE {verify()}")
    except Failure as error:
        print(f"FAIL  {error}\n{error.detail}", file=sys.stderr)
        sys.exit(1)
    except (OSError, subprocess.TimeoutExpired) as error:
        print(f"FAIL  {error}", file=sys.stderr)
        sys.exit(2)
