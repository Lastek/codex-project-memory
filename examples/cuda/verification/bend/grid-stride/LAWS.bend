import Base
import ./policy.bend as P

# A positive grid has width 1 + last. Lane j visits j, j+width, ...
def visit(round: Nat, j: Nat, +last: Nat) -> Nat:
  match round:
    case 0n:
      j
    case 1n+p:
      1n+Nat.add(last, visit(p, j, last))

# The round counts completed grid traversals.
def rounds(i: Nat, left: Nat, lane: Nat) -> Nat:
  match i left:
    case 0n _:
      0n
    case 1n+t 0n:
      1n+rounds(t, lane, 0n)
    case 1n+t 1n+r:
      rounds(t, r, 1n+lane)

law in_grid:
  for i: Nat
  for last: Nat
  {Nat.is_le(P.owner(i, last), last) == True{} : Bool}

law coverage:
  for i: Nat
  for last: Nat
  {visit(rounds(i, last, 0n), P.owner(i, last), last) == i : Nat}

# Any legal lane j leaves some number of lanes beyond it.
law lane_inverse:
  for +k: Nat
  for +j: Nat
  for +gap: Nat
  {P.owner(visit(k, j, Nat.add(j, gap)), Nat.add(j, gap)) == j : Nat}

law round_inverse:
  for +k: Nat
  for +j: Nat
  for +gap: Nat
  {rounds(visit(k, j, Nat.add(j, gap)), Nat.add(j, gap), 0n) == k : Nat}
