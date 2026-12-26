# Project memory

Use one row per active decision, verified lesson or recurring project term. Keep keys stable. Use links relative to this file.

| Key | Applies when | Definition or action | Evidence |
| --- | --- | --- | --- |
| grid-stride | CUDA histogram indexing | Global thread j processes j + kW while the index is below n. W is the full grid width. Each valid sample contributes exactly once. | [Decision](architecture/grid-stride.md) · [Proof](../verification/bend/grid-stride/PROOF.bend) · [GPU check](../verification/bend/grid-stride/check.py) via `make check` |
