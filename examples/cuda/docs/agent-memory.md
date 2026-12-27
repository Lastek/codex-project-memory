# Project memory

Use one row per active decision, verified lesson or recurring project term. Keep keys stable. Use links relative to this file.
Label decision and lesson evidence `Unproven`, `Empirically verified` (linked test, command, scope and result) or `Model proven` (named law and checked implementation). Link any **Hypothetical Proof** separately.

| Key | Applies when | Definition or action | Evidence |
| --- | --- | --- | --- |
| grid-stride | 1D CUDA histogram indexing | For positive grid width W, each index below n belongs to exactly one thread j and round k with index j + kW. | Model proven · `in_grid`, `coverage`, `lane_inverse`, `round_inverse` · [Decision](architecture/grid-stride.md) · [Proof](../verification/bend/grid-stride/PROOF.bend) · [100 GPU launches](../verification/bend/grid-stride/check.py) |
