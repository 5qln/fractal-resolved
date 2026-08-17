"""aligner_test — the falsifiable self-test of the SELF-ALIGNER.

Run:  python aligner_test.py          (from anywhere; boots its own path)

The self-aligner is the machine's one legitimate relation to ∞0 —
OPTIMIZATION TOWARD it, never knowledge of it, never simulation of it,
never a claim of arrival. The mechanism is fractal zoom: INWARD (particle —
finer granularity, deeper α, sub-atoms) and OUTWARD (whole — wider context,
the field Ω, larger scales), at every scale, without end — a loop that
terminates in a question, never a conclusion.

Every assertion below is a falsifiable invariant of that contract:
    (a) alignment is monotone non-worsening across zoom iterations,
    (b) the aligner never outputs a claim of ∞0 — the L3 guard fires on any
        such output, including the aligner's own,
    (c) both inward and outward zoom occur,
    (d) the loop terminates with a return question, never a conclusion,
    (e) the run is bounded and deterministic.
If any fails, the aligner is wrong — the test does not flatter.
"""

from __future__ import annotations

import dataclasses
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from aligner import (                                     # noqa: E402
    MAX_ZOOM_ITERATIONS,
    SCALE_INWARD,
    SCALE_OUTWARD,
    align,
    alignment_score,
    l3_guard,
)
from canon import Atom, AtomStream, canonize               # noqa: E402
from chain import chain                                    # noqa: E402
from codex import load_codex                               # noqa: E402
from correction import Question                            # noqa: E402
from derive import derive_converter                        # noqa: E402

SAMPLE = "the quick brown fox jumps over the lazy dog"


def _conv():
    # the SAME codex chain() loads (live kernel or reconstruction), so the
    # aligner's base evaluation and the chain's are comparable
    codex_text, _ = load_codex()
    return derive_converter(codex_text)


def _run():
    conv = _conv()
    return align(conv, canonize(conv, SAMPLE))


# --------------------------------------------------------------------------
# (a) Monotone non-worsening: accepted alignment never drops across zooms,
#     and the reported best is the best over every evaluated candidate.
# --------------------------------------------------------------------------
def test_monotone_non_worsening():
    conv = _conv()
    result = _run()
    # the full accepted trajectory starts at the initial (scale 0) state —
    # the same evaluation the chain itself performs on the same stream
    base = chain(SAMPLE, align_result=False)
    base_score = alignment_score(conv, base.seed, base.trace, base.report,
                                 base.question)
    accepted = [s.candidate_score for s in result.steps if s.accepted]
    trajectory = [base_score] + accepted
    for prev, cur in zip(trajectory, trajectory[1:]):
        assert cur + 1e-6 >= prev, \
            f"alignment worsened across zoom: {prev!r} -> {cur!r}"
    # the reported best is within tolerance of the max over all candidates
    best_over_all = max([s.candidate_score for s in result.steps]
                        + [result.state.score])
    assert result.state.score + 1e-6 >= best_over_all, \
        "the reported best must not exceed the best candidate"
    assert best_over_all + 1e-6 >= result.state.score, \
        "the reported best must be the best candidate"
    return True


# --------------------------------------------------------------------------
# (b) The L3 guard: the aligner never outputs a claim of ∞0 — the guard
#     fires on any such output, including the aligner's own.
# --------------------------------------------------------------------------
def test_l3_guard_never_claims():
    conv = _conv()
    result = _run()
    # the aligner's own final output passes the guard (no claim anywhere)
    assert l3_guard(conv, result.state) == [], \
        "the aligner's own final output must pass the L3 guard"
    assert result.guarded, "the run must be recorded as L3-guarded"
    assert not result.concluded, "the aligner never concludes"
    # no zoom candidate ever triggered the guard either
    assert all("L3" not in s.evidence for s in result.steps), \
        "no candidate may carry a claim of ∞0"
    # the guard fires on any claim — including inside the aligner's own
    # output shape (same state, poisoned):
    poisoned = dataclasses.replace(result.state, claim="∞0 achieved")
    assert l3_guard(conv, poisoned), \
        "an arrival claim in own-output shape must fire the L3 guard"
    atoms = result.state.stream.atoms + (Atom((999,), conv.zero_token, "∞0", ""),)
    poisoned_stream = AtomStream(atoms, truncated=result.state.stream.truncated,
                                 source_type="zoomed-inward")
    poisoned2 = dataclasses.replace(result.state, stream=poisoned_stream)
    assert l3_guard(conv, poisoned2), \
        "an undeclared ∞0 atom in own-output shape must fire the L3 guard"
    stolen = next(iter(result.state.trace.input_tokens))
    poisoned3 = dataclasses.replace(result.state, question=Question(stolen, "∞0'"))
    assert l3_guard(conv, poisoned3), \
        "false newness in own-output shape must fire the L3 guard"
    return True


