# Project memory

Use one row per active decision, verified lesson or recurring project term. Keep keys stable. Use links relative to this file.

| Key | Applies when | Definition or action | Evidence |
| --- | --- | --- | --- |
| retry-owner | Serial invoice signals | Only an idle worker tick may dispatch. A timeout re-arms the next attempt. No dispatch after acknowledgement. | [Decision](architecture/retry-owner.md) · [Proof](../verification/bend/retry-owner/PROOF.bend) · [Python and C check](../verification/bend/retry-owner/check.py) |
