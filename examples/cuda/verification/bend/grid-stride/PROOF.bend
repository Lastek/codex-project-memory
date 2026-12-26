import Base
import ./policy.bend as P
import ./LAWS.bend as Laws

def add_zero(a: Nat) -> {Nat.add(a, 0n) == a : Nat}:
  match a:
    case 0n:
      {==}
    case 1n+p:
      %add_zero(p) : {1n+Nat.add(p, 0n) == 1n+_ : Nat}
      {==}

def add_next(a: Nat, b: Nat) -> {Nat.add(a, 1n+b) == 1n+Nat.add(a, b) : Nat}:
  match a:
    case 0n:
      {==}
    case 1n+p:
      %add_next(p, b) : {1n+Nat.add(p, 1n+b) == 1n+_ : Nat}
      {==}

def zero_back(+a: Nat) -> {a == Nat.add(a, 0n) : Nat}:
  Equal.sym(Nat, Nat.add(a, 0n), a, add_zero(a))

def next_back(+a: Nat, +b: Nat) -> {1n+Nat.add(a, b) == Nat.add(a, 1n+b) : Nat}:
  Equal.sym(Nat, Nat.add(a, 1n+b), 1n+Nat.add(a, b), add_next(a, b))

def le_plus(j: Nat, r: Nat) -> {Nat.is_le(j, Nat.add(j, r)) == True{} : Bool}:
  match j r:
    case 0n 0n:
      {==}
    case 0n 1n+p:
      {==}
    case 1n+p _:
      le_plus(p, r)

# At every step lane + left = last. The selected owner never exceeds it.
def bounded(i: Nat, +left: Nat, +lane: Nat) -> {Nat.is_le(P.walk(i, left, lane), Nat.add(lane, left)) == True{} : Bool}:
  match i left:
    case 0n _:
      le_plus(lane, left)
    case 1n+t 0n:
      %zero_back(lane) : {Nat.is_le(P.walk(t, lane, 0n), _) == True{} : Bool}
      bounded(t, lane, 0n)
    case 1n+t 1n+r:
      %next_back(lane, r) : {Nat.is_le(P.walk(t, r, 1n+lane), _) == True{} : Bool}
      bounded(t, r, 1n+lane)

def Laws.in_grid(i, last):
  bounded(i, last, 0n)

# Decoding i more positions from a cursor at lane gives absolute index lane+i.
def decode(+i: Nat, +left: Nat, +lane: Nat) -> {Laws.visit(Laws.rounds(i, left, lane), P.walk(i, left, lane), Nat.add(lane, left)) == Nat.add(lane, i) : Nat}:
  match i left:
    case 0n _:
      zero_back(lane)
    case 1n+t 0n:
      +k = Laws.rounds(t, lane, 0n)
      +j = P.walk(t, lane, 0n)
      %zero_back(lane) : {Laws.visit(1n+k, j, _) == Nat.add(lane, 1n+t) : Nat}
      %next_back(lane, t) : {1n+Nat.add(lane, Laws.visit(k, j, lane)) == _ : Nat}
      %decode(t, lane, 0n) : {1n+Nat.add(lane, Laws.visit(k, j, lane)) == 1n+Nat.add(lane, _) : Nat}
      {==}
    case 1n+t 1n+r:
      +k = Laws.rounds(t, r, 1n+lane)
      +j = P.walk(t, r, 1n+lane)
      %next_back(lane, r) : {Laws.visit(k, j, _) == Nat.add(lane, 1n+t) : Nat}
      %next_back(lane, t) : {Laws.visit(k, j, 1n+Nat.add(lane, r)) == _ : Nat}
      decode(t, r, 1n+lane)

def Laws.coverage(i, last):
  decode(i, last, 0n)

# Within the first traversal the lane rises by one for each step.
def first_lane(+j: Nat, gap: Nat, +lane: Nat) -> {P.walk(j, Nat.add(j, gap), lane) == Nat.add(j, lane) : Nat}:
  match j:
    case 0n:
      {==}
    case 1n+p:
      %add_next(p, lane) : {P.walk(p, Nat.add(p, gap), 1n+lane) == _ : Nat}
      first_lane(p, gap, 1n+lane)

# Skipping the rest of this traversal restores the initial cursor.
def skip_lane(+r: Nat, i: Nat, +lane: Nat) -> {P.walk(1n+Nat.add(r, i), r, lane) == P.walk(i, Nat.add(r, lane), 0n) : Nat}:
  match r:
    case 0n:
      {==}
    case 1n+p:
      %add_next(p, lane) : {P.walk(1n+Nat.add(p, i), p, 1n+lane) == P.walk(i, _, 0n) : Nat}
      skip_lane(p, i, 1n+lane)

def Laws.lane_inverse(k, j, gap):
  match k:
    case 0n:
      %add_zero(j) : {P.owner(j, Nat.add(j, gap)) == _ : Nat}
      first_lane(j, gap, 0n)
    case 1n+p:
      +last = Nat.add(j, gap)
      +i = Laws.visit(p, j, last)
      %Laws.lane_inverse(p, j, gap) : {P.owner(1n+Nat.add(last, i), last) == _ : Nat}
      %add_zero(last) : {P.owner(1n+Nat.add(last, i), last) == P.owner(i, _) : Nat}
      skip_lane(last, i, 0n)

# The same two cases give the inverse for the round coordinate.
def first_round(j: Nat, gap: Nat, lane: Nat) -> {Laws.rounds(j, Nat.add(j, gap), lane) == 0n : Nat}:
  match j:
    case 0n:
      {==}
    case 1n+p:
      first_round(p, gap, 1n+lane)

def skip_round(+r: Nat, i: Nat, +lane: Nat) -> {Laws.rounds(1n+Nat.add(r, i), r, lane) == 1n+Laws.rounds(i, Nat.add(r, lane), 0n) : Nat}:
  match r:
    case 0n:
      {==}
    case 1n+p:
      %add_next(p, lane) : {Laws.rounds(1n+Nat.add(p, i), p, 1n+lane) == 1n+Laws.rounds(i, _, 0n) : Nat}
      skip_round(p, i, 1n+lane)

def Laws.round_inverse(k, j, gap):
  match k:
    case 0n:
      first_round(j, gap, 0n)
    case 1n+p:
      +last = Nat.add(j, gap)
      +i = Laws.visit(p, j, last)
      %Laws.round_inverse(p, j, gap) : {Laws.rounds(1n+Nat.add(last, i), last, 0n) == 1n+_ : Nat}
      %add_zero(last) : {Laws.rounds(1n+Nat.add(last, i), last, 0n) == 1n+Laws.rounds(i, _, 0n) : Nat}
      skip_round(last, i, 0n)
