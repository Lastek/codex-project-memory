# Project memory

Use one row per active decision, verified lesson or recurring project term. Keep keys stable. Use links relative to this file.

| Key | Applies when | Definition or action | Evidence |
| --- | --- | --- | --- |
| archive-final | Serial events on a single catalog item | Start in Draft. Publish makes a live item Public and can repeat. Once archived, an item stays Archived through every subsequent event, including delayed Publish and replay. | [Decision](architecture/001-archive.md) · [Proof](../verification/bend/archive-final/PROOF.bend) · [C++ comparison](../verification/bend/archive-final/check.py) via `make check` |
| catalog-library | Component packaging | Keep the catalog reusable as a C++ library for the desktop client. Revisit if that client retires. | [Decision](architecture/002-implementation.md) |
