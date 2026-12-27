# Worker owns invoice retries

**Status** Accepted

For one invoice, process signals in order. Only a worker tick on an idle invoice
requests a send. That send moves the invoice to pending. Ignore further worker
ticks until a timeout returns it to idle or a valid acknowledgement settles it.
A timeout never sends. A late acknowledgement still settles the invoice, even
after a timeout. A settled invoice stays quiet.

Letting the timeout handler retry independently could duplicate the worker's
next attempt. Waiting for the next tick instead may delay recovery.

The Python batch counter must call `step` once per signal, in order, using
each returned phase for the next call and summing the returned counts.
This keeps the retry policy in one place as it evolves.

## Verification and limits

The [laws](../../verification/bend/retry-owner/LAWS.bend) bound sends by worker
ticks over every finite signal sequence and require a send when eligible.
`retry_sequence` also requires two sends for worker → timeout → worker
and one for worker → worker → timeout, starting idle. Ignoring the entire
sequence would satisfy the upper bound and fail this law.

The [check](../../verification/bend/retry-owner/check.py) compares next phase
and requested sends for all nine signal and phase pairs in both the
[Python](../../src/controller.py) and [C](../../src/controller.c) implementations.
It assumes both functions are deterministic and have no hidden state.

Five selected histories compare total sends from the same Bend `sends`
function with Python lists, single-pass iterators and repeated C steps.
One starts pending with 64 worker ticks, then a timeout and a worker tick.
Only the last tick sends. These samples can detect truncation without
establishing correctness for all batch lengths. The C API handles one
signal at a time.

Matching outputs alone allow a second copy of the retry logic.
[test_batch_uses_step](../../tests/test_conformance.py) substitutes distinctive
step results and checks the calls, phases and sum for a Python iterator.

This covers dispatch requests only. Concurrent workers, invalid signals, HTTP
library retries and duplicate effects after a lost acknowledgement are outside
the model. Check receiver idempotency separately. Revisit this decision if
processing becomes concurrent or acknowledgements identify individual attempts.
