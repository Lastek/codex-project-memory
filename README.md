# Project memory for Codex

This kit lets Codex keep a short project dictionary, choose how to enforce each durable decision and write the checks in the same change. A repository can use several languages. Each decision records why a particular check is worth maintaining and which real code it covers.

## Install once per repository

Installation requires Git and Python 3.9+. The optional hooks also require a POSIX shell. Run the following command from the target repository, replacing `/path/to/codex-project-memory` with the path to your copy of the kit.

```bash
python3 -I "/path/to/codex-project-memory/install.py" .
```

1. Review the diff. The installer adds guidance to the root `AGENTS.md` or active `AGENTS.override.md`, preserves existing memory rows, creates four files under `verification/`, installs `.agents/skills/bend2-proofs/` and merges three commands into `.codex/hooks.json`. It leaves unrelated hooks and existing rules alone. It refuses conflicting files. Include the project files and the skill directory in version control for teammates, taking care with private overrides. The four sample projects stay in the kit.
2. Start a new Codex session so it loads the [project instructions](https://learn.chatgpt.com/docs/agent-configuration/agents-md). In a trusted project, inspect the script and review the three project commands using [`/hooks` in the Codex CLI](https://learn.chatgpt.com/docs/hooks#review-and-trust-hooks). Codex skips untrusted commands. No global configuration changes are made.
3. Work normally. A request such as “Fix archived items becoming visible again after a delayed publish” gives Codex enough context to investigate the applicable decision. It reviews the affected area as it works. For an immediate baseline across a large existing backlog, a one-time request such as “Review all existing architecture decisions and implement the justified checks” broadens that scope.

Use `--no-hooks` to include the proof skill and runner while leaving hooks untouched. Use `--memory-only` for Markdown guidance alone. Neither option removes existing files. Repeating the same install is safe. To remove the integration, remove the two added guidance sections, the three matching hook entries and the installed skill if no longer needed. Keep useful records and tests, including any verification files they need.

## Bend proof skill

Full installs make [bend2-proofs](bend2-proofs/SKILL.md) available to everyone working in the project. [Codex discovers project skills](https://learn.chatgpt.com/docs/build-skills) from subdirectories and reads the full instructions on demand. If you also have a personal copy, both may appear. Use the repository copy at `.agents/skills/bend2-proofs/SKILL.md` to follow the project's version. The installer leaves personal skills alone.

The skill includes three worked examples and their regression checks. The installer copies these files without running them or installing a compiler. Bend remains optional for projects without Bend rules. With Bend and BendTT available, check the installed examples from the project root with

```bash
python3 -I -B .agents/skills/bend2-proofs/scripts/check_examples.py
```

To upgrade, rerun the installer. It updates recognized, unedited copies of the guide and bundled skill, leaving project decisions and memories in place. If a local change conflicts, it stops before writing. When the runner changes, the installer updates matching older hook commands to verify its hash. Review changed commands in `/hooks`. When upgrading with `--no-hooks` and an existing hooks file, the installer keeps the earlier runner to preserve existing checks.

### Install Bend 2 on Windows (optional)

[Install-Bend2.ps1](Install-Bend2.ps1) builds the Bend 2.0.41 interpreter and BendTT proof kernel for Windows 10 and 11 on x64. This unofficial build supports the proof workflow. Native C and GPU compilation are outside its scope. Use `install.py` separately to set up project memory and hooks.

From the kit root, run the script in 64-bit Windows PowerShell 5.1 or PowerShell 7. Allow about 951 MB of downloads and 5 GB of free space. You do not need administrator rights or a GPU.

```powershell
.\Install-Bend2.ps1
```

If Windows PowerShell blocks local scripts, review the installer first. Where your policy permits, run it with `powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File .\Install-Bend2.ps1`. This setting applies only to that process.

The script verifies the SHA-256 hashes of the Bend, Bun and Lean archives, builds Bend and BendTT, and checks a proof. It adds `%USERPROFILE%\.bend\bin` to your user `PATH`. Restart any open Codex and terminal sessions to pick up the change. An existing `BENDTT` environment variable overrides the bundled kernel.

From the kit root, confirm that `bend version` prints `bend 2.0.41+win` and run the examples with Python 3.9+.

```powershell
bend version
python -I -B .\bend2-proofs\scripts\check_examples.py
```

Use `-ArchiveDirectory` for an offline install, `-InstallDir` to choose a directory, or `-NoPath` to leave `PATH` unchanged. The [script header](Install-Bend2.ps1) lists the required archive names and command examples.

## Checking CUDA kernel changes

Full installations include a short reminder in the active project instructions. It points to `verification/cuda.md`, generated from the [CUDA sanitizer skill](cuda-sanitizer/SKILL.md). Rerun the installer to add this guidance to an earlier full installation. The personal skill also works in projects without the kit.

For CUDA kernels, Codex can select NVIDIA Compute Sanitizer alongside ordinary correctness checks. The [CUDA example](examples/cuda/README.md) uses `make memcheck` to run the kernel under the sanitizer. Use the CUDA environment configured for your system. With the toolkit available and a compatible GPU visible, run this from the kit directory.

```bash
make -C examples/cuda memcheck
```

The sanitizer is optional. Installing the kit does not require CUDA, start GPU jobs or change shell configuration.

## What becomes automatic

The [short instructions](proof-instructions.md) direct Codex to run a local inventory and follow the [decision procedure](verification/project-memory.md) without a special prompt. It reads accepted decisions, looks for new durable constraints in the task and code, and chooses the least expensive adequate check. The runner inventories files. Codex supplies the architectural judgment and writes the adapter. Watch for misclassified decisions, especially when the intent is implicit.

| Choice | Example | Required evidence |
| --- | --- | --- |
| Bend | Every event sequence after archiving leaves the item archived | Named laws, a BendTT verdict, an executable comparison with production code and a negative regression |
| Native | A framework already enforces a direct dependency restriction | A focused test, build or linter command |
| Note | Why a desktop client shares a C++ library | Reason and link to the decision |
| Deferred | The rule concerns a service whose behavior cannot yet be observed | Explicit blocker and condition for revisiting |

The project table indexes decisions, recurring terms and verified lessons with short keys. It should stay readable in a new session. See [the C++ example table](examples/catalog/docs/agent-memory.md) and its [machine-readable rules](examples/catalog/verification/decisions.json). A correction that reveals a missing case should leave behind a regression and a revised entry. For policy changes, revise the rationale and affected evidence together. Keep proposals distinct from accepted requirements.

### What the evidence labels mean

**A memory needs no Bend proof.** Start each decision or engineering lesson with one label in the Evidence column. The label describes support for the claim. Acceptance is recorded separately. Definitions need no label.

| Label | When to use it | [Catalog example](examples/catalog/docs/agent-memory.md) |
| --- | --- | --- |
| Unproven | Cite the rationale or gap when direct evidence is missing or stale. | The desktop client motivates a packaging choice. |
| Empirically verified | Link the exact test or benchmark, give a rerun command and record the scope and result of a fresh run. | All six C++ transitions matched. With the guard removed, the comparison caught a delayed Publish restoring an archived item. |
| Model proven | Cite the applicable named law, proof and implementation comparison after a fresh `PASS KEY (bend)`. | `archive_final` establishes that no later event restores publication in the model. |

Keep claims within the tested cases or proven assumptions. For a performance claim, link the measured results, workload, environment and baseline. A green suite alone gives the next agent too little information to reproduce an observation.

When there is a useful generalization, link a **[Hypothetical Proof](examples/catalog/docs/architecture/001-archive.md#hypothetical-proof)**. Outline the proposed law, assumptions, proof method and comparison with real code. This leaves the evidence label unchanged and creates no check or deferral. Skip it when formalization would add little.

The [installed instructions](evidence-instructions.md) tell Codex to revisit affected labels. The runner checks registered rules and leaves Markdown labels to Codex. Native checks and notes can pass strict mode without Bend. Required checks still apply. Reinstall to update earlier projects. Existing memory rows are preserved until reviewed.

## Running the checks

Run these from the installed project's Git root. Codex uses the same commands.

```bash
python3 -I verification/memory.py plan
python3 -I verification/memory.py check
python3 -I verification/memory.py check --strict
```

- `plan` reports source extensions, build hints, registered checks and unclassified records. Use `plan --all` to expand the decision list. The default scan covers Markdown, MDX, AsciiDoc and reStructuredText under `docs/architecture`, `docs/adr` and `adr`, skipping index, README and template files. Customize `decision_dirs` or link other records explicitly. Hints are independent of the languages supported by a specific compiler.
- `review KEY` records the current decision text hash after review. Editing a registered decision invalidates the previous review. This records what Codex read. It gives no approval authority.
- `check KEY` runs one rule. `check` runs all registered checks fresh, flags missing evidence and reports uncovered decisions. `check --strict` also fails on unclassified records and deferrals. Add it to CI after reviewing the backlog. Review the commands and provide the required compilers and runtimes in a suitable isolated environment. Each command has a five-minute timeout. An empty registry with no detected decisions has no executable coverage.
- The hook for `UserPromptSubmit` takes a baseline. `PostToolUse` reminds Codex once after a detected edit. `Stop` can request one corrective pass when a decision or checked input changed and evidence is missing. It also flags removals and changes from an executable rule to a note. It leaves unchanged pre-existing issues alone. It cannot guarantee that the agent resolves the problem. Use CI to enforce checks before merging.
- Hook commands verify the runner's content hash. Review any changed runner before updating its matching commands and trusting them again. Hooks inspect files and local results. Application commands execute through `check` under normal development permissions. The ignored `.project-memory-cache/` holds disposable local state. Digests cover the rule definition, decision, runner, Bend folder and listed inputs. Include every relevant component and build dependency. Keep those paths narrow for large projects. Local results can be stale if a toolchain or undeclared dependency changes. CI always runs the checks again.

## Evidence from four working projects

| Example | What Bend proves | What the adapter measures |
| --- | --- | --- |
| [Python layer isolation](examples/imports/docs/architecture/domain-isolation.md) | No permitted internal path of any finite length leads from Domain to Store | [Parse source](examples/imports/verification/bend/domain-isolation/check.py) and check four distinct cross-layer edges against that same policy |
| [C and Python retries](examples/polyglot/docs/architecture/retry-owner.md) | Sends are bounded by worker ticks over every finite history. Two orders of the same signals require different send counts. | [Compare C and Python](examples/polyglot/verification/bend/retry-owner/check.py) on all nine state and signal pairs each, every history through length five, stratified longer samples and targeted regressions (3,843 comparisons) |
| [C++ catalog](examples/catalog/docs/architecture/001-archive.md) | No later event can restore an archived item | [Compile and call the public API](examples/catalog/verification/bend/archive-final/check.py) for six transitions, then reproduce the old failure in a temporary copy |
| [CUDA grid-stride histogram](examples/cuda/README.md) | Each index maps to one legal thread and loop iteration at any positive grid width | [Run a compiled GPU kernel](examples/cuda/verification/bend/grid-stride/check.py) for 100 launches, then catch a duplicate count and a one-past-the-end access in padded buffers |

The [verification guide](verification/project-memory.md#choose-conformance-cases) favors generating every legal case within practical bounds. For very large spaces it recommends reproducible sampling alongside known failures and boundary cases. Agents [check which behaviors the cases exercise](verification/project-memory.md#preserve-coverage-when-extending-tests) and adjust sampling when important gaps remain. The [retry tests](examples/polyglot/tests/test_conformance.py) check the generated case set, reproduce the sample and catch faults specific to a single input form or sequence length. The [memory table](examples/polyglot/docs/agent-memory.md) records the evidence separately from the proof.

The catalog example came from a fresh agent given an ordinary bug report and the installed project instructions. The agent chose a proof for the archive rule and a note for the packaging decision. The adapter caught the broken C++ implementation even while the theorem passed. That trial demonstrates one successful run. It cannot predict every future classification.

**The proof covers the model.** The link to real software depends on the adapter and assumptions. Static import extraction can miss runtime loading. Exhaustive state and event pairs assume a complete description of state. A count alone cannot prove faithful extraction. Review the specification, observation functions, adapter, inputs and regression alongside the code. A missing tool or unobservable boundary belongs in the reported gaps.

## Reproduce the tests

The default suite assumes a POSIX shell, symlink support and executable permissions. It uses Git, Python 3.9+, `cc` with C11, `c++` with C++17, [Bend 2.0.41](https://github.com/bendlang/bend/releases/tag/v2.0.41) and the BendTT kernel. Projects without Bend rules need no Bend installation. The optional discovery test uses the Codex CLI. From the kit directory, run

```bash
python3 -I -B -m unittest discover -s tests -v
python3 -I -B bend2-proofs/scripts/check_examples.py
```

The CUDA model and adapter tests run without a GPU. The live CUDA integration test is opt-in. On a machine with a visible NVIDIA GPU and a compatible CUDA toolkit, run the following from the kit root. The [CUDA example](examples/cuda/README.md) explains how to select compilers and includes a standalone `make check` command.

```bash
RUN_CUDA_TESTS=1 python3 -I -B tests/test_cuda.py -v
```

To try an example in a new disposable checkout, install the kit first and overlay the example as its application.

```bash
demo=$(mktemp -d)
git init -q "$demo"
python3 -I install.py "$demo" --no-hooks
cp -R examples/catalog/. "$demo/"
(cd "$demo" && python3 -I verification/memory.py check --strict)
```

The bundled [Bend skill](bend2-proofs/SKILL.md) includes small worked proofs. The [Bend guide](https://github.com/bendlang/bend/blob/v2.0.41/guide/GUIDE.md#laws-and-proofs) explains laws and proofs. The runner requires `--verdict`, which checks translated terms with BendTT. The [translation itself is outside the proof](https://github.com/bendlang/bend/blob/v2.0.41/README.md#limitations). A fresh kernel build for this version needs Lean and leanc 4.34.0, or provide a prebuilt kernel via `BENDTT`.
