# Keep storage out of domain calculations

Accepted for the `shop` package. Service loads prices and passes data to Domain so invoice totals can be computed without a database. Domain may import Core. API may reach Store through Service. No chain of internal imports may lead from Domain to Store.

A direct import ban misses chains such as Domain → Core → Store. The [Bend proof](../../verification/bend/domain-isolation/PROOF.bend) covers every finite path allowed by the [policy](../../verification/bend/domain-isolation/policy.bend). The [checker](../../verification/bend/domain-isolation/check.py) generates a Bend claim for each distinct cross-layer edge found in Python and checks it against the same policy.

## Scope and assumptions

- `src/shop` is imported as `shop`. Each top-level module or subpackage names one of the five layers. The root initializer contains at most a docstring.
- The checker trusts Python's syntax tree, its own layer map and normal package resolution. It counts static imports in all `.py` files, including relative, conditional and type-only imports. It collapses imports within a layer and ignores external libraries.
- Revisit this check before introducing dynamic loading, custom import paths or dependencies routed through external packages. Runtime callbacks and dependency injection require separate tests.
