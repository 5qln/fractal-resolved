#!/usr/bin/env python3
"""scheduler — the NW organ (growth) of the 5QLN OS core — TURN.

Every task enters at the center as a question and runs one turn:

    CENTER → GROWTH → QUALITY → POWER → VALUE → CENTER

Each corner hands its output to the next; the fourth hands back to the center.
The center attests the turn and issues the next question — it NEVER answers.
The cycle is the five states of the cell: the center at both ends, the four
corners in order between — no step skipped, no sixth state, no state added
(R3.4, R3.5).

The turn itself is the ENGINE's turn: scheduler.TURN IS cell.TURN (re-exported
by identity, never re-implemented). The scheduler adds only the OS-core
discipline: the question enters at the center (an entry attestation), the
returned trace is verified to be exactly the four corners in order, and a
sixth state is refused by construction.

Imports only the standard library plus the repo-local modules cell and attest.
Deterministic.
"""

import sys
from pathlib import Path

_PARENT = str(Path(__file__).resolve().parent.parent)
if _PARENT not in sys.path:
    sys.path.insert(0, _PARENT)

from cell import (  # noqa: E402
    CYCLE,
    TURN as ENGINE_TURN,
    attest as ENGINE_attest,
)
from attest import AttestationLog  # noqa: E402

# The engine's turn — the scheduler builds ON it, never beside it. The identity
# assertion lives in os_core_test.py: scheduler.TURN IS cell.TURN.
TURN = ENGINE_TURN

# The five states of the machine, in order: six positions, FIVE states — the
# center is one state, and the fifth state is the center (ch. 03, R3.4).
STATE_SEQUENCE = ("CENTER",) + CYCLE + ("CENTER",)


def run(question, cell, log=None, extra_state=None):
    """One task, one turn: the question enters at the center, runs
    CENTER → GROWTH → QUALITY → POWER → VALUE → CENTER, and returns the
    attested record — the next question, issued by the center, never answered.

    ``cell`` must be a cell with an attested center (the engine's TURN guard:
    a center-less cell does not compute — no procedure assigns the center).
    ``log`` is the center organ's AttestationLog; when given, the entry and
    the turn are appended (append-only). ``extra_state`` is refused: the cycle
    adds no state (R3.4).
    """
    if extra_state is not None:
        raise ValueError(
            "a sixth state is refused: the cycle is exactly "
            "CENTER\u2192GROWTH\u2192QUALITY\u2192POWER\u2192VALUE\u2192CENTER (R3.4)"
        )
    if not isinstance(question, str) or not question:
        raise ValueError("a task enters at the center as a question (non-empty text)")
    if log is not None and not isinstance(log, AttestationLog):
        raise ValueError("the center organ's log must be an AttestationLog")

    entry = ENGINE_attest(cell.center, question)      # the question enters at the center
    if log is not None:
        log.append(entry)

    record = ENGINE_TURN(question, cell)              # the turn — the engine's, verbatim
    traced, marker = record

    # no step skipped, no sixth state: the trace is exactly the question
    # through the four corners, in order
    expected = "::".join([question] + list(CYCLE))
    if traced != expected:
        raise ValueError(
            "the turn trace deviates from "
            "CENTER\u2192GROWTH\u2192QUALITY\u2192POWER\u2192VALUE\u2192CENTER "
            "— a step was skipped or a state was added (R3.4)"
        )
    if marker != "attested":
        raise ValueError(
            "the center attests the turn and issues the next question; it never "
            "answers (R3.5) — marker {!r} is not 'attested'".format(marker)
        )

    if log is not None:
        log.append(record)
    return record


def schedule(questions, cell, log=None):
    """Every task enters at the center as a question; each runs one turn.
    Returns the attested records, in order."""
    if not isinstance(questions, (list, tuple)):
        raise ValueError("schedule needs an ordered collection of questions")
    return [run(question, cell, log=log) for question in questions]
