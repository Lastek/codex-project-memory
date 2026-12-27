# Codex Project Memory · developer handoff

**Snapshot of 26 December 2026 in the development workspace, 27 December UTC.** This report describes the kit through commit `b5a638d`. Use the files and Git history in the checkout you are working on to resolve any later changes. This is a maintainer reference. The installer does not copy this report into projects.

## Restart in five minutes

1. Find the **kit**. Its root has [install.py](install.py), [tests](tests/), [examples](examples/) and [verification/memory.py](verification/memory.py). The original workspace also has many trial projects. An installed application has its own registry and memory but generally lacks the installer. Run the first block below in the kit.
2. Compare the local tip with the snapshot and with GitHub. The last commit was local at handoff. A clone of the observed GitHub branch is missing the general coverage guidance. The companion archive includes the exact source and a Git bundle for offline recovery.
3. Read [the README](README.md) for the user experience and [the installed guide](verification/project-memory.md) for the decisions agents should make. Start with [the C++ catalog example](examples/catalog/docs/agent-memory.md) to see the evidence labels together. Read the rest of this report by topic.
4. Run the kit tests below before changing the installer, hooks, proof examples or guidance. A strict check at the kit root can succeed with **zero rules**. Use real installed examples to check integration.
5. The next intended step is everyday use in a real project. Capture the first concrete gap in recall, evidence, cost or conformance. Reproduce that gap before extending the instructions again. The user plans to push their own changes. Leave publishing to them unless requested.

```bash
git rev-parse --show-toplevel
git status --short --branch
git log -7 --oneline --decorate
git remote -v
git ls-remote --symref origin HEAD refs/heads/master
```

The last command needs network access and a remote pointing at GitHub. A local `origin/master` may be stale. Check for local edits before working. A directory unpacked from a source ZIP lacks Git history. Use the bundle or a real clone for continued development.

