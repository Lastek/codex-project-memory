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
