import Base

# Events for one invoice, processed in order. Ack is a valid confirmation
# for this invoice, including a late confirmation after a timeout.
type Signal is Data:
  Worker{}
  Timeout{}
  Ack{}

type Phase is Data:
  Idle{}
  Pending{}
  Settled{}

# Send requests one dispatch and moves to Pending. Hold requests none.
type Action is Data:
  Send{}
  Hold{next: Phase}

def step(e: Signal, s: Phase) -> Action:
  match e s:
    case Worker{} Idle{}:
      Send{}
    case Worker{} Pending{}:
      Hold{Pending{}}
    case Worker{} Settled{}:
      Hold{Settled{}}
    case Timeout{} Pending{}:
      Hold{Idle{}}
    case Timeout{} Idle{}:
      Hold{Idle{}}
    case Timeout{} Settled{}:
      Hold{Settled{}}
    case Ack{} _:
      Hold{Settled{}}

# The observation functions are part of the specification.
def next(a: Action) -> Phase:
  match a:
    case Send{}:
      Pending{}
    case Hold{s}:
      s

def count(a: Action, rest: Nat) -> Nat:
  match a:
    case Send{}:
      1n+rest
    case Hold{_}:
      rest

def sends(es: +List<Signal>, s: Phase) -> Nat:
  match es:
    case Nil{}:
      0n
    case Con{e, tail}:
      +a = step(e, s)
      count(a, sends(tail, next(a)))
