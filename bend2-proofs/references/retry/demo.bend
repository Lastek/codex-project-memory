import Base
import ./policy.bend as P
import ./LAWS.bend as Laws
import ./PROOF.bend as Proof

# Duplicate tick, timeout, fresh tick, acknowledgement, then a late tick.
def main() -> Nat & Nat:
  +events = {[P.Worker{}, P.Worker{}, P.Timeout{}, P.Worker{}, P.Ack{}, P.Worker{}] : +List<P.Signal>}
  (Laws.sends(events, P.Idle{}), Laws.workers(events))
