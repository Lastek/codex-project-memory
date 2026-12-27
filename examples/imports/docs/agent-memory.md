# Project memory

Use one row per active decision, verified lesson or recurring project term. Keep keys stable. Use links relative to this file.
Label decision and lesson evidence `Unproven`, `Empirically verified` (linked test, command, scope and result) or `Model proven` (named law and checked implementation). Link any **Hypothetical Proof** separately.

| Key | Applies when | Definition or action | Evidence |
| --- | --- | --- | --- |
| domain-isolation | Changing shop imports | Domain can import Core. No permitted internal path from Domain may reach Store. Review dynamic loading separately. | Model proven · `domain_uses_core`, `domain_cannot_reach_storage` · [Decision](architecture/domain-isolation.md) · [Proof](../verification/bend/domain-isolation/PROOF.bend) · [4 static Python edges](../verification/bend/domain-isolation/check.py) |
