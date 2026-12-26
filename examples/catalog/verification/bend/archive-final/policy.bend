import Base

# One item, serialized calls to catalog::apply, starting in Draft.
type State is Data:
  Draft{}
  Public{}
  Archived{}

type CatalogEvent is Data:
  Publish{}
  Archive{}

def step(event: CatalogEvent, before: State) -> State:
  match event before:
    case Archive{} _:
      Archived{}
    case Publish{} Archived{}:
      Archived{}
    case Publish{} _:
      Public{}
