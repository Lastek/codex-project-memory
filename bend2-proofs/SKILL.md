---
name: bend2-proofs
description: Write and verify Bend 2 programs, LAWS.bend and PROOF.bend. Use for Bend 2 development, formalizing architectural invariants in Bend, or checking a project memory entry backed by a Bend law.
---

# Bend 2 proofs

Use `bend version` and the installed `bend guide`. This workflow was tested on [2.0.41](https://github.com/bendlang/bend/releases/tag/v2.0.41). Query `bend base Equal` or another specific name for exact types. This is the dependently typed Bend 2 language.

If `bend` is missing from PATH, check the project's documented toolchain first. On Unix, also check `~/.local/bin/bend` and `~/.bend/bin/bend`. Add the matching directory to PATH for the current command and its children only. Let `--verdict` locate BendTT. Avoid system-wide searches or automatic installs. If a tool is missing, report the verification gap.

## From a decision to a law

1. Identify the scope, inputs, exceptions and a concrete violating case. Distinguish a direct edge from reachability, one step from all traces, and an emitted command from its real-world effect.
2. Read the existing law and its observation functions. Treat accepted specifications as fixed unless the requested change revises them. Separate proposed new laws from accepted project policy. Include a positive requirement to catch an implementation that simply refuses every operation.
3. Keep executable behavior in the implementation. In `LAWS.bend`, import it and state claims. In `PROOF.bend`, use `import ./LAWS.bend as Laws` and discharge `law name` with `def Laws.name(...)`. Inspect failing goals with `?goal`. Use case analysis and structural induction on a shrinking first argument. Use `{==}` for definitional equality. Avoid holes, unsafe recursion and foreign assumptions in proofs.
4. Iterate with `bend PROOF.bend --check-only`. Finish with `bend PROOF.bend --verdict` for a second check of the translated terms by BendTT. Require exit 0 and `ALL PROOFS CHECK`. Both modes print this, even when checking an implementation alone with no laws. Verify the intended claims are imported. If the kernel is unavailable, say which check ran. On 2.0.41 an uncached kernel build needs Lean and leanc 4.34.0. A prebuilt kernel can be selected with `BENDTT`.
5. For new invariants, try a type-correct regression in a temporary copy, keeping the law unchanged. Require a failure at the relevant proof. An invalid proof alone does not refute a claim. Show the violating input when possible.

For sequence laws, test the whole replay. A function that ignores every event can preserve terminal states and satisfy upper bounds. Require a useful outcome, and use two orders of the same events when order matters. Export that exact replay function for comparison with real batches. Try breaking replay while leaving single steps intact.

Prefer programmatically generated exhaustive conformance checks wherever practical. For histories, enumerate all short sequences from each starting state through a justified depth. Use reproducible statistical sampling for the much larger remainder, for example by state and length. Record the bound, sampling design, seed, counts and gaps. Check which behaviors the sample actually exercises. If different inputs keep producing the same behavior, refine the sample or add targeted cases for underrepresented boundaries and failure modes.

Preserve existing regression inputs and assertions. For a project memory Bend rule, finish the adapter and negative controls alongside the proof. Feed generated cases to the executable Bend model and the real implementation. Compare each case with the same model result through every equivalent input form the API supports. For example, exercise both a list and a fresh single-pass iterator. Try dropping the first item in just one form and check that the failure identifies it.

When the project uses a memory table, link a short rule to its accepted law and verification command. Keep proofs out of routine prompts. For external implementations, state the missing link and identify the corresponding integration or conformance check. A proof about a model only covers the modeled behavior.

## Examples to consult as needed

- [Closing tickets](references/tickets/LAWS.bend) and [proof](references/tickets/PROOF.bend) pair idempotence with a positive requirement. A no-op would satisfy idempotence alone.
- [Layer imports](references/layers/LAWS.bend) and [proof](references/layers/PROOF.bend) exclude every finite path from Domain to Store while allowing useful imports.
- [Worker retries](references/retry/LAWS.bend) and [proof](references/retry/PROOF.bend) bound dispatches over any finite event list. `retry_sequence` checks two orders with different send counts through [sends](references/retry/policy.bend).
- From this skill directory, `python3 scripts/check_examples.py` checks all examples and their negative controls. It only mutates temporary copies.
