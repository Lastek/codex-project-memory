# Count each histogram input exactly once

**Accepted for one-dimensional CUDA launches.** The [histogram](../../src/histogram.cu) must count each of the first `n` samples once, even when the input is longer than the grid or ends partway through a pass. No thread should process index `n`. We use a grid-stride loop so launch size can be chosen independently of input length. The bin increments are atomic because several inputs can name the same bin.

## One example

Launch two blocks of 32 threads on 65 samples. Global thread 0 handles indices 0 and 64. Thread 1 handles index 1 and stops before 65. Thread 32 starts at index 32. Using a stride of 32 instead of 64 lets thread 0 process index 32 too. The histogram still looks plausible, but some samples are counted twice.

## What is proved

For grid width `W = blocks × threads`, a global thread `j` visits index `i = j + kW` on round `k`, where `0 ≤ j < W`. The [Bend model](../../verification/bend/grid-stride/policy.bend) computes the owner by cycling through the legal thread IDs. It represents W as one plus the last thread ID, so zero width is unrepresentable. Here the model's word “lane” means a global thread ID across the whole grid.

The [four laws](../../verification/bend/grid-stride/LAWS.bend) and [proofs](../../verification/bend/grid-stride/PROOF.bend) establish a one-to-one assignment for arbitrary natural-number indices and positive widths.

| Law | Meaning |
| --- | --- |
| `in_grid` | The computed thread exists in the grid. |
| `coverage` | Visiting the computed thread and round returns the original index. |
| `lane_inverse` | Decoding a visit recovers the same thread. |
| `round_inverse` | Decoding a visit recovers the same round. |

## What is checked on the GPU

The [adapter](../../verification/bend/grid-stride/check.py) compiles the application kernel with [a CUDA observer](../../verification/bend/grid-stride/observe.cu) and compares it to freshly evaluated Bend output. It exercises six grids, including a single thread, non-warp-sized blocks, and two different layouts of 64 threads. The 50 cases include zero length, neighboring sizes around full passes, and 513 samples.

- In the first launch for each case, sample `i` names bin `i`. Every valid bin must have count one. A diagnostic buffer records the owning thread. Its atomic minimum gives deterministic evidence even under duplicate visits. The counts expose duplicates that a thread ID alone could hide.
- In the second launch, tracing is disabled and the samples share seven bins. The adapter checks all counts, including unused bins.
- The observer allocates one extra sample and bin and checks that they stay unused. Both deliberate mutations run in temporary copies. A missing grid-size factor causes a duplicate count. An inclusive upper bound touches the extra bin without accessing unallocated memory.

## Limits and review triggers

Assume valid bin IDs, zeroed counters, 64-bit index arithmetic and a positive 1D grid whose total thread count fits in an unsigned 32-bit value. The kernel takes a 32-bit sample count. The proof uses natural numbers. It does not verify compiled instructions, atomic implementation, device memory safety, or performance. The GPU comparisons sample finite cases and the extra bin detects the specific one-past-the-end error. Revisit the mapping and tests for multidimensional grids, vectorized loads, wider counts, shared-memory aggregation or per-thread batching.
