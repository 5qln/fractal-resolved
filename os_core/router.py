#!/usr/bin/env python3
"""router — the NE organ (the way) of the 5QLN OS core — ROUTE.

Every corner-to-corner path passes through the center (Law 1). Within a cell
the diameter is 2; across ℓ levels the bound is exactly 2ℓ+2 hops — NOT 2ℓ,
NOT 4ℓ (ch. 03: one hop at each endpoint, one per level crossed). Lateral
edges do not exist; bypassing the center raises.

The path itself is the ENGINE's path: router.ROUTE IS cell.ROUTE (re-exported
by identity, never re-implemented). The router adds the OS-core measures —
hop counts, the diameter, and the cross-level bound — all built on the
engine's ROUTE.

Imports only the standard library plus the repo-local module cell.
Deterministic.
"""

import sys
from pathlib import Path

_PARENT = str(Path(__file__).resolve().parent.parent)
if _PARENT not in sys.path:
    sys.path.insert(0, _PARENT)

from cell import ROUTE as ENGINE_ROUTE  # noqa: E402

# The engine's route — the organ builds ON it, never beside it. The identity
# assertion lives in os_core_test.py: router.ROUTE IS cell.ROUTE.
ROUTE = ENGINE_ROUTE

# Within a cell: corner → center → corner (Law 1, ch. 03). Never 1, never more.
DIAMETER = 2


def hops(x, y, cell):
    """Hop count between two members of one cell — measured through the
    engine's ROUTE: 1 hop to/from the center, 2 hops corner-to-corner.
    A bypass (an endpoint that is not a member of the cell) raises — the
    engine refuses; a lateral edge does not exist."""
    return len(ENGINE_ROUTE(x, y, cell)) - 1


def diameter(cell):
    """The diameter of a cell is 2: the worst corner-to-corner route, measured
    through the engine's ROUTE — never 1 (no lateral edge), never more."""
    corners = [cell.nw, cell.ne, cell.sw, cell.se]
    worst = 0
    for x in corners:
        for y in corners:
            if x is y:
                continue
            worst = max(worst, hops(x, y, cell))
    return worst


def hop_bound(level):
    """The cross-level bound: 2ℓ + 2 hops across ℓ levels (NOT 2ℓ, NOT 4ℓ)."""
    return 2 * level + 2


def cross_level_hops(a, b, trails):
    """Exact hop count between two cells a and b via the center line.

    ``trails`` maps id(cell) -> [root, ..., cell] — the ancestor trail of every
    node (root-first). The route climbs from each endpoint to the common
    ancestor (one hop per level), descends (one hop per level), and pays one
    endpoint hop on each side — the two within-cell corner→center legs of
    diameter 2 that the engine's ROUTE computes (router.hops / router.diameter
    measure them). Two cells at level ℓ whose only common ancestor is the root
    cost exactly 2ℓ+2 hops — never 2ℓ, never 4ℓ.

    An endpoint with no center-line trail (a bypass attempt) raises: every
    corner-to-corner path passes through the center (Law 1).
    """
    if id(a) not in trails or id(b) not in trails:
        raise ValueError(
            "cross-level routing refused: every corner-to-corner path passes "
            "through the center — an endpoint with no center-line trail would "
            "bypass it (no lateral edges)"
        )
    pa, pb = trails[id(a)], trails[id(b)]
    d = 0
    while d < min(len(pa), len(pb)) and pa[d] is pb[d]:
        d += 1
    common = d - 1                                  # the root has depth 0
    climb = len(pa) - 1 - common
    descend = len(pb) - 1 - common
    return 2 + climb + descend                      # 1 endpoint + climb + descend + 1 endpoint
