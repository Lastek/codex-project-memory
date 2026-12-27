# Project memory

Use one row per active decision, verified lesson or recurring project term. Keep keys stable. Use links relative to this file.
Label decision and lesson evidence `Unproven`, `Empirically verified` (linked test, command, scope and result) or `Model proven` (named law and checked implementation). Link any **Hypothetical Proof** separately.

| Key | Applies when | Definition or action | Evidence |
| --- | --- | --- | --- |
| retry-owner | Serial invoice signals | An idle worker tick dispatches. A timeout re-arms a pending invoice without sending. No sends after acknowledgement. | Model proven · `dispatch`, `timeout_rearms`, `timeout_never_sends`, `ack_settles`, `settled_is_quiet` · [Decision](architecture/retry-owner.md) · [Proof](../verification/bend/retry-owner/PROOF.bend) · [9 pairs each in Python and C](../verification/bend/retry-owner/check.py) |
