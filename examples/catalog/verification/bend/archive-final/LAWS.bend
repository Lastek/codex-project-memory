import Base
import ./policy.bend as P

def replay(events: +List<P.CatalogEvent>, before: P.State) -> P.State:
  match events:
    case Nil{}:
      before
    case Con{event, tail}:
      replay(tail, P.step(event, before))

law publish_draft:
  {P.step(P.Publish{}, P.Draft{}) == P.Public{} : P.State}

law republish:
  {P.step(P.Publish{}, P.Public{}) == P.Public{} : P.State}

# Any prior state and any finite suffix, including no further events.
law archive_final:
  for events: +List<P.CatalogEvent>
  for before: P.State
  {replay(events, P.step(P.Archive{}, before)) == P.Archived{} : P.State}
