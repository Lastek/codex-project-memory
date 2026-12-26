---
name: cuda-sanitizer
description: Use NVIDIA Compute Sanitizer when writing, changing, debugging or testing CUDA kernels, including .cu and .cuh code. Includes the working Debian WSL Conda cuda environment.
---

# CUDA kernel checks

## Debian WSL

Start with the project's own build and test targets. On this WSL host use the existing Conda `cuda` environment directly, even from a fresh shell. It configures the host compiler. For a standalone test on the local RTX 5070 Ti, adapt these commands to the actual filenames.

```bash
/opt/miniconda3/bin/conda run -n cuda --no-capture-output nvcc -std=c++17 -O2 -lineinfo -arch=sm_120 kernel_test.cu -o kernel_test
/opt/miniconda3/bin/conda run -n cuda --no-capture-output compute-sanitizer --tool memcheck --error-exitcode 77 ./kernel_test
```

- Try the build first. Skip routine PATH, version, device-node and driver probes. Investigate a specific dependency if the build or test fails. Let `nvcc` resolve headers such as `<cub/block/block_reduce.cuh>` through its include paths.
- Compilation works in the sandbox. GPU runs here require the normal approval flow outside the sandbox. If hardware identification is actually needed, use `/usr/lib/wsl/lib/nvidia-smi` with GPU access. Keep the target architecture local to this test.
- The kit's histogram example has a ready-made target. From `examples/cuda`, run `/opt/miniconda3/bin/conda run -n cuda --no-capture-output make memcheck`.

For other hosts or project-specific environments, use the configured toolchain and GPU target. Look for `compute-sanitizer` on PATH or beside the configured `nvcc` if needed.

## Select the check

When writing or changing a kernel, consider a focused run on small deterministic inputs, including partial blocks and boundary sizes. Keep the normal output comparison. Sanitizers can miss wrong results such as double counting.

Start with `memcheck` for invalid or misaligned accesses. Depending on what changed, repeat with `racecheck` for shared-memory hazards, `initcheck` for uninitialized device global memory reads or `synccheck` for synchronization misuse. See [NVIDIA's tool guide](https://docs.nvidia.com/compute-sanitizer/ComputeSanitizer/index.html). Choose relevant checks. Running every tool on every change is unnecessary.

Confirm that the GPU case actually ran, inspect the tool summary and warnings, and check the exit code. Report a skipped test, unavailable GPU, timeout or debugger initialization failure as unverified. If a sandbox hides the GPU, use the normal approval flow for the focused test. Keep driver settings unchanged. For a recurring failure, preserve a small regression and record the working command in project memory when applicable. Keep GPU execution in the project's test workflow, outside automatic Codex hook scripts.
