"""Compare the executable archive policy with the C++ library."""
from itertools import product
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
SRC = HERE.parents[2] / "src"
STATES = ("Draft", "Public", "Archived")
PAIRS = set(product(STATES, ("Publish", "Archive")))


def table(source, output):
    rows = {}
    for line in output.splitlines():
        before, event, after = line.split()
        pair = before, event
        if pair not in PAIRS or pair in rows or after not in STATES:
            raise ValueError(f"{source}: invalid or duplicate transition {line!r}")
        rows[pair] = after
    if rows.keys() != PAIRS:
        raise ValueError(f"{source}: missing transitions {sorted(PAIRS - rows.keys())}")
    return rows


def check(src):
    expected = table("Bend", subprocess.check_output(
        ["bend", "cases.bend"], cwd=HERE, text=True))
    with tempfile.TemporaryDirectory() as temp:
        binary = Path(temp) / "observe"
        subprocess.run(["c++", "-std=c++17", "-Wall", "-Wextra", "-Werror=switch",
                        "-I", src, src / "catalog.cpp", HERE / "observe.cpp",
                        "-o", binary], check=True)
        actual = table("C++", subprocess.check_output([binary], text=True))
    for pair, result in expected.items():
        if actual[pair] != result:
            raise ValueError(f"catalog::apply{pair}: expected {result}, got {actual[pair]}")
    print(f"CONFORMANCE {len(actual)}")


def regression():
    for partial in ("", "Draft Publish Public"):
        try:
            table("C++", partial)
        except ValueError as error:
            if "missing transitions" not in str(error):
                raise
        else:
            raise AssertionError("Incomplete observations were accepted")

    with tempfile.TemporaryDirectory() as temp:
        src = shutil.copytree(SRC, Path(temp) / "src")
        check(src)
        implementation = src / "catalog.cpp"
        code = implementation.read_text()
        guard = "before == State::Archived || "
        if code.count(guard) != 1:
            raise AssertionError("Update the archive regression for the new implementation")
        implementation.write_text(code.replace(guard, ""))
        # The model is unchanged. Only running the library can detect the bug.
        verdict = subprocess.check_output(["bend", "PROOF.bend", "--verdict"], cwd=HERE, text=True)
        if "ALL PROOFS CHECK" not in verdict:
            raise AssertionError(verdict)
        try:
            check(src)
        except ValueError as error:
            if str(error) != "catalog::apply('Archived', 'Publish'): expected Archived, got Public":
                raise
            print(f"Detected regression in temporary C++ copy: {error}")
        else:
            raise AssertionError("Delayed Publish was allowed to resurrect an archived item")


if __name__ == "__main__":
    try:
        if sys.argv[1:] == ["--regression"]:
            regression()
        elif len(sys.argv) == 1:
            check(SRC)
        else:
            sys.exit("usage: check.py [--regression]")
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        sys.exit(f"Catalog verification failed: {error}")
