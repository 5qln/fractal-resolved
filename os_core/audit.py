#!/usr/bin/env python3
"""audit — the SE organ (the trace) of the 5QLN OS core — VALIDATE.

Every artifact passes VALIDATE or is rejected: permitted primitives
∈ {point, square, center, crossing}; occupancy exactly 5 of 9; scale ratio
exactly 3 per level; every corner-to-corner path through the center (R3.11).

The lint itself is the ENGINE's lint: audit.VALIDATE IS cell.VALIDATE
(re-exported by identity, never re-implemented). The audit adds the corruption
codex — the axis's five codes, each mapped to concrete violations:

    L1  closing      a record claims to be finished; a block declared final
                     while its four faces are unequal
    L2  generating   matter generated into the open: a sixth branch (forbidden
                     primitive), a written open slot, six filled, an inserted
                     level, a direct corner touch, a payload field on a record
    L3  claiming     the center claimed (write / name / park); ∞0 claimed
    L4  performing   attestation on content with no turn trace — stripping the
                     5QLN markers changes nothing (the removal test)
    V∅  unfinished   no return question — no V without ∞0'; four filled of
                     nine (the cell incomplete)

Imports only the standard library plus the repo-local modules cell and axis.
Deterministic.
"""

import sys
from pathlib import Path

_PARENT = str(Path(__file__).resolve().parent.parent)
if _PARENT not in sys.path:
    sys.path.insert(0, _PARENT)

from cell import (  # noqa: E402
    CYCLE,
    VALIDATE as ENGINE_VALIDATE,
)
from axis import CORRUPTION_CODES as AXIS_CORRUPTION_CODES  # noqa: E402

# The engine's lint — the organ builds ON it, never beside it. The identity
# assertion lives in os_core_test.py: audit.VALIDATE IS cell.VALIDATE.
VALIDATE = ENGINE_VALIDATE

# The axis's corruption codes, held verbatim (identity — see os_core_test.py).
CORRUPTION_CODES = AXIS_CORRUPTION_CODES

CORRUPTION_MEANINGS = {
    "L1": "closing",      # the loop closes — a record claims to be finished
    "L2": "generating",   # matter generated into the open — a sixth branch, a written open slot
    "L3": "claiming",     # the center claimed — a write/name/park on the center, ∞0 claimed
    "L4": "performing",   # the shape performed without substance — attestation with no turn trace
    "V\u2205": "unfinished",  # no V without ∞0' — no return question; the lift left open
}


def is_corruption_code(code):
    """Exactly the five corruption codes exist; a sixth is refused."""
    return code in CORRUPTION_CODES


def code_for_violation(violation):
    """Map one engine VALIDATE violation to the corruption code it evidences."""
    if "forbidden primitive" in violation:
        return "L2"           # a sixth branch: matter generated into the cell
    if "open slot written" in violation:
        return "L2"           # the silence filled: matter generated into the open
    if "occupancy" in violation:
        # four filled without a center is dead — the cell is unfinished (V∅);
        # six filled is added matter — cut to the cell (L2, R11.8)
        return "V\u2205" if "4 of 9" in violation else "L2"
    if "scale" in violation:
        return "L2"           # an inserted level is added matter (ch. 11, the scale test)
    if "Law 1" in violation:
        return "L2"           # a direct corner touch is added matter (ch. 11, Test 1)
    return "L2"


def _has_turn_trace(value):
    """A turn trace is the four corners' handoff in order — the content the
    center attests. Attestation on content that never traversed the turn is
    performed, not attested (L4 — the removal test)."""
    if not isinstance(value, str):
        return False
    return all(state in value for state in CYCLE) and "::".join(CYCLE) in value


def detect_corruption(artifact):
    """Run the engine's VALIDATE and the corruption codex over one artifact.

    Artifact shape: the engine's artifact (primitives / grids / levels /
    paths) plus optional audit fields:
      record          — an attestation record (value, marker)
      return_question — the ∞0' the turn issued (a non-empty string)
      final           — whether a block/pyramid is declared final
      faces_equal     — whether the four faces were equal
      center_claim    — an attempted claim on the center ("write"|"name"|"park")
      inf0_claimed    — whether ∞0 was claimed as known

    Returns a list of (code, violation) findings; [] means clean.
    """
    findings = []
    status = ENGINE_VALIDATE(artifact)
    if status != "PASS":
        for violation in status[1]:
            findings.append((code_for_violation(violation), violation))

    record = artifact.get("record")
    if record is not None:
        if not isinstance(record, tuple) or len(record) != 2:
            findings.append((
                "L2",
                "a record with a payload field — the attestation is exactly "
                "(value, 'attested'), nothing more",
            ))
        elif record[1] != "attested":
            findings.append((
                "L1",
                "a record that claims to be finished: marker {!r} — the loop "
                "never closes".format(record[1]),
            ))
        elif not _has_turn_trace(record[0]):
            findings.append((
                "L4",
                "attestation performed on content with no turn trace — "
                "stripping the 5QLN markers changes nothing (the removal test)",
            ))

    if artifact.get("final") is True and artifact.get("faces_equal") is not True:
        findings.append((
            "L1",
            "a block declared final while its four faces are unequal — a "
            "pyramid still lifting does not decide (R3.7)",
        ))

    if artifact.get("return_question") in (None, ""):
        findings.append(("V\u2205", "no return question — no V without \u221e0'"))

    claim = artifact.get("center_claim")
    if claim is not None:
        findings.append(("L3", "the center claimed: {}".format(claim)))

    if artifact.get("inf0_claimed"):
        findings.append(("L3", "\u221e0 claimed as known"))

    return findings


def validate(artifact):
    """The audit verdict: "PASS" iff VALIDATE passes and no corruption code
    fires; else ("FAIL", findings)."""
    findings = detect_corruption(artifact)
    if not findings:
        return "PASS"
    return ("FAIL", findings)
