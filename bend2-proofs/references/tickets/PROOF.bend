import Base
import ./policy.bend as T
import ./LAWS.bend as Laws

def Laws.closes_open(id):
  {==}

def Laws.close_idempotent(ticket):
  match ticket:
    case T.Open{id}:
      {==}
    case T.Closed{id}:
      {==}
