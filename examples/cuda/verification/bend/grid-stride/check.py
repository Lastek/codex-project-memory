"""Compare a freshly compiled CUDA histogram with Bend's thread assignment."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

RULE = Path(__file__).resolve().parent
SRC = RULE.parents[2] / "src"
GRIDS = ((1, 1), (1, 32), (2, 32), (1, 64), (3, 31), (3, 64))
LIMIT = 513
UNTOUCHED = 2**32 - 1


def cases():
    for blocks, threads in GRIDS:
        w = blocks * threads
        for n in sorted({0, 1, w-1, w, w+1, 2*w-1, 2*w, 2*w+1, LIMIT}):
            yield blocks, threads, n


def run(argv, *, cwd=RULE, data=None):
    return subprocess.run(argv, cwd=cwd, input=data, stdout=subprocess.PIPE, text=True,
                          timeout=90, check=True, env={**os.environ, "BEND_NO_TELEMETRY": "1"}).stdout


def reference(work):
    # Ownership depends only on the index and the total width. Shorter launches
    # use a prefix of the same row. No CUDA implementation is copied into Python.
    widths = sorted({blocks * threads for blocks, threads in GRIDS})
    expressions = ", ".join(f"P.owners({LIMIT}n, {w-1}n)" for w in widths)
    shutil.copyfile(RULE / "policy.bend", work / "policy.bend")
    (work / "table.bend").write_text(
        "import Base\nimport ./policy.bend as P\n\n"
        f"def main() -> List<List<Nat>>:\n  [{expressions}]\n")
    raw = run(["bend", "table.bend"], cwd=work)
    rows = json.loads(re.sub(r"(?<=\d)n\b", "", raw))
    if not isinstance(rows, list) or len(rows) != len(widths):
        raise ValueError("Missing Bend ownership rows")
    for width, row in zip(widths, rows):
        if (not isinstance(row, list) or len(row) != LIMIT or
                any(type(x) is not int or not 0 <= x < width for x in row)):
            raise ValueError(f"Invalid Bend ownership row for width {width}")
    return dict(zip(widths, rows))


def build(src, binary):
    compiler = os.environ.get("CUDACXX", "nvcc")
    host = os.environ.get("CUDAHOSTCXX")
    command = [compiler, "-std=c++17", "-lineinfo", "-arch=native"]
    if host:
        command.extend(["-ccbin", host])
    run([*command, "-I", src, src / "histogram.cu", RULE / "observe.cu", "-o", binary])


def find_sanitizer():
    tool = shutil.which("compute-sanitizer")
    if not tool:
        compiler = shutil.which(os.environ.get("CUDACXX", "nvcc"))
        if compiler:
            tool = shutil.which("compute-sanitizer", path=str(Path(compiler).parent))
    if not tool:
        raise FileNotFoundError("Could not find compute-sanitizer on PATH or beside nvcc. "
                                "Set CUDACXX to the full path of your CUDA toolkit's nvcc.")
    return Path(tool).absolute()


class Mismatch(ValueError):
    pass


def compare(output, requests, owners):
    lines = output.splitlines()
    if not requests or len(lines) != len(requests):
        raise ValueError(f"Expected {len(requests)} CUDA results, got {len(lines)}")
    for launch, line in zip(requests, lines):
        blocks, threads, n = launch
        values = list(map(int, line.split()))
        if tuple(values[:3]) != launch or len(values) != 3 + 3 * (n+1):
            raise ValueError(f"Incomplete or misidentified CUDA result for {launch}")
        expected = owners[blocks * threads][:n]
        if len(expected) != n:
            raise ValueError(f"Incomplete Bend result for {launch}")
        folded = [0] * (n+1)
        for i in range(n):
            folded[i % 7] += 1
        offset = 3
        for name, row in (("visits", [1] * n + [0]),
                          ("owner", expected + [UNTOUCHED]),
                          ("shared bin", folded)):
            for i, want in enumerate(row):
                got = values[offset + i]
                if got != want:
                    raise Mismatch(f"blocks={blocks} threads={threads} n={n}: "
                                   f"{name}[{i}] expected {want}, got {got}")
            offset += n+1
    return 2 * len(requests)  # one traced and one ordinary histogram per case


def exercise(src, work, requests, owners, memcheck=False):
    binary = work / "observe"
    build(src, binary)
    data = "".join(f"{b} {t} {n}\n" for b, t, n in requests)
    if memcheck:
        # Keep the sanitizer's own messages out of the numeric observation stream.
        log = work / "memcheck.log"
        try:
            output = run([find_sanitizer(), "--tool", "memcheck", "--error-exitcode",
                          "77", "--log-file", log, binary], data=data)
        finally:
            if log.exists():
                print(log.read_text(), file=sys.stderr)
        if not log.exists() or "ERROR SUMMARY: 0 errors" not in log.read_text():
            raise ValueError("Compute Sanitizer did not confirm a clean run")
    else:
        output = run([binary], data=data)
    return compare(output, requests, owners)


def regression(work, owners):
    # A green proof by itself must never suffice for these implementation bugs.
    verdict = run(["bend", "PROOF.bend", "--verdict"])
    if "ALL PROOFS CHECK" not in verdict:
        raise ValueError("Missing BendTT proof verdict")
    requests = [(2, 32, 65)]
    src = shutil.copytree(SRC, work / "src")
    kernel = src / "histogram.cu"
    original = kernel.read_text()
    for before, after, diagnostic in (
        ("std::size_t(gridDim.x) * blockDim.x", "blockDim.x", "visits[32] expected 1, got 2"),
        ("i < n", "i <= n", "visits[65] expected 0, got 1"),
    ):
        if original.count(before) != 1:
            raise ValueError(f"Update mutation for {before!r}")
        kernel.write_text(original.replace(before, after))
        try:
            exercise(src, work, requests, owners)
        except Mismatch as error:
            if diagnostic not in str(error):
                raise
            print(f"Caught {error}")
        else:
            raise ValueError(f"Missed CUDA regression {after!r}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--regression", action="store_true", help="Reject two faulty CUDA kernels")
    group.add_argument("--memcheck", action="store_true", help="Use NVIDIA Compute Sanitizer")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="cuda-grid-") as tmp:
        work = Path(tmp)
        owners = reference(work)
        if args.regression:
            regression(work, owners)
        else:
            requests = list(cases())
            total = exercise(SRC, work, requests, owners, args.memcheck)
            print(f"Matched {len(requests)} launch configurations across {len(GRIDS)} grids")
            print(f"CONFORMANCE {total}")


if __name__ == "__main__":
    try:
        main()
    except (OSError, subprocess.SubprocessError, ValueError) as error:
        sys.exit(f"CUDA verification failed: {error}")
