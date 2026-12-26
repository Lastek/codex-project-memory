import Base
import ./policy.bend as P

# The observation functions are part of the specification.
def next(a: P.Action) -> P.Phase:
  match a:
    case P.Send{}:
      P.Pending{}
    case P.Hold{s}:
      s

def count(a: P.Action, rest: Nat) -> Nat:
  match a:
    case P.Send{}:
      1n+rest
    case P.Hold{_}:
      rest

def sends(es: +List<P.Signal>, s: P.Phase) -> Nat:
  match es:
    case Nil{}:
      0n
    case Con{e, tail}:
      +a = P.step(e, s)
      count(a, sends(tail, next(a)))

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
  {count(P.step(P.Timeout{}, s), 0n) == 0n : Nat}

law ack_settles:
  for s: P.Phase
  {P.step(P.Ack{}, s) == P.Hold{P.Settled{}} : P.Action}

law settled_is_quiet:
  for es: +List<P.Signal>
  {sends(es, P.Settled{}) == 0n : Nat}

law worker_bound:
  for es: +List<P.Signal>
  for s: P.Phase
  {Nat.is_le(sends(es, s), workers(es)) == True{} : Bool}