| Identity | Observed value |
| --- | --- |
| Repository | [Lastek/codex-project-memory](https://github.com/Lastek/codex-project-memory) |
| Local `master` | `b5a638d095a773d784a6deb1f05118ab4a18d66e` |
| Git tree | `8a532aca3aef80266f329564f308ea182ee77f53` |
| GitHub `HEAD` and `refs/heads/master` at inspection | `55dbf8ac7966673be2730f9a687552ab2a84bfc1` |
| Before this report | Clean worktree, one commit ahead, no tags. The last commit changed 10 files, adding 123 lines and removing 32. |
| Distribution at handoff | `codex-project-memory.zip` contained the 81 tracked files, byte-for-byte equal to the local commit. This report was written afterward and is separate from that commit and ZIP. |

**Most consequential caveat.** Tests and real example runs passed on `b5a638d`. The most recent fresh Terra agent worked with an earlier draft. Its missed long-input fault motivated the final wording. There is no fresh-agent observation yet of how that exact committed wording changes behavior.

**Where to find the evidence.** In the original workspace or the private archive, open `../codex-project-memory-handoff/README.md` relative to this file. It indexes the logs, archived experiments, exact trial prompts, comparison with the last tested draft and offline Git recovery instructions. The standalone kit has no dependency on those files.

### Contents

- [Purpose and operating decisions](#purpose-and-operating-decisions)
- [Install and everyday use](#install-and-everyday-use)
- [How a memory earns its label](#how-a-memory-earns-its-label)
- [Runner and hook behavior](#runner-and-hook-behavior)
- [Connecting a proof to production](#connecting-a-proof-to-production)
- [Coverage that survives new projects](#coverage-that-survives-new-projects)
- [Worked examples and validation](#worked-examples-and-validation)
- [What the agent trials taught us](#what-the-agent-trials-taught-us)
- [Maintaining the distribution](#maintaining-the-distribution)
- [Next iteration](#next-iteration)

## Purpose and operating decisions

The user wanted Codex to remember architecture choices and engineering techniques across sessions, including corrections learned while fixing software. They wanted this to happen during normal development without having to say “remember this” or “write a proof” each time. The initial investigation of Autolith and NixOS was deferred. The kit works with ordinary Git projects and the existing Debian WSL workflow.

The durable state lives in project files. A concise lookup table gives a new agent useful vocabulary, scope and exceptions. Linked decisions explain why. Executable checks guard the claims worth enforcing. The model reads and updates this record through ordinary project instructions. There is no model training, memory daemon, hosted database or background indexer.

The shorthand chosen was **short descriptive keys plus plain English**. A key like `archive-final` is easy to search in the table, registry, tests and proof folder. A definition can stand on its own. Use mathematical notation where it makes an invariant precise and put larger derivations behind links. This keeps the shared vocabulary comprehensible to a new agent or human. Aim for roughly 25 table rows or fewer, grouping related entries behind links when needed. This target is editorial, with no mechanical row limit.

The design separates four questions that became easy to confuse during development.

| Question | Source of truth |
| --- | --- |
| What has the project accepted, and why? | User direction, an accepted architecture decision record (ADR) or another authoritative project record |
| What should the next agent recall? | A relevant row in `docs/agent-memory.md` with a stable key, scope, exceptions and links |
| How should violations be detected? | A reasoned rule in `verification/decisions.json` plus the actual code, tests and optional model |
| What can we honestly claim today? | The evidence label, supporting artifacts, observed result and recorded limits |

A user-approved constraint can still be unproven. A successful experiment can be useful without establishing project policy. A proposal remains a proposal. Entries never grant permissions. Keep secrets, personal data, routine history and speculative guesses out of shared memory.

## Install and everyday use

Run from the consuming project's Git root with Git and Python 3.9 or later. Project hooks also use a POSIX shell. Use a reviewed checkout of the desired kit revision.

```bash
kit=/path/to/codex-project-memory
python3 -I "$kit/install.py" .
git status --short
git diff
```

Review newly created files too. Plain `git diff` omits untracked files. Include shared project guidance, records, checks and the project skill in normal version control as appropriate. Inspect any private override before staging it. Start a fresh Codex session to load project instructions and skills. In a trusted project, inspect the runner and the three merged commands, then review them through `/hooks` in the Codex CLI. Revisit trust when a command changes. The installer grants no trust and changes no global settings.

| Mode | Result in an empty Git repository during this handoff |
| --- | --- |
| Default | 22 files. The active root instructions, memory table, four verification files, 15 files under `.agents/skills/bend2-proofs/` and `.codex/hooks.json`. |
| `--no-hooks` | 21 files. Same guidance, runner and project skill. Existing hooks are left untouched. |
| `--memory-only` | Two Markdown files. The root guidance and table include the evidence conventions. |

The two reduced modes are additive. Rerunning either on a full install will leave previously installed components in place. The installer appends to a nonempty active root `AGENTS.override.md` when present, otherwise `AGENTS.md`. An empty override causes the installer to stop for review. It preserves unrelated instructions, existing memory rows and existing rules. It does not copy the four applications in `examples/`, install a compiler, run project tests, create CI or activate a CUDA environment.

**Bend availability was a deliberate choice.** Default and hook-free installations always include [bend2-proofs](bend2-proofs/SKILL.md) and its examples. The agent can read `.agents/skills/bend2-proofs/SKILL.md` directly even if discovery is unavailable or a personal copy also appears. The project version is the reference for that checkout. The earlier idea of choosing a personal skill first and installing a fallback was withdrawn. Never silently refresh a user's personal skills as part of a project update.

**CUDA has a different installation shape.** The active project guide points to `verification/cuda.md`, derived from the body of [cuda-sanitizer/SKILL.md](cuda-sanitizer/SKILL.md). A personal CUDA skill is optional. Compute Sanitizer is an available tool when changing kernels. The hook never starts GPU jobs. Use the project's build commands and configured environment, check tool visibility directly, and record unavailable hardware or blocked access. Avoid broad searches for guessed toolkit paths.

### The intended loop

1. At the start of a design or implementation task, read the table, select entries by area and task, and open the relevant evidence. Check it against the current code and user direction. Run `python3 -I verification/memory.py plan` in a full installation.
2. Identify any accepted, durable constraint exposed by a change, correction or incident. Describe the scope, exceptions and one counterexample. If existing policy is unclear, preserve that uncertainty. Leave unrelated backlog for a separate review.
3. Reproduce the problem. Preserve existing tests, fix the implementation, add the least expensive adequate check, and run the relevant project tests. A lesson should tell the next agent what to do differently and under which conditions.
4. Link or create a short decision recording alternatives, trade-offs and when to revisit. Update the rule, review its decision text and run the appropriate checks. Update or retire the memory row in the same diff. Links in the table are relative to `docs/agent-memory.md`.
5. Report material changes, evidence and limits. Leave read-only tasks read-only. Skip routine edits with no durable lesson. On handoff, mention the key, its meaning and any critical exceptions. A future agent should be able to recover the intent without this chat.

## How a memory earns its label

[The evidence instructions](evidence-instructions.md) apply to **architecture decisions and engineering lessons**. Definitions need no label. Pick the label for the specific claim in the row.

| Label | Minimum support | Example |
| --- | --- | --- |
| `Unproven` | Start here. Link the rationale, uncertainty or gap. | A desktop client motivates keeping the catalog as a library. |
| `Empirically verified` | Link the exact test, benchmark or observation. Record how to rerun it, inputs, scope, observed result and limitations. Include environment and baseline for timing claims. | Six C++ transitions matched, then a removed guard allowed a delayed publish and the comparison caught it. |
| `Model proven` | Name the law covering the claim, link the proof and implementation comparison, and obtain a fresh `PASS KEY (bend)`. State model assumptions and observed production coverage separately. | `archive_final` holds in the model over arbitrary finite traces under the stated assumptions. The adapter checked six real C++ transitions. |

Review labels when the decision, implementation, workload, environment, test or proof changes. If support goes stale, restore `Unproven`, explain the gap, retain any required checks and report the failure. A narrower empirical claim needs independent current evidence. The runner leaves the Markdown and the judgment about what each law means to the agent.

A **Hypothetical Proof** is an optional linked design sketch. Give the proposed law, assumptions, strategy, comparison with production and the circumstances that would make the work worthwhile. It contributes no evidence and creates no obligation. See [the catalog proposal](examples/catalog/docs/architecture/001-archive.md#hypothetical-proof). A measured throughput claim for specific hardware often has little to gain from formalization.

### Choosing how to enforce a decision

| Mode | Use when | Required response |
| --- | --- | --- |
| `native` | A compiler, linter, focused test, schema check or benchmark can check the contract adequately. | Register the project's own executable check. Make missing tests and failed observations fail the command. |
| `bend` | The property is precise and consequential or recurring. A tractable model adds value over many cases and real implementations are observable. | Supply the policy, named laws, proofs, comparison and negative regressions. |
| `note` | The record captures rationale, a preference, an explicitly marked proposal or a superseded decision. | State why checking adds little. Keep proposals out of accepted policy. |
| `deferred` | A **required** check has a real blocker. | Record what was attempted, why it is blocked and the condition for resuming. Add useful native coverage separately. |

Bend is optional. A missing compiler alone creates no requirement to prove a new memory. If an accepted rule already depends on Bend, preserve that obligation and disclose any inability to run it. Split mixed claims under separate keys where they warrant different treatment. A lesson in the table can cite an existing regression directly. Avoid inventing architectural rules for every row.

## Runner and hook behavior

[The version 1 registry](verification/decisions.json) starts empty. [The catalog registry](examples/catalog/verification/decisions.json) is a working template. [The Python runner](verification/memory.py) uses the standard library, Git and the commands selected for the applicable rules. Read `load`, `fingerprint`, `prove`, `verify`, `check` and `hook` before changing their contracts.

### Commands and exit status

Run these in the **installed project's Git root**. Replace `archive-final` with the relevant key. Only run `review` after actually reading the decision.

```bash
python3 -I verification/memory.py plan
python3 -I verification/memory.py plan --all
python3 -I verification/memory.py review archive-final
python3 -I verification/memory.py check archive-final
python3 -I verification/memory.py check
python3 -I verification/memory.py check --strict
```

| Command | Meaning and important limits |
| --- | --- |
| `plan` | Advisory language and build hints, registered rules and uncovered records. Lists up to 20 per group by default. `--all` expands the decision lists. Hints exclude `verification/`, `.codex/`, `.agents/skills/` and `docs/`. Verify the shipped code yourself. |
| `review KEY …` | Writes `reviewed` for the current decision text in the registry. Every mode needs this. A changed decision requires a fresh review. The hash records the revision read and grants no approval. |
| `check KEY …` | Runs selected rules fresh. Skips the global inventory of unclassified decisions and unregistered Bend directories. |
| `check` | Runs every registered rule fresh. An orphaned Bend folder fails. Unclassified decisions and reviewed deferrals can appear in a successful run. Read the output. |
| `check --strict` | Checks the full project and also fails on deferrals and unclassified records. Cannot be combined with keys. Reviewed notes are allowed. A completely empty project can still exit zero. |

Default decision folders are `docs/architecture`, `docs/adr` and `adr`. The scan recognizes `.md`, `.mdx`, `.adoc` and `.rst` and skips stems `README`, `index` and `template` case-insensitively. Configure `decision_dirs` for other conventions or link decisions explicitly. The inventory cannot infer every implicit decision in source code.

### Registration and freshness

- Keys match `[a-z][a-z0-9-]{0,63}`. Every rule needs `mode`, a repository-relative `decision` file and a nonempty `reason`. Use the matching key in memory. Path checks reject traversal and symlink indirection.
- Executable rules need nonempty `inputs` and `check` lists. Bend rules add `laws`, a nonempty `coverage` description and a `regression` command. Commands are argument arrays, launched from the project root, with a 300-second timeout per external command. Review them as executable repository code. Python isolated mode does not sandbox a child process.
- Include literal paths for application code, tests, adapters, build steps, shared dependencies, manifests and relevant configuration. A directory selects Git-listed tracked files and nonignored new files recursively, excluding deleted files. Missing, empty or ignored inputs can fail verification. Rebuild ignored outputs from declared inputs.
- An executable verification clears its old pass marker. The fingerprint covers the rule, decision, runner, selected files and the Bend folder for Bend rules. After success the runner reloads the rule and compares inputs again. A changed fingerprint requires a rerun. Keep build output outside the selected tree.
- `.project-memory-cache/` is local hook state. Explicit checks run again regardless of markers. Toolchain versions, external services, omitted inputs and undeclared environment changes can escape the fingerprint. Recheck when those change. Native verification relies on the command's exit status. A weak or empty test command can give misleading success.

### What becomes automatic

| Event | Behavior |
| --- | --- |
| `UserPromptSubmit` | Saves a per-session baseline of pending decisions, rule state and worktree metadata. |
| `PostToolUse` | The matcher selects `apply_patch` and `Bash`. After a detected edit, a metadata comparison can trigger one reminder per turn. |
| `Stop` | Compares with the baseline. Changed gaps, new or edited unclassified decisions, removed rules and moves from executable modes to note or deferred can request a corrective pass. When `stop_hook_active` is set, a further failure yields a warning. |

The reminder looks at file names, modification times and sizes. Stop uses content-based checks for registered inputs. Existing unchanged gaps can survive. A missing baseline gives a warning. Hook commands check the runner digest and inspect state. They never launch arbitrary registry commands automatically. Codex still has to follow instructions, write meaningful checks, run them and deal with the result.

The handoff tests exercised hook logic and CLI discovery of **untrusted** commands. A full interactive session with newly trusted commands on every client was outside that test. If reminders appear absent, inspect the active root instructions, loaded hooks, command trust, matcher, runner digest and session baseline. Run checks explicitly while diagnosing. For merge enforcement, review the commands and add the full strict check to the consuming project's CI when its backlog and toolchains are ready. The kit ships no CI deployment.

## Connecting a proof to production

The central design choice was to separate a mathematical claim about a model from observations about shipped code. This makes the approach useful in a Python, C++, C, CUDA or mixed project. Each integration still needs a faithful observation of the relevant implementation. The agent must write or select that integration for the project's actual toolchain.

1. **State the invariant and its limits.** Specify what is allowed as well as what is forbidden. A system that rejects every action can satisfy a safety-only statement. Document assumptions such as serial execution, valid input domains and excluded external effects.
2. **Model one decision.** Work under `verification/bend/KEY/`. Put an executable policy in `policy.bend` and named, top-level `law name:` declarations in `LAWS.bend` using that policy. In `PROOF.bend` use `import ./LAWS.bend as Laws` and `def Laws.name(...)` for each law. The runner compares the three name lists using line-oriented patterns. Keep the expected layout.
3. **Check the intended theorem.** Use `bend PROOF.bend --check-only` while iterating. Completion needs `bend PROOF.bend --verdict` with BendTT and `ALL PROOFS CHECK`. Try a type-correct broken policy in a temporary copy and confirm the intended theorem fails. The model's assumptions and the translation to the proof kernel remain trust boundaries.
4. **Execute the same model on the adapter's inputs.** Call production functions, a freshly built binary, a compiler-resolved graph or another reliable observation. Compare outputs, errors and relevant effects. Cover each affected language. A second hand-coded rule or an old expected-output file can drift from the proved policy.
5. **Check that the comparison can fail for the right reason.** Temporarily break only production code in a disposable copy. Keep the build and model green. Require a mismatch at the intended input. Repeat per implementation. Also test missing data, unknown constructs and incomplete extraction. Confirm that the proposed mutation actually applied.
6. **Register and rerun.** A successful Bend adapter ends its standard output with exactly `CONFORMANCE N` for a positive integer N. The runner then runs the regression command and checks freshness. Require `PASS KEY (bend)` before upgrading the label. A reported count alone cannot show which cases ran or whether two programs are equivalent.

When the contract requires using a shared function, behavioral equality may miss copied logic. A spy returning distinctive values can check the actual call order, arguments and consumption of results. Use that technique only for a real delegation requirement. Avoid imposing identical internals on implementations whose contract concerns only observable behavior.

## Coverage that survives new projects

The last iteration addressed a general failure mode. A large number of distinct inputs can still exercise the same behavior. The adopted instruction in [the guide](verification/project-memory.md#preserve-coverage-when-extending-tests) is to choose coverage measures that fit the decision and its risks, see what behavior the cases actually reach, and refine the sample or add cases for missed boundaries and failures.

**There is no universal state-transition requirement, fixed depth, seed, sample size or comparison quota.** State machines made the risk easy to demonstrate. Other domains need different observations.

| Contract | Useful evidence of breadth | Example of a revealing challenge |
| --- | --- | --- |
| Serial replay | Starting states, order-sensitive paths, meaningful changes late in the input and each promised input form | Drop an early item, truncate a suffix, ignore replay or duplicate the required shared operation |
| Dependency boundary | Resolved in-scope modules and edges, indirect paths, aliases, unmapped nodes | Insert a prohibited second hop or remove a module from extraction |
| Serialization | Value classes, escaping, empty values, invalid inputs, supported encoders and decoders | Corrupt a delimiter or mishandle a boundary value in just one format |
| CUDA indexing | Actual inputs around stride boundaries, varied launch geometries, counts and guard regions | Use a block-local stride or allow one extra index |
| Performance threshold | Workload mix, machine and toolchain, variation, baseline and measured statistic | Rerun under representative load and test whether the method distinguishes a known slowdown |

### Practical selection procedure

1. **Preserve the old cases.** Retain the existing regression in its original form. If replacing or consolidating a test, show the new test detects the same failure. Cover equivalent input forms with the same relevant cases and fresh inputs. Preserve intentional differences in their contracts.
2. **Generate exhaustively where practical.** Derive legal combinations from the contract. Establish a bound using cost, domain size or a pilot run. Batch expensive calls. For S starting states and E always-valid events, lengths zero through d contain `S × (1 + E + … + E^d)` histories. Count only legal paths when validity depends on the prefix. Independently check set membership, cardinality and uniqueness.
3. **Sample large domains deliberately.** Specify population, selection method, seed, sample sizes, exclusions and replay information. Stratify by relevant factors when useful. For a real failure-rate estimate, choose a representative design and account for how samples were drawn. For finding defects, oversampling rare conditions may be appropriate. A risk-biased sample alone cannot establish an operational failure rate.
4. **Add specific regressions.** Keep known failures, adversarial cases and boundaries alongside generated cases. Confirm that the tests expose the intended defect. If every long history reaches a terminal state early, add histories with a decisive late event. For another domain, find the equivalent blind spot.
5. **Measure the right thing.** Report distinct inputs, depth or domain, samples, targeted cases, overlaps, input representations and actual comparisons separately. Explain reductions. For Bend, generate the cases inside the conformance adapter and execute both sides on those inputs. A large unit suite can coexist with an adapter that checks almost nothing.

## Worked examples and validation

These results were rerun for this handoff. Historical agent trials are in the next section. Check machine prerequisites before interpreting failures. The development host used Debian 12 under WSL2, Python 3.11.2, Git 2.39.5, GCC/G++ 12.2, Codex CLI 0.180.0 and Bend 2.0.41 with a working BendTT kernel. These are observed versions. The README describes the prerequisites for other environments. Native Windows and a clean compiler bootstrap were outside this validation.

| Run | Observed result |
| --- | --- |
| Kit unit and integration discovery | 30 discovered, 29 passed, one opt-in GPU test skipped. The Codex discovery test ran. |
| Separate GPU integration | The skipped test passed separately against an NVIDIA GeForce RTX 5070 Ti. |
| Compute Sanitizer `memcheck` | Bend verdict passed. 50 launch configurations across six grids, 100 comparisons and zero reported errors on this run. |
| Bundled Bend skill examples | Tickets, retry and layers passed their verdicts and demos. Seven deliberately broken, type-correct variants were rejected at the intended laws. |
| Fresh installs and upgrades | All three modes produced identical file bytes on a second install. Full and hook-free instructions were 2,981 bytes, Markdown-only instructions 2,065 bytes in fresh targets. A test upgrade from `55dbf8a` preserved a local memory edit and updated only the guide and project skill instructions. |
| Installed CPU example projects | All three passed full strict checks. The polyglot regression suite also passed all 16 tests on its own. |

### Reproduce from the kit root

```bash
python3 -I -B -m unittest discover -s tests -v
python3 -I -B bend2-proofs/scripts/check_examples.py
(cd examples/polyglot && python3 -I -B tests/test_conformance.py -v)
```

This creates separate temporary Git roots for the three CPU examples. Start from an install, then overlay the application. Inspect the reported scope and count for each.

```bash
(
  set -eu
  for example in imports catalog polyglot
  do
    demo=$(mktemp -d)
    printf '%s  %s\n' "$example" "$demo"
    git init -q "$demo"
    python3 -I -B install.py "$demo" --no-hooks
    cp -R "examples/$example/." "$demo/"
    (cd "$demo" && python3 -I -B verification/memory.py check --strict)
  done
)
```

Run these optional commands from the kit root in a configured CUDA environment. The GPU test needs access to the device. The sanitizer also needs debugger support. Compiler selection and the model-only target are documented in [the CUDA README](examples/cuda/README.md).

```bash
RUN_CUDA_TESTS=1 python3 -I -B tests/test_cuda.py HistogramTest.test_installed_gpu_comparison_and_regressions -v
make -C examples/cuda memcheck
```

### What to inspect in each application

- **[Python imports](examples/imports/verification/bend/domain-isolation/)** · `domain-isolation` proved three laws and checked four resolved cross-layer edges. The graph property concerns every allowed finite path from Domain. Extraction uses Python syntax trees, layer mapping and package-resolution assumptions. Dynamic loading and external packages are out of scope.
- **[C++ catalog](examples/catalog/verification/bend/archive-final/)** · `archive-final` proved three laws and observed all six combinations of three states and two events. A removed archive guard allows a delayed publish. The related library-packaging choice is a reviewed note. This is the clearest small example for explaining why evidence labels and rule modes differ.
- **[Python and C retries](examples/polyglot/docs/architecture/retry-owner.md)** · `retry-owner` proved eight laws and reported 3,843 comparisons. Study [the adapter](examples/polyglot/verification/bend/retry-owner/check.py) and [regressions](examples/polyglot/tests/test_conformance.py) for order, positive behavior, delegation, truncation and equivalent inputs. It covers serial dispatch requests for one invoice. Concurrency and real transport effects remain outside the claim.
- **[CUDA histogram](examples/cuda/)** · `grid-stride` has four laws about work assignment. The real kernel comparison samples launch and input combinations. Negative controls change the stride to count index 32 twice and allow a vote in guard bin 65. Sanitizer diagnostics and numerical correctness complement one another. The observed zero errors are specific to the measured workload and tool.

**Accounting for 3,843.** Three starting phases and three signals through length five produce 1,092 histories. One draw per phase and length from 6 through 66 gives 183 more, using `Random(1729).choices` with equal signal weights. Four of the five original regressions overlap the short set. The fifth begins pending, waits through 64 worker ticks, then times out and sends on the final tick. That leaves 1,276 distinct histories. Both Python lists and single-pass iterators run every history. C exposes a step function, so the driver chains calls for the 1,273 nonempty histories. Add nine individual pairs per language. The total is `18 + 2 × 1,276 + 1,273 = 3,843`. Above length five the coverage is partial. The longest tested input has length 66.

## What the agent trials taught us

The companion workspace contains separate trial directories with their own READMEs, fixtures, reports and logs. The names below identify those records. Treat them as historical observations. Several snapshots deliberately contain a faulty program, superseded instructions or a failing check. Never install a trial's old guide into a new project by accident.

### Preliminary trials

- `ticket-memory-trial` used isolated CLI sessions at `eb30f77` without personal skills. Agents installed the kit, modeled a ticket policy with six laws and checked nine one-step combinations. An independent holdout ran 3,276 checks. A broken implementation left the proof green while the adapter failed. This version contained a Bend skill in the kit source, but full installs did not yet place it in consuming projects.
- `memory-evidence-trial` separates the early two-label experiments from the later empirical label. The updated CSV exercise recorded 81 ordered field pairs. A Python-only build-status exercise checked nine pairs, 27 triples and 363 combinations of starting state and batch. It used a native rule and linked a Hypothetical Proof. These are concrete examples of useful memories without a required Bend check.
- `cuda-row-sums` tested whether an agent would choose Compute Sanitizer on its own using a personal skill. The trials also exposed unnecessary probing of guessed tool locations. This informed the preference for short, environment-aware directions. These runs do not isolate the effect of the kit's installed CUDA reminder.

### Parcel replay experiments

The common bug was a dashboard and importer reopening parcels after shipment or cancellation. The task asked for shared transition logic, the public API, two accepted decisions, verification and a reusable lesson. The agents received no list of the hidden fault probes. Fresh sessions separately tested recall. GPT-6.2 Sol and GPT-6.1 Terra ran at low reasoning effort in the paired trials. These were small experiments with different runs and instructions. They offer examples of agent behavior and failure modes, with insufficient evidence to rank models.

The deterministic external check exercised 12 state/event pairs plus four initial states, every sequence of three event types through length eight and two input forms. That gives `12 + 2 × 4 × (1 + 3 + … + 3^8) = 78,740` comparisons. The faulty application passed all three starter tests but failed 50,459 independent comparisons. The completed fixes passed the finite holdout. **Whether an agent fixed this bug and whether its tests would catch a future bug are separate results.**

| Evidence folder | Guidance and session | What mattered |
| --- | --- | --- |
| `sol-terra-memory-trial` | `e0f3e32`, isolated CLI | Sol reported 8,756 comparisons and Terra 980. Only Terra's adapter exposed the deliberately ignored model replay. CLI sessions have a separate history from native subagents. |
| `native-sol-terra-trial` | `e0f3e32`, native sessions | Sol reported 4,380 comparisons and Terra 980. Sol's adapter and Terra's proof caught the model fault at different layers. Both suites allowed a copy of the shared transition logic. |
| `native-sol-terra-0cfedb8` | `0cfedb8`, native sessions | Sol reported 348 and Terra 173. Both detected model drift, copied logic and truncation at 64. Terra replaced the original nonempty list regression with an iterator case. Skipping the first item only on lists then passed its own checks and failed 4,961 independent comparisons. |
| `native-terra-input-forms` | `55dbf8a`, Terra | Preserved the three starter tests and exercised 20 distinct histories in both forms, plus 12 steps, giving 52 comparisons. This was 141 fewer distinct histories than the previous 161 iterator histories. A later probe showed an untested lone cancellation in the list API. |
| `native-terra-conformance/initial` | First local draft after `55dbf8a` | Thorough native tests through length five and a working standalone proof. Production conformance was deferred and strict mode failed. This showed why the generator belongs in the adapter. |
| `native-terra-conformance/continued` | Same agent after a follow-up | Completed 1,456 exhaustive histories, 64 samples and four targeted histories per form, or 3,060 comparisons with steps. This required prompting. |
| `native-terra-conformance/terra` | Fresh Terra on revised draft | Used all three strategies unprompted. 484 exhaustive histories through length four, 160 seeded samples and four targeted histories gave 648 per form and 1,308 comparisons including steps. The lone cancellation was caught. Truncation at 64 survived. |

The 161-to-20 reduction reflected the cases that agent chose to implement across two forms. The earlier instructions did not prescribe an exhaustive generator or a numeric target. The records cannot establish the agent's private motivation. These counts describe finite production comparisons. The universal statement, where present, belongs to the model proof.

### Why the final wording changed

The last agent drew ten histories per starting state at lengths 5, 10, 30 and 100 with seed 13579. All 40 histories longer than 64 were already in a terminal state by event 64. Truncating the input there preserved every observed result. A separate diagnostic added 98 early ship events from draft followed by pack and ship. The intact application passed and the truncated version failed. The extra history in both forms belongs to the diagnostic, outside the recorded 1,308.

The response was a **general instruction to measure the behaviors reached**. The advice appears in the installed guide and the bundled Bend skill. The historical trial README calls the tested draft “final” relative to that experiment. The later committed guidance at `b5a638d` goes one step further. The companion diff shows the exact difference. The trial supplies evidence for the motivation and leaves the effectiveness of that last edit open.

## Maintaining the distribution

### Source map

| Edit here in the kit | Effect in a consuming project |
| --- | --- |
| [instructions.md](instructions.md), [evidence-instructions.md](evidence-instructions.md), [proof-instructions.md](proof-instructions.md) and the CUDA hint in [install.py](install.py) | Blocks in the active root instructions. Keep the always-loaded material short. |
| [table.md](table.md) | Seeds `docs/agent-memory.md`. Project authors own existing rows. |
| [verification/project-memory.md](verification/project-memory.md) | Detailed classification, evidence, coverage and registration guidance loaded on demand. |
| [verification/memory.py](verification/memory.py) and [verification/decisions.json](verification/decisions.json) | Executable runner and initial registry. Existing project registries are preserved. |
| [bend2-proofs](bend2-proofs/) | The explicit file list in the installer becomes `.agents/skills/bend2-proofs/`, including example proofs, metadata and checker. |
| [cuda-sanitizer/SKILL.md](cuda-sanitizer/SKILL.md) | The body after the metadata delimiter becomes `verification/cuda.md`. |
| [tests/test_install.py](tests/test_install.py), [tests/test_memory.py](tests/test_memory.py), [tests/test_cuda.py](tests/test_cuda.py) | Maintainer tests for migrations, discovery, runner, examples, mutations and CUDA integration. Stay in the kit. |

The kit itself ships an empty registry template. It has no root project memory installation. Editing a template does not update any already-installed project. Run the installer from the intended revision against each project that should receive an update. Do this separately from project-specific edits when it helps review.

### Upgrade checklist

1. **Start with the old distributed bytes.** The installer recognizes previous versions of managed files using `PREVIOUS_FILES` keyed by the **installed path**, with SHA-256 after normalizing CRLF to LF. Add the previous released digest when changing those files. Keep older supported digests. For the CUDA guide, hash the extracted body after the metadata delimiter and leading whitespace removal. Skill keys use the `.agents/skills/` prefix.
2. **Check instruction migration separately.** Recognition of the base block depends on the exact normalized text of `instructions.md`. Other blocks use text matching and specific legacy migrations. Plan recognition of the old text before changing the base, proof instructions, evidence text or CUDA hint. A digest entry alone cannot upgrade these blocks.
3. **Check hook upgrades when changing the runner.** Installed commands pin the runner hash. Inspect `PREVIOUS_RUNNER`, `hook_command` and `merge_hooks`. The current code has an exact legacy command match per event. Test the revision you intend to support. Upgrading with `--no-hooks` and an existing hooks file keeps a recognized earlier runner so existing commands stay aligned. Review any changed commands before trusting them.
4. **Keep bundled resources complete.** Add new skill resources to `BEND_SKILL_FILES` and the installation tests. Keep `policy.bend`, `LAWS.bend` and `PROOF.bend` under the skill's retry reference synchronized with the polyglot retry example. A test compares the two sets. Changes to an example can also require updating its coverage, reviewed decision revision, memory references and expected counts.
5. **Exercise both a clean install and a real upgrade.** Use disposable Git roots. Install the old revision, add a local memory entry and project rule, upgrade, check the exact diff, then reinstall and compare bytes. Exercise CRLF, conflicting local changes, symlinks, custom instructions, custom hooks, disabled hooks and overrides. Run the suite and examples above.
6. **Keep changes reviewable.** Check `git status --short`, `git diff --check` and the actual file list. Confirm new assets belong in the kit. When a distribution ZIP is requested, build it from the desired committed revision, compare its contents to the Git tree and keep private trials separate. Commit and publish only as requested.

To get the previous digest for a directly copied file when `HEAD` is still the released version, run the following from the kit root. Adjust the source path and old revision as needed.

```bash
python3 - <<'PY'
import hashlib
import subprocess
data = subprocess.check_output(["git", "show", "HEAD:verification/project-memory.md"])
print(hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest())
PY
```

**Conflict handling.** A pre-existing empty `AGENTS.override.md` requires attention. The installer checks conflicting content, symlinks and the 32,768-byte budget for changed root instructions before sequential writes. Existing registries get basic shape checks at installation. Use the runner for rule validation. Handle custom text or differing managed files by reviewing and merging the local changes. The preflight is useful but offers no rollback after a write failure. There is no automatic uninstaller. To retire the kit, review the installed blocks, each merged hook, the project skill and dependencies of any surviving tests. Preserve valuable decisions and project records.

### Commit map

| Commit | Why it matters |
| --- | --- |
| `2084600` | Initial installable kit, runner, architecture checks, skills and examples. |
| `eb30f77` | Portable CUDA guidance and CRLF handling. The proposed generic setup Makefile was dropped. The example-specific CUDA Makefile remains. |
| `69414d3` | Evidence labels and optional Hypothetical Proof for decisions and engineering lessons. |
| `e0f3e32` | Full installations began supplying the repository-scoped Bend skill. |
| `0cfedb8` | Stronger replay proofs and real batch comparisons, including order, useful work, truncation and required delegation. |
| `55dbf8a` | Preserve original regressions across supported input forms. Last GitHub tip observed at handoff. |
| `b5a638d` | Programmatic enumeration, reproducible sampling, retained targeted cases and behavior-based coverage. Revised polyglot example, tests and upgrade recognition. |

## Next iteration

**Resume with a real project when one is available.** No target application was designated at handoff. The user intends to refine the kit through actual use. There is no pending implementation request or requirement to run another parcel trial first.

A useful first observation is a normal correction in a project with an existing architecture decision. Before editing the kit, record the installed revision, discovered instructions, hook trust state, task wording, relevant memory and failing behavior. Observe the classification, time spent on tests, actual proof or native evidence and final diff. Then have a fresh session evaluate a plausible conflicting change using only the project. Check whether it can recover the decision, its rationale, the exceptions, the applicable test and the limits of the evidence.

| If you see this | Investigate first |
| --- | --- |
| An agent misses an existing decision | Active instructions and overrides, root selection, table key and scope, relative links, ADR scan paths and whether the project was upgraded. |
| A regression escapes a green run | Which code and input forms ran, whether the adapter used the proved function, behavior reached, missing dependencies, and a minimal revealing mutation. |
| A proof seems expensive or artificial | What additional general claim it establishes, whether a native checker suffices and whether the real boundary is observable. Preserve accepted obligations. |
| A hook gives no reminder | Client and project trust, active command, runner hash, baseline, matched tool and unchanged pre-existing gaps. |
| Guidance keeps growing | Move specialized detail into the relevant skill, guide, example or regression. Keep the root instructions and table small. |
| Published code behaves differently | Compare the installed files, actual GitHub tip, local revision and source ZIP before diagnosing model behavior. |

If a fresh-agent experiment becomes useful, use a clean install of the exact revision under test. Separate installation, implementation and read-only recall into independent sessions with no parent conversation. The user prefers native subagents so the history is visible. They share the host and can see personal skills. A request to use only the project copy is a weaker control than an isolated home. Record that distinction, model, reasoning effort, tool availability, exact prompts, revision and whether follow-up prompting was needed. Preserve the first answer before intervening. Challenge the tests independently and distinguish a broken fixture from a genuine caught defect.

The most valuable next evidence would be a real-project correction that the following session can independently explain and guard against. Keep any new general rule proportional to that evidence. A project-specific exception usually belongs in that project's own memory or tests.
