---
name: cuda-sanitizer
description: Use NVIDIA Compute Sanitizer when writing, changing, debugging or testing CUDA kernels, including .cu and .cuh code.
---

# CUDA kernel checks

## Use the project toolchain

Prefer the project's build and GPU test targets. Use its configured CUDA architecture and host compiler. For source locations, enable `-lineinfo` when practical. Let the compiler resolve toolkit headers. Investigate dependencies only when needed.

In the active CUDA environment, run a test executable that actually launches the changed kernel. Substitute its real name and arguments.

```bash
compute-sanitizer --tool memcheck --error-exitcode 77 ./kernel_test
```

If the tool is missing from PATH, check beside the configured CUDA compiler or use the project's environment manager. The kit's histogram example provides `make memcheck` in `examples/cuda`. Keep machine-specific paths and GPU target overrides in local settings.

## Select the check

When writing or changing a kernel, consider a focused run on small deterministic inputs, including partial blocks and boundary sizes. Keep the normal output comparison. Sanitizers can miss wrong results such as double counting.

Start with `memcheck` for invalid or misaligned accesses. Depending on what changed, repeat with `racecheck` for shared-memory hazards, `initcheck` for uninitialized device global memory reads or `synccheck` for synchronization misuse. See [NVIDIA's tool guide](https://docs.nvidia.com/compute-sanitizer/ComputeSanitizer/index.html). Choose relevant checks. Running every tool on every change is unnecessary.

Confirm that the GPU case actually ran, inspect the tool summary and warnings, and check the exit code. Report a skipped test, unavailable GPU, timeout or debugger initialization failure as unverified. If a sandbox hides the GPU, use the normal approval flow for the focused test. Keep driver settings unchanged. For a recurring failure, preserve a small regression and record the working command in project memory when applicable. Keep GPU execution in the project's test workflow, outside automatic Codex hook scripts.
