"""Check the reference proofs and reject intentionally broken, well-typed policies."""

import argparse
import os
from pathlib import Path
import shutil
import subprocess
import tempfile


EXAMPLES = Path(__file__).resolve().parents[1] / "references"


def bend(directory, *args, failure=None):
    result = subprocess.run(
        ["bend", *args], cwd=directory, text=True, timeout=180,
        env={**os.environ, "BEND_NO_TELEMETRY": "1"},
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
    )
    output = result.stdout.strip()
    if failure is None:
        valid = result.returncode == 0
    else:
        valid = (result.returncode != 0 and "SOME PROOFS FAIL" in output
                 and f"Location: Laws.{failure}" in output)
    if not valid:
        raise SystemExit(f"Unexpected result in {directory.name} for {args}\n{output}")
    return output


def check_example(name, expected, flag):
    directory = EXAMPLES / name
    output = bend(directory, "PROOF.bend", flag)
    if "ALL PROOFS CHECK" not in output:
        raise SystemExit(output)
    demo = bend(directory, "demo.bend")
    if demo != expected:
        raise SystemExit(f"{name} expected {expected}, received {demo}")
    print(f"PASS  {name} {flag}  {demo}")


def reject(name, original, replacement, law, flag):
    with tempfile.TemporaryDirectory(prefix="bend-regression-") as tmp:
        dest = Path(tmp) / name
        shutil.copytree(EXAMPLES / name, dest)
        policy = dest / "policy.bend"
        source = policy.read_text(encoding="utf-8")
        if source.count(original) != 1:
            raise SystemExit(f"Update mutation fixture for {law}")
        policy.write_text(source.replace(original, replacement), encoding="utf-8")
        bend(dest, "policy.bend", "--check-only")
        bend(dest, "PROOF.bend", flag, failure=law)
        print(f"PASS  {name} rejected a type-correct regression at {law}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quick", action="store_true", help="Skip the BendTT kernel")
    flag = "--check-only" if parser.parse_args().quick else "--verdict"
    if not shutil.which("bend"):
        parser.error("Bend 2 is required on PATH.")
    print(bend(EXAMPLES, "version"))
    check_example("tickets", "(policy.Closed{7n}, policy.Closed{7n})", flag)
    check_example("retry", "(2n, 4n)", flag)
    check_example("layers", "(False{}, False{})", flag)
    reject("tickets", "case Open{id}:\n      Closed{id}",
           "case Open{id}:\n      Open{id}", "closes_open", flag)
    reject("tickets", "case Closed{id}:\n      Closed{id}",
           "case Closed{id}:\n      Open{id}", "close_idempotent", flag)
    reject("retry", "case Timeout{} Pending{}:\n      Hold{Idle{}}",
           "case Timeout{} Pending{}:\n      Send{}", "timeout_rearms", flag)
    reject("retry", "case Worker{} Settled{}:\n      Hold{Settled{}}",
           "case Worker{} Settled{}:\n      Send{}", "settled_is_quiet", flag)
    reject("retry", "case Worker{} Idle{}:\n      Send{}",
           "case Worker{} Idle{}:\n      Hold{Idle{}}", "dispatch", flag)
    reject("retry", "case Con{e, tail}:\n      +a = step(e, s)\n      count(a, sends(tail, next(a)))",
           "case Con{_, tail}:\n      sends(tail, s)", "retry_sequence", flag)
    reject("layers", "case Domain{} Core{}:",
           "case Domain{} Service{}:\n      True{}\n    case Domain{} Core{}:",
           "domain_cannot_reach_storage", flag)


if __name__ == "__main__":
    main()
