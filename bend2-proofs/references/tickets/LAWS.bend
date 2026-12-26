import Base
import ./policy.bend as T

law closes_open:
  for id: Nat
  {T.close(T.Open{id}) == T.Closed{id} : T.Ticket}

law close_idempotent:
  for ticket: T.Ticket
  {T.close(T.close(ticket)) == T.close(ticket) : T.Ticket}
