# Worker owns invoice retries

**Status** Accepted

For one invoice, process signals in order. Only a worker tick on an idle invoice
requests a send. That send moves the invoice to pending. Ignore further worker
ticks until a timeout returns it to idle or a valid acknowledgement settles it.
A timeout never sends. A late acknowledgement still settles the invoice, even
after a timeout. A settled invoice stays quiet.

Letting the timeout handler retry independently could duplicate the worker's
next attempt. Waiting for the next tick instead may delay recovery.

## Verification and limits

The [laws](../../verification/bend/retry-owner/LAWS.bend) bound sends by worker
ticks over every finite signal sequence and require a send when eligible.
The [check](../../verification/bend/retry-owner/check.py) compares next phase
and requested sends for all nine signal and phase pairs in both the
[Python](../../src/controller.py) and [C](../../src/controller.c) implementations.
It assumes both functions are deterministic and have no hidden state.

This covers dispatch requests only. Concurrent workers, invalid signals, HTTP
library retries and duplicate effects after a lost acknowledgement are outside
the model. Check receiver idempotency separately. Revisit this decision if
processing becomes concurrent or acknowledgements identify individual attempts.
