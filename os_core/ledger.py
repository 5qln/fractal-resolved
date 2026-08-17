#!/usr/bin/env python3
"""ledger — the SW organ (the ground) of the 5QLN OS core — the grid.

Blocks are cells of nine slots: five written — the four corners and the
center's attestation log — four open. The four open slots are never written:
a write raises, by construction, not by policy (R3.10, R8.6). The attestation
log is append-only at the center: no delete, no update, no payload field
(R6.5). Consensus is the face: TRIANGLE — two ADJACENT corners and the center
(adjacency enforced, Law 4). Finality is the perfect lift: PYRAMID — four
equal faces, no member distinguished; else the block stays open (R3.7, R8.5).

The primitives are the ENGINE's: ledger.write IS cell.write, ledger.TRIANGLE
IS cell.TRIANGLE, ledger.PYRAMID IS cell.PYRAMID — re-exported by identity,
never re-implemented. The ledger adds the block: the grid, the occupancy, and
the lift.

Imports only the standard library plus the repo-local modules cell and attest.
Deterministic.
"""

import sys
from pathlib import Path

_PARENT = str(Path(__file__).resolve().parent.parent)
if _PARENT not in sys.path:
    sys.path.insert(0, _PARENT)

from cell import (  # noqa: E402
    CORNERS,
    GRID,
    OPEN_SLOTS,
    POSITIONS,
    PYRAMID as ENGINE_PYRAMID,
    TRIANGLE as ENGINE_TRIANGLE,
    write as ENGINE_WRITE,
)
from attest import AttestationLog  # noqa: E402

# The engine's primitives — re-exported by identity (see os_core_test.py).
write = ENGINE_WRITE        # the open slots refuse by construction
TRIANGLE = ENGINE_TRIANGLE  # adjacency is enforced
PYRAMID = ENGINE_PYRAMID    # four equal faces, or open


class Block:
    """A block is a cell of nine slots: five written, four open.

    The five written slots are the four corners (append-only records) and the
    center (the attestation log). The four open slots are never written — any
    write raises. The center is attested, never claimed: a payload write on it
    raises CenterRefused; only attestation records stand there.
    """

    __slots__ = ("_corners", "_center", "level")

    def __init__(self, level=0, center=None):
        self.level = level
        self._corners = {}    # position -> [records] — the four corners, append-only
        self._center = center if center is not None else AttestationLog()

    def write(self, position, value):
        """Append-only write on one of the five filled positions. The four
        open slots raise ValueError; the center raises CenterRefused — the
        engine's write, by construction (never data, always a violation)."""
        ENGINE_WRITE(self._corners, position, value)

    def attest(self, record):
        """The center attests: the record is appended to the center's
        append-only log (no delete, no update, no payload field)."""
        self._center.append(record)

    def face(self, a, b):
        """A face — the smallest consensus: two ADJACENT corners and the
        center (Law 4). Adjacency is enforced by the engine's TRIANGLE:
        opposite corners raise; a == b raises; a face is three."""
        return ENGINE_TRIANGLE(a, b, self._center)

    def finality(self):
        """The perfect lift: four equal faces, no member distinguished — then
        the block is final. A block with an unwritten corner, or four corners
        that decided differently, stays open (R3.7, R8.5)."""
        for corner in CORNERS:
            if corner not in self._corners:
                return "open"

        def decide(a, b):
            return (tuple(self._corners[a]), tuple(self._corners[b]))

        return ENGINE_PYRAMID("NW", "NE", "SW", "SE", self._center, decide=decide)

    def records(self, position):
        """The append-only records at one filled position. The four corners
        hold their write records; the center holds its attestation log."""
        if position not in POSITIONS:
            raise ValueError("unknown grid position: {!r}".format(position))
        if position == "CENTER":
            return self._center.records
        return tuple(self._corners.get(position, ()))

    def written(self):
        """The written positions: the four corners, plus CENTER once the
        center has attested (five written = four corners + the center's
        attestation log) — never an open slot."""
        positions = list(self._corners)
        if len(self._center) > 0:
            positions.append("CENTER")
        return tuple(sorted(positions))

    @property
    def open_slots(self):
        """The four open slots of the nine — reserved, never written."""
        return OPEN_SLOTS

    @property
    def attestation_log(self):
        """The center's append-only log — the block's center slot."""
        return self._center

    def occupancy(self):
        """Exactly five of nine: the four written corners plus the center's
        attestation. Never four (a corner unwritten), never six (a sixth write
        raises by construction)."""
        filled = sum(1 for corner in CORNERS if corner in self._corners)
        if len(self._center) > 0:
            filled += 1
        return filled
