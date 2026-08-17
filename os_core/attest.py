#!/usr/bin/env python3
"""attest — the CENTER organ of the 5QLN OS core (the attestation log).

One cell, five organs: NW scheduler, NE router, SE audit, SW ledger, · attest.
The center organ is the OS core's memory: an append-only attestation log. It
builds ON the cell engine — cell.attest, cell.CenterRefused, cell.park_at_center,
cell.name_the_center, cell.write are re-exported by identity, never
re-implemented — and it speaks the axis's vocabulary (axis.py, the aligned
brain): the five throughlines ARE the five points of the cell; recognition is
familiarity WITHOUT content retrieval; keyword overlap is NOT recognition; the
axis never claims ∞0 — and neither does the center organ.

Law 5 (the claim) — the center is attested, never claimed:
  - append-only: records are appended, never deleted, never updated;
  - never holds payloads: a record is exactly (value, "attested");
  - never claims ∞0: a record whose value is the ∞0 token is refused (the
    ∞0' return question is welcomed — no V without ∞0' — but the unknown is
    never attested as known);
  - park / name / write on the center raise CenterRefused — the ENGINE's own
    refusal, re-exported: the refusal is one, not five (L3, L5).

The organ imports only the standard library plus the repo-local modules cell
and axis. Deterministic.
"""

import sys
from pathlib import Path

_PARENT = str(Path(__file__).resolve().parent.parent)
if _PARENT not in sys.path:
    sys.path.insert(0, _PARENT)

from cell import (  # noqa: E402
    OPEN_SLOTS as CELL_OPEN_SLOTS,
    POSITIONS as CELL_POSITIONS,
    CenterRefused as ENGINE_CenterRefused,
    attest as ENGINE_attest,
    name_the_center as ENGINE_name_the_center,
    park_at_center as ENGINE_park_at_center,
    write as ENGINE_write,
)
from axis import (  # noqa: E402
    ATTESTATION as AXIS_ATTESTATION,
    CELL_ALIGNMENT as AXIS_CELL_ALIGNMENT,
    OPEN_SLOTS as AXIS_OPEN_SLOTS,
    THROUGHLINE_CODES as AXIS_THROUGHLINE_CODES,
)

# ---------------------------------------------------------------------------
# Re-exports — the organ builds ON the engine, never beside it. The identity
# assertions live in os_core_test.py: attest.attest IS cell.attest, etc.
# ---------------------------------------------------------------------------
attest = ENGINE_attest
CenterRefused = ENGINE_CenterRefused
park_at_center = ENGINE_park_at_center
name_the_center = ENGINE_name_the_center
write = ENGINE_write

# ---------------------------------------------------------------------------
# The axis vocabulary (axis.py — the aligned brain), held verbatim.
# ---------------------------------------------------------------------------
THROUGHLINE_CODES = AXIS_THROUGHLINE_CODES      # the five throughlines
CELL_ALIGNMENT = AXIS_CELL_ALIGNMENT            # the five throughlines = the five points
OPEN_SLOTS = AXIS_OPEN_SLOTS                    # the four open slots: reserved, never written

INF0 = "\u221e0"                                # the ∞0 token — never claimed as known


def validate_alignment():
    """The five throughlines ARE the five points of the cell (axis alignment):
    exactly five throughlines, mapped onto exactly the five filled positions of
    the grid. A sixth throughline, a gap, or a mapping off the grid fails."""
    if len(THROUGHLINE_CODES) != 5:
        return False
    if len(CELL_ALIGNMENT) != 5:
        return False
    if set(CELL_ALIGNMENT) != set(THROUGHLINE_CODES):
        return False
    if set(CELL_ALIGNMENT.values()) != set(CELL_POSITIONS):
        return False
    if set(OPEN_SLOTS) != set(CELL_OPEN_SLOTS):
        return False
    return True


