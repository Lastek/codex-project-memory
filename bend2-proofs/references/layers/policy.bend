import Base

# The caller imports the target. Core modules may import other Core modules.
type Layer is Data:
  Api{}
  Service{}
  Domain{}
  Core{}
  Store{}

def allows(caller: Layer, target: Layer) -> Bool:
  match caller target:
    case Api{} Service{}:
      True{}
    case Service{} Domain{}:
      True{}
    case Service{} Store{}:
      True{}
    case Domain{} Core{}:
      True{}
    case Core{} Core{}:
      True{}
    case Store{} Core{}:
      True{}
    case _ _:
      False{}
