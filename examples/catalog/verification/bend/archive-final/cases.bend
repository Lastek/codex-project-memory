import Base
import ./policy.bend as P

def name(state: P.State) -> String:
  match state:
    case P.Draft{}:
      "Draft"
    case P.Public{}:
      "Public"
    case P.Archived{}:
      "Archived"

def event_label(event: P.CatalogEvent) -> String:
  match event:
    case P.Publish{}:
      " Publish "
    case P.Archive{}:
      " Archive "

def row(+before: P.State, +event: P.CatalogEvent) -> IO(Unit):
  label = event_label(event)
  IO.print(String.append(name(before), String.append(label, name(P.step(event, before)))))

def main() -> IO(Unit):
  do IO<Unit>:
    row(P.Draft{}, P.Publish{})
    row(P.Draft{}, P.Archive{})
    row(P.Public{}, P.Publish{})
    row(P.Public{}, P.Archive{})
    row(P.Archived{}, P.Publish{})
    row(P.Archived{}, P.Archive{})
