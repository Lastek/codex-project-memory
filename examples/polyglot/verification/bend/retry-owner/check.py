"""Compare the real Python and C controllers with Bend steps and complete traces."""

from itertools import product
import json
from pathlib import Path
import runpy
import shutil
import subprocess
import tempfile


RULE = Path(__file__).resolve().parent
SRC = RULE.parents[2] / "src"
TRACES = (
    ("idle", ("worker", "timeout", "worker")),
    ("idle", ("worker", "worker", "timeout")),
    # The second timeout makes a skipped acknowledgement observable.
    ("pending", ("timeout", "worker", "ack", "timeout", "worker")),
    ("settled", ("timeout", "worker")),
    # All sends depend on processing the suffix beyond the short cases.
    ("pending", ("worker",) * 64 + ("timeout", "worker")),
)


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


def trace_counts(folder):
    # Execute the function named in the laws, independently of the proof checker.
    shutil.copyfile(RULE / "policy.bend", folder / "policy.bend")
    expressions = []
    for phase, signals in TRACES:
        events = ", ".join(f"P.{s.title()}{{}}" for s in signals)
        expressions.append(f"Nat.show(P.sends([{events}], P.{phase.title()}{{}}))")
    export = folder / "traces.bend"
    export.write_text("import Base\nimport ./policy.bend as P\n"
                      "def main() -> List<String>:\n  [" + ", ".join(expressions) + "]\n",
                      encoding="utf-8")
    rows = json.loads(run("bend", export))
    if not isinstance(rows, list) or len(rows) != len(TRACES) or not rows:
        raise SystemExit("Incomplete Bend trace results")
    if any(not isinstance(row, str) or not row.isdecimal() for row in rows):
        raise SystemExit("Invalid Bend trace count")
    return [int(row) for row in rows]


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
            signal, initial = key
            phase, sends = run(driver, initial, signal).split()
            compare("C", key, (phase, int(sends)), reference)
            comparisons += 1
        for (phase, signals), target in zip(TRACES, trace_counts(Path(tmp))):
            _, c_count = run(driver, phase, *signals).split()
            for label, actual in (
                ("Python list", controller["sends"](list(signals), phase)),
                ("Python iterator", controller["sends"](iter(signals), phase)),
                ("C", int(c_count)),
            ):
                if type(actual) is not int or actual != target:
                    raise SystemExit(f"{label} sends from {phase} on {signals} returned {actual!r}, "
                                     f"Bend requires {target}")
                comparisons += 1
    print(f"Matched all {len(expected)} Bend transitions in Python and C")
    print(f"Matched {len(TRACES)} Bend traces with Python lists, iterators and chained C calls")
    print(f"CONFORMANCE {comparisons}")


if __name__ == "__main__":
    main()
