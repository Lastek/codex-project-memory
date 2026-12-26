"""Compare current Python and C sources with the proved Bend transition function."""

from itertools import product
import json
from pathlib import Path
import runpy
import subprocess
import tempfile


RULE = Path(__file__).resolve().parent
SRC = RULE.parents[2] / "src"


def run(*args):
    result = subprocess.run(args, cwd=RULE, text=True, stdout=subprocess.PIPE, timeout=60)
    if result.returncode:
        raise SystemExit(f"{args} failed ({result.returncode})\n{result.stdout}")
    return result.stdout.strip()


def transitions(controller):
    # Demand the complete input domain independently of the Bend exporter.
    domain = set(product(controller["SIGNALS"], controller["PHASES"]))
    rows = json.loads(run("bend", "table.bend"))
    if not isinstance(rows, list) or not rows:
        raise SystemExit("Missing Bend transitions")
    expected = {}
    for row in rows:
        signal, phase, target, sends = row.split()
        key = signal, phase
        if key in expected:
            raise SystemExit(f"Duplicate Bend input {key}")
        if target not in controller["PHASES"] or sends not in ("0", "1"):
            raise SystemExit(f"Invalid Bend observation {row!r}")
        expected[key] = target, int(sends)
    if len(domain) != 9 or domain != expected.keys():
        raise SystemExit(f"Expected nine transitions. Python {len(domain)}, Bend {len(expected)}, "
                         f"difference {domain.symmetric_difference(expected)}")
    return expected


def compare(language, key, actual, expected):
    if (type(actual) is not tuple or actual != expected or
            type(actual[0]) is not str or type(actual[1]) is not int):
        raise SystemExit(f"{language} step{key} returned {actual!r}, Bend requires {expected!r}")


def main():
    # Load and compile fresh source. All build products stay outside the checkout.
    controller = runpy.run_path(str(SRC / "controller.py"))
    expected = transitions(controller)
    comparisons = 0
    with tempfile.TemporaryDirectory() as tmp:
        driver = Path(tmp) / "driver"
        run("cc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-I", SRC,
            SRC / "controller.c", "driver.c", "-o", driver)
        for key, reference in expected.items():
            compare("Python", key, controller["step"](*key), reference)
            comparisons += 1
            phase, sends = run(driver, *key).split()
            compare("C", key, (phase, int(sends)), reference)
            comparisons += 1
    print(f"Matched all {len(expected)} Bend transitions in Python and C")
    print(f"CONFORMANCE {comparisons}")


if __name__ == "__main__":
    main()
