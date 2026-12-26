# CUDA histogram with a verified grid-stride assignment

**Can a change in launch geometry silently double-count samples?** This example answers that question with a proof about the indexing rule and tests of a compiled CUDA kernel on a real GPU.

For two blocks of 32 threads, the stride is 64. With 65 samples, the beginning of the schedule looks like this.

| Global thread | First pass | Second pass |
| --- | --- | --- |
| 0 | 0 | 64 |
| 1 | 1 | Stops at 65 |
| 32 | 32 | Stops at 96 |
| 63 | 63 | Stops at 127 |

See the [decision and assumptions](docs/architecture/grid-stride.md), [memory entry](docs/agent-memory.md), [kernel](src/histogram.cu), [laws](verification/bend/grid-stride/LAWS.bend), [proof](verification/bend/grid-stride/PROOF.bend) and [GPU adapter](verification/bend/grid-stride/check.py).

## Run the standalone example

From this directory with Bend 2.0.41, BendTT, Python 3.9+, Make, a CUDA toolkit supporting `-arch=native`, a compatible C++17 host compiler and a visible NVIDIA GPU, run

```bash
make check
```

On the tested Debian WSL setup, use the Conda environment named `cuda`. These commands work from an unactivated shell. The first runs the kernel comparisons and deliberate regressions. The second runs the valid kernels under NVIDIA Compute Sanitizer and requires both zero reported errors and matching results.

```bash
/opt/miniconda3/bin/conda run -n cuda --no-capture-output make check
/opt/miniconda3/bin/conda run -n cuda --no-capture-output make memcheck
```

With `conda activate cuda` already in effect, use `make check` and `make memcheck` directly. The WSL test used CUDA 13.3 on an RTX 5070 Ti. Conda selects the host compiler during activation. When invoking the toolkit outside Conda, the adapter accepts `CUDACXX` for the compiler and `CUDAHOSTCXX` for the host compiler. On this WSL installation, `CUDACXX=/opt/miniconda3/envs/cuda/bin/nvcc CUDAHOSTCXX=/usr/bin/g++ make memcheck` also works. It looks for `compute-sanitizer` on PATH and then beside the configured compiler.

Expect `ALL PROOFS CHECK`, `CONFORMANCE 100`, then two caught regressions from temporary copies of the [kernel](src/histogram.cu). Each copy still builds and the original Bend proof still passes.

| Deliberate change | Expected failure on 65 samples |
| --- | --- |
| Use block size for the stride | Index 32 is counted twice. |
| Let the loop process index n | Guard bin 65 receives one vote. |

Without GPU access, `make model` verifies the four Bend laws alone. A successful hardware check always requires real device results. The optional memory diagnostic requires driver debugging support. A WDDM debugger initialization error leaves the diagnostic unverified. The standard GPU check runs independently.

## Exercise the Codex integration

From the **kit root**, create a disposable Git project and overlay this example after installing the standard kit. The installer leaves the example application out of ordinary projects.

```bash
demo=$(mktemp -d)
git init -q "$demo"
python3 -I install.py "$demo"
cp -R examples/cuda/. "$demo/"
cd "$demo"
python3 -I verification/memory.py plan
/opt/miniconda3/bin/conda run -n cuda --no-capture-output python3 -I verification/memory.py check --strict
```

Use the compiler environment appropriate to your host. When opening that checkout in Codex, review the hook commands and trust them using `/hooks`. The [registered rule](verification/decisions.json) covers the sources, Makefile, architecture record and verification folder. The hooks track edits. Codex runs the hardware checks with normal permissions. The model covers arbitrary positive grid widths, while the kernel checks sample 50 input and launch combinations twice each.
