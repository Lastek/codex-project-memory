import Base

# The width is last+1. Walk one input position at a time and roll
# the lane back to zero when no further lanes remain in this round.
def walk(i: Nat, left: Nat, lane: Nat) -> Nat:
  match i left:
    case 0n _:
      lane
    case 1n+t 0n:
      walk(t, lane, 0n)
    case 1n+t 1n+r:
      walk(t, r, 1n+lane)

def owner(i: Nat, last: Nat) -> Nat:
  walk(i, last, 0n)

def gather(+n: Nat, +last: Nat, acc: List<Nat>) -> List<Nat>:
  match n:
    case 0n:
      acc
    case 1n+i:
      gather(i, last, owner(i, last) <> acc)

def owners(n: Nat, last: Nat) -> List<Nat>:
  gather(n, last, [])
