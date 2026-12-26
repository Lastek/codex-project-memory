import Base
import ./policy.bend as P
import ./LAWS.bend as Laws

def Laws.api_uses_storage_through_service():
  {==}

def Laws.domain_uses_core():
  {==}

# Once inside Core, the only permitted next hop is another Core module.
def core_closed(via: List<P.Layer>) -> {Laws.path(via, P.Core{}, P.Store{}) == False{} : Bool}:
  match via:
    case Nil{}:
      {==}
    case Con{P.Core{}, rest}:
      core_closed(rest)
    case Con{P.Api{}, _}:
      {==}
    case Con{P.Service{}, _}:
      {==}
    case Con{P.Domain{}, _}:
      {==}
    case Con{P.Store{}, _}:
      {==}

def Laws.domain_cannot_reach_storage(via):
  match via:
    case Nil{}:
      {==}
    case Con{P.Core{}, rest}:
      core_closed(rest)
    case Con{P.Api{}, _}:
      {==}
    case Con{P.Service{}, _}:
      {==}
    case Con{P.Domain{}, _}:
      {==}
    case Con{P.Store{}, _}:
      {==}
