import Base
import ./policy.bend as T
import ./PROOF.bend as Proof

def main() -> T.Ticket & T.Ticket:
  (T.close(T.Open{7n}), T.close(T.close(T.Open{7n})))