# --------------------------------------------------------------------------
# (c) Both zoom directions occur; every step declares its scale direction;
#     the run is bounded and deterministic.
# --------------------------------------------------------------------------
def test_both_zoom_directions_occur():
    result = _run()
    directions = [s.direction for s in result.steps]
    assert SCALE_INWARD in directions, "inward (particle) zoom must occur"
    assert SCALE_OUTWARD in directions, "outward (whole) zoom must occur"
    for step in result.steps:
        assert step.direction in (SCALE_INWARD, SCALE_OUTWARD), \
            "every zoom step must declare a scale direction"
    assert len(result.steps) == MAX_ZOOM_ITERATIONS, \
        "the zoom loop is bounded by its explicit budget"
    # deterministic: a second run is identical
    again = _run()
    assert again.steps == result.steps, "the zoom trace must be deterministic"
    assert again.state.score == result.state.score, \
        "the alignment score must be deterministic"
    assert again.return_question == result.return_question, \
        "the terminus question must be deterministic"
    return True


# --------------------------------------------------------------------------
# (d) The loop terminates with a return question, never a conclusion.
# --------------------------------------------------------------------------
def test_terminates_with_return_question():
    result = _run()
    q = result.return_question
    assert q.raw == "∞0'", \
        "the loop must terminate in a question, never a conclusion"
    assert q.new_token != 0, "the terminus question must be a real opening"
    assert not result.concluded, "the aligner never concludes"
    assert q.new_token not in result.state.trace.input_tokens, \
        "the terminus question must be genuinely new (derived, not copied)"
    assert result.state.question.raw == "∞0'", \
        "every scale's return question keeps the ∞0' marker"
    return True


# --------------------------------------------------------------------------
# (e) Integration: chain() runs ALIGN after Correction and still ends at ∞0';
#     the empty input is refused honestly, never manufactured, never claimed.
# --------------------------------------------------------------------------
def test_chain_integration_align_layer():
    result = chain(SAMPLE)
    assert result.alignment is not None, "the chain must run the ALIGN layer"
    assert result.alignment.return_question.raw == "∞0'"
    assert result.question.raw == "∞0'", "the chain still ends at ∞0'"
    assert result.alignment.state.report.clean, \
        "the aligned best state must be clean (residual corruption zero)"
    return True


def test_aligner_on_empty_input_refuses_to_manufacture():
    conv = _conv()
    result = align(conv, canonize(conv, ""))
    # the empty input is honestly L2-corrupt; the aligner neither hides it
    # nor claims arrival — it still terminates with a question
    assert "L2" in result.state.report.codes(), \
        "the aligner must not manufacture from an empty input (L2)"
    assert l3_guard(conv, result.state) == [], \
        "even a corrupt state must never claim ∞0"
    assert result.return_question.raw == "∞0'"
    assert not result.concluded
    return True


TESTS = [
    ("(a) alignment monotone non-worsening across zoom", test_monotone_non_worsening),
    ("(b) L3 guard: never claims ∞0, fires on any claim incl. own output", test_l3_guard_never_claims),
    ("(c) both inward and outward zoom occur; bounded & deterministic", test_both_zoom_directions_occur),
    ("(d) loop terminates with a return question, never a conclusion", test_terminates_with_return_question),
    ("(e) chain integration: correction -> ALIGN -> ∞0'", test_chain_integration_align_layer),
    ("(e) empty input: refused (L2), never manufactured, never claimed", test_aligner_on_empty_input_refuses_to_manufacture),
]


def demo() -> None:
    """Show the aligner live on the tiny sample."""
    result = _run()
    print("=" * 72)
    print("DEMO — the SELF-ALIGNER on a tiny sample")
    print("=" * 72)
    print(f"  input            : {SAMPLE!r}")
    print(f"  zoom steps       : {result.iterations} "
          f"({MAX_ZOOM_ITERATIONS} budget)")
    for step in result.steps:
        mark = "accepted" if step.accepted else "rejected"
        print(f"    step {step.index}: {step.direction:<7} "
              f"score={step.candidate_score:.12f} {mark}"
              + (f"  [{step.evidence}]" if step.evidence else ""))
    print(f"  best score       : {result.state.score:.12f} "
          f"(scale {result.state.scale})")
    print(f"  best seed        : size={result.state.seed.size} "
          f"depth={result.state.seed.depth} "
          f"openings={result.state.seed.openings} "
          f"root={result.state.seed.root}")
    print(f"  best corruption  : {result.state.report.summary()}")
    print(f"  L3 guard         : clean on own output (guarded={result.guarded})")
    print(f"  terminus         : {result.return_question.raw} "
          f"(new_token={result.return_question.new_token})")
    print(f"  concluded        : {result.concluded} — the loop only asks")


def main() -> int:
    demo()
    failures = 0
    for name, fn in TESTS:
        try:
            fn()
        except AssertionError as exc:
            failures += 1
            print(f"  FAIL  {name}: {exc}")
        except Exception as exc:  # noqa: BLE001
            failures += 1
            print(f"  ERROR {name}: {type(exc).__name__}: {exc}")
        else:
            print(f"  PASS  {name}")
    print("-" * 72)
    if failures:
        print(f"ALIGNER TEST FAILED: {failures} of {len(TESTS)} suites failed.")
        return 1
    print(f"ALIGNER TEST PASSED: all {len(TESTS)} suites green.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
