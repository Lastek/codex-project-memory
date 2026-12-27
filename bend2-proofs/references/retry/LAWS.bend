import Base
import ./policy.bend as P

def workers(es: +List<P.Signal>) -> Nat:
  match es:
    case Nil{}:
      0n
    case Con{P.Worker{}, tail}:
      1n+workers(tail)
    case Con{_, tail}:
      workers(tail)

# Positive behavior matters. A controller that never sends must fail.
law dispatch:
  {P.step(P.Worker{}, P.Idle{}) == P.Send{} : P.Action}

law no_overlap:
  {P.step(P.Worker{}, P.Pending{}) == P.Hold{P.Pending{}} : P.Action}

law timeout_rearms:
  {P.step(P.Timeout{}, P.Pending{}) == P.Hold{P.Idle{}} : P.Action}

law timeout_never_sends:
  for s: P.Phase
  {P.count(P.step(P.Timeout{}, s), 0n) == 0n : Nat}

law ack_settles:
  for s: P.Phase
  {P.step(P.Ack{}, s) == P.Hold{P.Settled{}} : P.Action}

# Same signals, different order. An intervening timeout permits a second send.
law retry_sequence:
  {P.sends([P.Worker{}, P.Timeout{}, P.Worker{}], P.Idle{}) == 2n : Nat} &
  {P.sends([P.Worker{}, P.Worker{}, P.Timeout{}], P.Idle{}) == 1n : Nat}

law settled_is_quiet:
  for es: +List<P.Signal>
  {P.sends(es, P.Settled{}) == 0n : Nat}

law worker_bound:
  for es: +List<P.Signal>
  for s: P.Phase
  {Nat.is_le(P.sends(es, s), workers(es)) == True{} : Bool}
