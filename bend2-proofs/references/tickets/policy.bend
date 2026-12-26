import Base

type Ticket is Data:
  Open{id: Nat}
  Closed{id: Nat}

def close(ticket: Ticket) -> Ticket:
  match ticket:
    case Open{id}:
      Closed{id}
    case Closed{id}:
      Closed{id}
