import Base
import ./policy.bend as P
import ./LAWS.bend as Laws

def Laws.dispatch():
  {==}

def Laws.no_overlap():
  {==}

def Laws.timeout_rearms():
  {==}

def Laws.timeout_never_sends(s):
  match s:
    case P.Idle{}:
      {==}
    case P.Pending{}:
      {==}
    case P.Settled{}:
      {==}

def Laws.ack_settles(s):
  {==}

def Laws.retry_sequence():
  ({==}, {==})

def Laws.settled_is_quiet(es):
  match es:
    case Nil{}:
      {==}
    case Con{P.Worker{}, tail}:
      Laws.settled_is_quiet(tail)
    case Con{P.Timeout{}, tail}:
      Laws.settled_is_quiet(tail)
    case Con{P.Ack{}, tail}:
      Laws.settled_is_quiet(tail)

# If a suffix needs at most m sends, one unused worker tick still fits.
def impossible(b: Bool) -> Type:
  match b:
    case False{}:
      Unit
    case True{}:
      Empty

def clash(h: {False{} == True{} : Bool}) -> Empty:
  %h : impossible(_)
  Unit{}

def weaken(n: Nat, m: Nat, h: {Nat.is_le(n, m) == True{} : Bool}) -> {Nat.is_le(n, 1n+m) == True{} : Bool}:
  match n m:
    case 0n _:
      {==}
    case 1n+p 0n:
      Empty.absurd({Nat.is_le(p, 0n) == True{} : Bool}, clash(h))
    case 1n+p 1n+q:
      weaken(p, q, h)

def Laws.worker_bound(es, s):
  match es s:
    case Nil{} _:
      {==}
    case Con{P.Worker{}, tail} P.Idle{}:
      Laws.worker_bound(tail, P.Pending{})
    case Con{P.Worker{}, +tail} P.Pending{}:
      weaken(P.sends(tail, P.Pending{}), Laws.workers(tail), Laws.worker_bound(tail, P.Pending{}))
    case Con{P.Worker{}, +tail} P.Settled{}:
      weaken(P.sends(tail, P.Settled{}), Laws.workers(tail), Laws.worker_bound(tail, P.Settled{}))
    case Con{P.Timeout{}, tail} P.Idle{}:
      Laws.worker_bound(tail, P.Idle{})
    case Con{P.Timeout{}, tail} P.Pending{}:
      Laws.worker_bound(tail, P.Idle{})
    case Con{P.Timeout{}, tail} P.Settled{}:
      Laws.worker_bound(tail, P.Settled{})
    case Con{P.Ack{}, tail} _:
      Laws.worker_bound(tail, P.Settled{})
