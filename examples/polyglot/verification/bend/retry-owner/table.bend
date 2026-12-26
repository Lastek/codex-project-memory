import Base
import ./policy.bend as P
import ./LAWS.bend as Laws
import ./PROOF.bend as Proof

def phase(s: P.Phase) -> String:
  match s:
    case P.Idle{}:
      "idle"
    case P.Pending{}:
      "pending"
    case P.Settled{}:
      "settled"

def signal(e: P.Signal) -> String:
  match e:
    case P.Worker{}:
      "worker"
    case P.Timeout{}:
      "timeout"
    case P.Ack{}:
      "ack"

# Export the same observations used in the proof.
def row(+e: P.Signal, +s: P.Phase) -> String:
  +a = P.step(e, s)
  signal(e) ++ " " ++ phase(s) ++ " " ++ phase(Laws.next(a)) ++ " " ++ Nat.show(Laws.count(a, 0n))

def main() -> List<String>:
  [row(P.Worker{}, P.Idle{}), row(P.Worker{}, P.Pending{}), row(P.Worker{}, P.Settled{}),
   row(P.Timeout{}, P.Idle{}), row(P.Timeout{}, P.Pending{}), row(P.Timeout{}, P.Settled{}),
   row(P.Ack{}, P.Idle{}), row(P.Ack{}, P.Pending{}), row(P.Ack{}, P.Settled{})]
