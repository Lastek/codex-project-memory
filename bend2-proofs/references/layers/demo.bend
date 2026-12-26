import Base
import ./policy.bend as P
import ./LAWS.bend as Laws
import ./PROOF.bend as Proof

# Direct access and access via Service.
def main() -> Bool & Bool:
  (P.allows(P.Domain{}, P.Store{}), Laws.path([P.Service{}], P.Domain{}, P.Store{}))
