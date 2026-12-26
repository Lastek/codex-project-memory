import Base
import ./policy.bend as P

# A path is allowed exactly when each adjacent import is allowed.
# An empty list of intermediates asks about the direct edge.
def path(via: List<P.Layer>, src: P.Layer, dst: P.Layer) -> Bool:
  match via:
    case Nil{}:
      P.allows(src, dst)
    case Con{+hop, rest}:
      P.allows(src, hop) && path(rest, hop, dst)

law api_uses_storage_through_service:
  {path([P.Service{}], P.Api{}, P.Store{}) == True{} : Bool}

law domain_uses_core:
  {P.allows(P.Domain{}, P.Core{}) == True{} : Bool}

law domain_cannot_reach_storage:
  for via: List<P.Layer>
  {path(via, P.Domain{}, P.Store{}) == False{} : Bool}
