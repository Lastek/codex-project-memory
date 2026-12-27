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

The adapter generates histories and compares total sends with the same
Bend `sends` function used in the laws.

- **Exhaustive.** Three starting phases and every sequence of zero through
  five signals give 1,092 histories. Each extra level triples the number
  of sequences at that level. Depth five includes the full skipped-ack
  regression and keeps repeated C launches practical in the test suite.
- **Stratified sample.** For each starting phase and each length from 6
  through 66, draw one sequence of independent, equally likely signals
  using Python's `Random(1729).choices`. These 183 draws give each length
  equal attention. They do not estimate the production failure rate.
- **Targeted.** Run all five original regressions first. Four also occur
  in the exhaustive set. The fifth starts pending with 64 worker ticks,
  then a timeout and a worker tick. Only the last tick sends.

After removing duplicates, Python exercises all 1,276 histories as both
lists and single-pass iterators. C exposes only a single-step API, so
the driver chains calls for the 1,273 nonempty histories. With the 18
single-step checks this gives 3,843 comparisons. Coverage above five
signals is partial and no histories longer than 66 are checked.

Matching outputs alone allow a second copy of the retry logic.
[test_batch_uses_step](../../tests/test_conformance.py) substitutes distinctive
step results and checks the calls, phases and sum for both Python input forms.

This covers dispatch requests only. Concurrent workers, invalid signals, HTTP
library retries and duplicate effects after a lost acknowledgement are outside
the model. Check receiver idempotency separately. Revisit this decision if
processing becomes concurrent or acknowledgements identify individual attempts.
