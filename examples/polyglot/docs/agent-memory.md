# Project memory

Use one row per active decision, verified lesson or recurring project term. Keep keys stable. Use links relative to this file.
Label decision and lesson evidence `Unproven`, `Empirically verified` (linked test, command, scope and result) or `Model proven` (named law and checked implementation). Link any **Hypothetical Proof** separately.

| Key | Applies when | Definition or action | Evidence |
| --- | --- | --- | --- |
| retry-owner | Serial invoice signals | An idle worker tick dispatches. A timeout re-arms a pending invoice without sending. No sends after acknowledgement. | Model proven · `dispatch`, `timeout_rearms`, `timeout_never_sends`, `ack_settles`, `settled_is_quiet`, `retry_sequence` · [Decision](architecture/retry-owner.md) · [Proof](../verification/bend/retry-owner/PROOF.bend) · [9 pairs per language and 1,276 distinct histories](../verification/bend/retry-owner/check.py) |
| retry-batches | Python batch changes | Check that [sends](../src/controller.py) uses the shared step. Matching outputs alone allow copied logic. | Empirically verified · [Delegation test](../tests/test_conformance.py) · `python3 -I -B tests/test_conformance.py RetryChecks.test_batch_uses_step` · For lists and iterators, empty input made zero calls. Three signals used the returned phases and summed to 2. |
| retry-inputs | Extending batch tests | Keep the same regression cases for lists and single-pass iterators. The first worker tick must count. | Empirically verified · [Form-specific regressions](../tests/test_conformance.py) · `python3 -I -B tests/test_conformance.py RetryChecks.test_list_drops_first_signal RetryChecks.test_iterator_drops_first_signal` · Dropping the first signal of worker → timeout → worker reduced sends from 2 to 1. Both checks identified the affected form. |