# ---------------------------------------------------------------------------
# The attestation log — the center's memory.
# ---------------------------------------------------------------------------
class AttestationLog:
    """The center's memory: append-only attestation records.

    A record is exactly ``(value, "attested")`` — the attested content plus the
    attestation marker. There is no payload field: a record with a third
    element, or with any marker other than "attested", is refused. The log is
    append-only: there is no delete, no update, no pop, no clear — the class
    has no such API (Law 5; R6.5). The log never claims ∞0: a record whose
    value is the ∞0 token is refused by construction (L3).
    """

    __slots__ = ("_records",)

    def __init__(self, records=()):
        self._records = []
        for record in records:
            self.append(record)

    def append(self, record):
        """Append one attestation record.

        Refuses: non-records and payload fields (a third element) — L2; a
        non-attestation marker (a claim of closure) — L1; a value that claims
        ∞0 (the ∞0 token, or the integer 0) — L3, CenterRefused.
        """
        if not isinstance(record, tuple) or len(record) != 2:
            raise ValueError(
                "an attestation record is exactly (value, 'attested') — "
                "no payload field, no extra elements"
            )
        value, marker = record
        if marker != "attested":
            raise ValueError(
                "the center attests; it never claims: marker {!r} is not "
                "'attested' (a record that claims to be finished is L1 — the "
                "loop never closes)".format(marker)
            )
        if value == INF0 or value == 0:
            raise CenterRefused(
                "the center never claims \u221e0: the unknown is never attested "
                "as known (L3)"
            )
        self._records.append(record)

    @property
    def records(self):
        """A read-only view (a tuple). No delete, no update — the log grows
        only by append."""
        return tuple(self._records)

    def __len__(self):
        return len(self._records)

    def __iter__(self):
        return iter(self.records)

    def denial_profile(self):
        """The axis's fixed attestation denial (axis.ATTESTATION), held by the
        center organ: it declares it claims nothing — never resonance, never
        ∞0, never conclusion, never stored content."""
        return dict(AXIS_ATTESTATION)

    def l3_findings(self):
        """The center organ's own L3 guard: [] iff clean. Catches any record
        that claims ∞0 — impossible by construction (append refuses); the
        guard documents the invariant."""
        findings = []
        for record in self._records:
            value = record[0]
            if value == INF0 or value == 0:
                findings.append("a record claims \u221e0 as known (L3)")
        return findings


# ---------------------------------------------------------------------------
# Familiarity — the axis contract: WITHOUT content retrieval.
# ---------------------------------------------------------------------------
def _structural_class(text):
    """A content-free structural token of an input's SHAPE: token count,
    length, distinct-token count, digit density, upper-case density. Never its
    words — keyword overlap is not recognition (the axis refuses to compare
    raw words). Deterministic: no string hashing, no wall-clock."""
    words = text.split()
    return (
        len(words),
        len(text),
        len(set(words)),
        sum(1 for ch in text if ch.isdigit()),
        sum(1 for ch in text if ch.isupper()),
    )


def familiarity(query, log):
    """Familiarity WITHOUT content retrieval (the axis contract).

    READ-ONLY: the query is never stored and nothing is retrieved; only the
    query's structural class is compared with the structural classes of the
    attested records. A query that shares keywords with a recorded trace but
    differs in shape is NOT recognized — keyword overlap is not recognition.
    The signals are exactly what the axis returns: structural-class
    familiarity plus explicit refusals (no content retrieved, no query stored,
    no keyword overlap used, no resonance attested, no ∞0 claimed).
    """
    if not isinstance(query, str) or not query.strip():
        raise ValueError("familiarity needs a non-empty query")
    if not isinstance(log, AttestationLog):
        raise ValueError("familiarity needs the center organ's AttestationLog")
    qclass = _structural_class(query)
    seen = 0
    for record in log.records:
        value = record[0]
        if isinstance(value, str) and _structural_class(value) == qclass:
            seen += 1
    return {
        "status": "familiarity-signals",
        "familiarity": {
            "structural_class_seen": seen > 0,
            "structural_class_spins": seen,
            "log_records": len(log),
        },
        "refusals": {
            "content_retrieved": False,
            "query_stored": False,
            "keyword_overlap_used": False,
            "keyword_overlap_is_not_recognition": True,
            "resonance_attested": False,
            "inf0_claimed": False,
        },
        "l3_guard": {"clean": not log.l3_findings(), "findings": log.l3_findings()},
    }
