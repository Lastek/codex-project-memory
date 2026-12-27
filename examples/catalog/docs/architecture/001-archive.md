# Item visibility

Accepted. For one item with events applied serially, a draft can become public by publishing. Archiving any item permanently suppresses publication. No sequence of further events can ever resurrect it, including delayed or duplicate events after replay. Repeating a publish on a live item is harmless. Items begin in draft. An incorrect implementation has made withdrawn items visible to customers twice. This is the shared contract for all importers.

## Hypothetical Proof

If another importer adopts this policy, consider proving why checking all six transitions suffices for replay. This is a proposal. The existing `archive_final` law concerns the model alone.

Assume a deterministic transition table T with three states, two events and no hidden state. Suppose T agrees with [the policy](../../verification/bend/archive-final/policy.bend) on every pair. The proposed law says that for every starting state and finite event list, replaying T gives the same final state as [the model's replay](../../verification/bend/archive-final/LAWS.bend).

Induct on the event list. Both replays return the starting state for an empty list. For a nonempty list, agreement on the first transition gives a common state for the induction hypothesis on the remaining events.

For each compiled importer, [compare all six pairs](../../verification/bend/archive-final/check.py) and keep the missing-guard regression. Review determinism and hidden state separately. The comparison alone cannot establish those assumptions.
