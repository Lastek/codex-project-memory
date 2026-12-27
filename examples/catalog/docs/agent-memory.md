# Project memory

Use one row per active decision, verified lesson or recurring project term. Keep keys stable. Use links relative to this file.
Label decision and lesson evidence `Unproven`, `Empirically verified` (linked test, command, scope and result) or `Model proven` (named law and checked implementation). Link any **Hypothetical Proof** separately.

| Key | Applies when | Definition or action | Evidence |
| --- | --- | --- | --- |
| archive-final | Serial events on one item | Publish takes Draft to Public and can repeat. After Archive, no later event can restore publication. | Model proven · `publish_draft`, `republish`, `archive_final` · [Decision](architecture/001-archive.md) · [Proof](../verification/bend/archive-final/PROOF.bend) · [6 C++ transitions](../verification/bend/archive-final/check.py) |
| catalog-library | Component packaging | Keep the catalog reusable as a C++ library for the desktop client. Revisit if that client retires. | Unproven · [Decision](architecture/002-implementation.md) |
| check-replay | Testing serial replay | Exercise all state and event pairs through the C++ API. The comparison caught a missing archive guard while the model still passed. | Empirically verified · [regression()](../verification/bend/archive-final/check.py) · `python3 -I -B verification/bend/archive-final/check.py --regression` · 6/6 matched. Without the guard, Archived + Publish returned Public. [Hypothetical Proof](architecture/001-archive.md#hypothetical-proof) |
